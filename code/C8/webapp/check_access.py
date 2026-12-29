"""Manual model discovery. Do not print keys, headers or raw provider responses."""
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen



def explain(error):
    body = error.read(32000).decode("utf-8", "ignore").lower()
    for hint, words in [
        ("HTML gateway / network policy", ("<html", "cloudflare", "error code: 1010")),
        ("IP policy", ("ip not", "ip address", "ip is", "ip whitelist", "ip 白名单", "ip不", "ip 限制")),
        ("region policy", ("region", "country", "地区", "区域")),
        ("account credit", ("balance", "quota", "余额", "额度")),
        ("model policy", ("model", "模型")),
        ("key authorization", ("api key", "invalid token", "令牌", "密钥")),
    ]:
        if any(word in body for word in words):
            return hint
    return "unclassified"


if __name__ == "__main__":
    from server import MODEL, gateway_key
    key = gateway_key()
    if not key:
        print("AIHubMix: missing credential")
    else:
        req = Request("https://aihubmix.com/v1/models", headers={"User-Agent": "CookRAG/1.0"})
        req.add_unredirected_header("Authorization", "Bearer " + key)
        try:
            with urlopen(req, timeout=15) as res:
                ids = {row["id"] for row in json.load(res)["data"]}
            choices = [MODEL, "gpt-4.1-nano", "gpt-4o-mini", "deepseek-chat", "qwen-plus", "qwen-turbo"]
            print("AIHubMix catalog OK, listed candidates:", [name for name in choices if name in ids])
        except HTTPError as err:
            print("AIHubMix catalog HTTP", err.code, explain(err))
        except Exception as err:
            print("AIHubMix catalog unavailable:", type(err).__name__)
