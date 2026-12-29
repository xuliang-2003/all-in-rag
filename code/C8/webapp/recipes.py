from collections import Counter, defaultdict
import hashlib
import math
import re

from photos import DATA, FEATURED, photo_info

CATEGORIES = dict(meat_dish="荤菜", vegetable_dish="素菜", aquatic="水产", staple="主食",
                  breakfast="早餐", soup="汤羹", dessert="甜品", drink="饮品", condiment="调料")
CATEGORIES["semi-finished"] = "半成品"
ALIASES = {"番茄": "西红柿", "炒蛋": "炒鸡蛋", "马铃薯": "土豆", "洋芋": "土豆",
           "宫爆鸡丁": "宫保鸡丁", "早饭": "早餐", "甜点": "甜品", "海鲜": "水产",
           "汤类": "汤羹", "肉菜": "荤菜", "蔬菜": "素菜", "饮料": "饮品"}
INGREDIENTS = ("西红柿 土豆 鸡蛋 牛肉 牛腩 猪肉 五花肉 鸡腿 鸡翅 鸡胸 鸡肉 排骨 豆腐 茄子 "
               "黄瓜 西兰花 青椒 虾仁 大虾 白菜 包菜 南瓜 蘑菇 香菇 胡萝卜 玉米 洋葱 豆角 "
               "鱼肉 鲈鱼 菠菜 羊肉 冬瓜 面条 米饭 牛奶 鸭肉 金针菇 花生 莲藕 山药").split()
ORDER = ("宫保鸡丁 白灼菜心 油焖大虾 玉米排骨汤 香煎五花肉 日式咖喱饭 啤酒鸭 烤蛋挞 "
         "小炒黄牛肉 意式肉酱面 简易红烧肉 空气炸锅鸡翅中 麻婆豆腐 日式肥牛丼饭 "
         "芝麻烧饼 蒜香黄油虾").split()
HEADINGS = ["简介", "必备原料和工具", "计算", "操作", "附加内容"]


def clean(text):
    text = re.sub(r"!\[.*?\]\(.*?\)(?=\s|$)", "", text)
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"(?m)^.*(?:发现问题|欢迎.*Pull Request|预估烹饪难度).*$", "", text)
    text = re.sub(r"(?m)^\s*(?:[-*+] |\d+[.、] |#+ *)", "", text)
    return re.sub(r"\n+", "\n", text.replace("**", "").replace("\x60", "")).strip()


def normalize(q):
    for word, target in ALIASES.items():
        q = q.replace(word, target)
    return re.sub(r"[^\w]", "", q.lower())


def tokens(text):
    for word in re.findall(r"[\u4e00-\u9fff]+|[a-z0-9]+", text.lower()):
        yield from word
        for i in range(1, len(word)):
            yield word[i-1:i+1]


def load():
    for file in sorted(DATA.rglob("*.md")):
        path = file.relative_to(DATA)
        if path.parts[0] not in CATEGORIES:
            continue
        raw = file.read_text(encoding="utf-8-sig")
        sections = re.split(r"^##\s+(?:必备原料和工具|计算|操作|附加内容)\s*$", raw, flags=re.M)
        if len(sections) != 5:
            raise ValueError(f"Unexpected recipe structure: {path}")
        sections[0] = re.sub(r"^#.*", "", sections[0].strip())
        parts = [clean(x) for x in sections]
        photo = photo_info(file, raw) if file.stem in FEATURED else None
        img = photo[1] if photo and photo[1].is_file() else None
        uid = hashlib.sha256(path.as_posix().encode()).hexdigest()[:12]
        yield dict(id=uid, name=file.stem, category=CATEGORIES[path.parts[0]],
                   stars=len(re.search("★+", raw)[0]), path=path.as_posix(),
                   parts=parts, img=img)


