from io import BytesIO
import json
import os
import unittest
from unittest.mock import patch

from recipes import Kitchen
from server import Budget


class RecipeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.k = Kitchen()

    def search(self, q):
        mode, results = self.k.retrieve(q)
        return mode, [self.k.docs[x] for x in results]

    def test_catalog(self):
        self.assertEqual(len(self.k.docs), 322)
        self.assertTrue(all(d["parts"][3] for d in self.k.docs.values()))
        self.assertEqual(len(self.k.featured), 16)

    def test_route(self):
        mode, docs = self.search("宫保鸡丁怎么做")
        self.assertEqual((mode, docs[0]["name"]), ("做法", "宫保鸡丁"))
        mode, docs = self.search("红烧肉需要什么食材")
        self.assertEqual(mode, "食材")
        self.assertTrue(docs and all("红烧肉" in d["name"] for d in docs))

    def test_filters(self):
        _, docs = self.search("推荐几个简单的素菜")
        self.assertTrue(docs and all(d["category"] == "素菜" and d["stars"] <= 2 for d in docs))
        self.assertEqual(self.search("番茄炒蛋怎么做")[1][0]["name"], "西红柿炒鸡蛋")
        self.assertEqual(self.search("今天天气如何")[1], [])


@patch.dict(os.environ, {"DASHSCOPE_API_KEY": "mock", "DASHSCOPE_WORKSPACE_ID": ""})
class BailianTest(unittest.TestCase):
    def setUp(self):
        self.docs = [{"id": "1", "name": "鸡蛋羹", "parts": ["", "鸡蛋", "1 个", "蒸熟", ""]}]
        self.api = Budget(1)

    @patch("bailian.urlopen")
    def test_no_fallback_or_invalid_domain(self, send):
        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "", "OPENAI_API_KEY": "other"}):
            self.assertIn("error", self.api.answer("问题", self.docs, "食材"))
        with patch.dict(os.environ, {"DASHSCOPE_WORKSPACE_ID": "bad.example/path"}):
            self.assertIn("error", self.api.answer("问题", self.docs, "食材"))
        self.assertIn("error", self.api.answer("问题", [], "做法"))
        send.assert_not_called()
        self.assertEqual(self.api.left, 1)

    @patch("bailian.urlopen")
    def test_plain(self, send):
        send.return_value = BytesIO(b'{"choices":[{"message":{"content":"ok"},"finish_reason":"stop"}]}')
        self.assertEqual(self.api.answer("问题", self.docs, "食材")["answer"], "ok")
        self.assertTrue(self.api.answer("问题", self.docs, "食材", self.fail)["cached"])
        self.assertIn("error", self.api.answer("另一个问题", self.docs, "做法"))
        send.assert_called_once()
        req = send.call_args.args[0]
        self.assertEqual(req.full_url, "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions")
        self.assertEqual(req.get_header("Authorization"), "Bearer mock")
        self.assertNotIn("Authorization", req.headers)
        data = json.loads(req.data)
        self.assertFalse(data["stream"])
        self.assertFalse(data["enable_thinking"])
        self.assertEqual(data["model"], "qwen4-max")
        self.assertEqual(data["max_tokens"], 350)
        self.assertIn("鸡蛋羹", data["messages"][1]["content"])

    @patch("bailian.urlopen")
    def test_stream(self, send):
        send.return_value = BytesIO((': heartbeat\n\ndata: {"choices":[{"delta":{"reasoning_content":"hidden"}}]}\n'
          'data: {"choices":[{"delta":{"content":"鸡"}}]}\r\n\r\n'
          'data: {"choices":[{"delta":{"content":"蛋"},"finish_reason":"stop"}]}\n'
          'data: {"choices":[]}\ndata: [DONE]\n').encode())
        chunks = []
        with patch.dict(os.environ, {"DASHSCOPE_WORKSPACE_ID": "ws-example"}):
            result = self.api.answer("问题", self.docs, "做法", chunks.append)
        self.assertEqual(chunks, ["鸡", "蛋"])
        self.assertEqual(result["answer"], "鸡蛋")
        self.assertTrue(self.api.answer("问题", self.docs, "做法")["cached"])
        req = send.call_args.args[0]
        self.assertTrue(json.loads(req.data)["stream"])
        self.assertEqual(req.full_url, "https://ws-example.cn-beijing.maas.aliyuncs.com/compatible-mode/v1/chat/completions")
        send.assert_called_once()

    @patch("bailian.urlopen")
    def test_incomplete_not_cached(self, send):
        send.return_value = BytesIO(b'data: {"choices":[{"delta":{"content":"part"}}]}\n')
        self.assertIn("error", self.api.answer("问题", self.docs, "食材", lambda x: None))
        self.assertFalse(self.api.cache)
        self.assertEqual(self.api.left, 0)

    @patch("bailian.urlopen")
    def test_private_error(self, send):
        from urllib.error import HTTPError
        send.side_effect = HTTPError("url", 401, "private", {}, BytesIO(b'{"error":{"message":"private"}}'))
        error = self.api.answer("问题", self.docs, "食材")["error"]
        self.assertNotIn("private", error)
        self.assertIn("401", error)
        send.assert_called_once()


if __name__ == "__main__":
    unittest.main()
