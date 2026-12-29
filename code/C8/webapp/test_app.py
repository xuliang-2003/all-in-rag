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

    @patch("server.urlopen")
    def test_gateway_notice(self, send):
        mode, docs = self.search("宫保鸡丁怎么做")
        api = Budget()
        send.return_value = BytesIO(b'{"choices":[{"message":{"content":"Sorry, to prevent abuse of free resources..."}}]}')
        with patch.dict(os.environ, {"AIHUBMIX_API_KEY": "mock"}):
            self.assertTrue(api.answer("菜谱", docs, mode)["blocked"])
            self.assertIn("试用上限", api.answer("另一道菜", docs, mode)["error"])
        self.assertFalse(api.cache)
        send.assert_called_once()

    @patch("server.urlopen")
    def test_ai(self, send):
        mode, docs = self.search("宫保鸡丁怎么做")
        api = Budget(1)
        with patch.dict(os.environ, {"AIHUBMIX_API_KEY": "", "OPENAI_API_KEY": ""}):
            self.assertIn("error", api.answer("问题", docs, mode))
        send.assert_not_called()
        send.return_value = BytesIO(b'{"choices":[{"message":{"content":"ok"}}]}')
        with patch.dict(os.environ, {"AIHUBMIX_API_KEY": "mock"}):
            self.assertFalse(api.answer("问题", docs, mode)["cached"])
            self.assertTrue(api.answer("问题", docs, mode)["cached"])
            self.assertIn("error", api.answer("其他问题", docs, mode))
        send.assert_called_once()
        self.assertEqual(send.call_args.args[0].full_url, "https://aihubmix.com/v1/chat/completions")
        payload = json.loads(send.call_args.args[0].data)
        self.assertEqual(payload["model"], "coding-glm-5-turbo-free")
        self.assertFalse(payload["store"])
        self.assertLessEqual(payload["max_tokens"], 350)
        self.assertIn("宫保鸡丁", payload["messages"][1]["content"])


if __name__ == "__main__":
    unittest.main()