class Kitchen:
    def __init__(self):
        self.docs = {d["id"]: d for d in load()}
        self.vectors = None
        self.chunks, self.sizes = [], []
        self.postings = defaultdict(list)
        self.parents = []
        for uid, d in self.docs.items():
            for heading, content in zip(HEADINGS, d["parts"]):
                if not content:
                    continue
                title = f'{d["name"]} {d["category"]} {d["stars"]}星 {heading}'
                # Keep long step lists searchable within the encoder's token window.
                for start in range(0, len(content), 210):
                    chunk = title + "\n" + content[start:start+228]
                    freq = Counter(tokens(chunk))
                    for tok, count in freq.items():
                        self.postings[tok].append((len(self.chunks), count))
                    self.sizes.append(sum(freq.values()))
                    self.chunks.append(chunk)
                    self.parents.append(uid)
        self.avg = sum(self.sizes) / len(self.sizes)
        self.featured = [uid for name in ORDER for uid, d in self.docs.items()
                         if d["name"] == name]
        if not self.featured:
            raise RuntimeError("Missing chapter 8 recipe files")

    def bm25(self, query):
        scores = Counter()
        for term in set(tokens(query)):
            hits = self.postings.get(term, ())
            idf = math.log((len(self.chunks) + 1) / (len(hits) + 0.5))
            for i, count in hits:
                scores[i] += idf * count * 2.5 / (count + 1.5 * (0.25 + 0.75*self.sizes[i]/self.avg))
        return [i for i, _ in scores.most_common()]

    def retrieve(self, question):
        q = normalize(question)
        category = next((v for v in CATEGORIES.values() if v in q and v != "调料"), "")
        if not category and re.search("喝.*汤|推荐.*汤$|煲汤", q):
            category = "汤羹"
        easy = bool(re.search("简单|快手|新手|容易|入门|懒人", q))
        mode = ("食材" if re.search("食材|原料|调料|用量|配料|材料|需要什么|多少", q)
                else "做法" if re.search("怎么|做法|步骤|如何|制作", q) else "推荐")
        names = {uid: normalize(d["name"]) for uid, d in self.docs.items()}
        exact = [n for n in names.values() if len(n) >= 2 and n in q]
        if exact:
            name = max(exact, key=len)
            category, easy = "", False
            if mode == "推荐" and "推荐" not in q:
                mode = "做法"
        else:
            name = ""
        ingredients = [x for x in INGREDIENTS if x in q]
        core = re.sub(r"推荐|几个|几道|一些|一下|什么|可以|怎么|如何|需要|好吃|想吃|今天|晚饭|"
                      r"中午|晚上|做法|食材|材料|配料|步骤|请问|一道|有什么|家常菜|哪些|能做|"
                      r"简单|新手|好做|适合|帮我|家里|我有|还有|只有|的|吃|做|菜|和|有|吗", "", q)
        lookup = name or " ".join(ingredients) or core
        if not lookup and not category and not easy:
            if not re.search("吃什么|推荐|家常菜|晚饭|午饭", q):
                return mode, []
            return mode, self.featured[:4]
        query = " ".join([lookup, category, "必备原料和工具" if mode == "食材" else
                          "操作" if mode == "做法" else ""])
        rankings = [self.bm25(query)]
        if self.vectors is not None:
            rankings.append(self.vectors.rank(query))
        rrf = Counter()
        for ranking in rankings:
            for rank, idx in enumerate(ranking):
                rrf[idx] += 1 / (60 + rank)
        by_parent = defaultdict(float)
        for idx, score in rrf.items():
            parent = self.parents[idx]
            by_parent[parent] = max(score, by_parent[parent])
        results = []
        for uid, d in self.docs.items():
            title = names[uid]
            if category and d["category"] != category or easy and d["stars"] > 2:
                continue
            if name and name != title:
                continue
            hay = title + normalize(" ".join(d["parts"][1:3]))
            if ingredients and not name and not all(x in hay for x in ingredients):
                continue
            if "不辣" in q and re.search("辣椒|小米辣|辣酱|辣油", hay):
                continue
            if not (category or ingredients or name or easy or "不辣" in q) and core:
                if core not in hay and not any(core[i:i+2] in hay for i in range(len(core)-1)):
                    continue
            score = by_parent[uid] + 0.04 * sum(x in title for x in ingredients)
            if lookup and lookup in title:
                score += 0.15
            if category and not ingredients:
                score += 0.008 * bool(d["img"])
            results.append((score, uid))
        results.sort(reverse=True)
        return mode, [uid for _, uid in results[:4]]
