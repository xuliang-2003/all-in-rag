"""Manual smoke test. One short AIHubMix request, never part of setup or unit tests."""
import json
from urllib.request import Request, urlopen

if __name__ == "__main__":
    url = "http://127.0.0.1:8000/api/"
    question = "西红柿炒鸡蛋需要哪些主要原料？只用一句话回答。"
    with urlopen(url + "catalog", timeout=5) as response:
        state = json.load(response)
    print("Recipes", len(state["items"]), "BGE", state["dense"], "AIHubMix configured", state["ai"])
    for action in ("search", "answer"):
        if action == "answer" and not state["ai"]:
            break
        request = Request(url + action, data=json.dumps({"question": question, "provider": "aihubmix"}).encode(),
                          headers={"Content-Type": "application/json", "X-Recipe-App": "1"})
        with urlopen(request, timeout=35) as response:
            result = json.load(response)
        if action == "search":
            print(result["mode"], [d["name"] for d in state["items"] if d["id"] in result["ids"]])
            if not result["ids"]:
                break
        else:
            print(result.get("answer") or result.get("error"), "remaining", result.get("left"))
