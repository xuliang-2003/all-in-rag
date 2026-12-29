"""Resolve selected Git LFS pointers only when bytes match the supplied digest."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data/C8/cook/dishes"
CACHE = HERE / ".cache"
FEATURED = ("宫保鸡丁 清蒸鲈鱼 扬州炒饭 蒜蓉空心菜 简易红烧肉 手撕包菜 油焖大虾 "
            "西红柿鸡蛋挂面 糖醋排骨 麻婆豆腐 凉拌鸡丝 意式肉酱面 烤蛋挞 啤酒鸭 "
            "虎皮青椒 日式咖喱饭 烤茄子 咖喱肥牛 香菇滑鸡 空气炸锅鸡翅中 "
            "小炒黄牛肉 土豆炖排骨 日式肥牛丼饭 白灼菜心 香煎五花肉 蒜香黄油虾 "
            "玉米排骨汤 西红柿牛腩 苏格兰蛋 回锅肉 芝麻烧饼 蚝油三鲜菇").split()


def photo_info(md, text):
    files = []
    for link in re.findall(r"!\[.*?\]\((.*?)\)", text):
        if "/" in link.removeprefix("./") or "\\" in link or ":" in link:
            continue
        path = md.parent / link
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"} and path.is_file():
            files.append(path)
    if files:
        src = next((x for x in files if x.stem == md.stem or "成品" in x.stem), files[0])
        if src.stat().st_size > 200:
            return src, src, None
        m = re.search(rb"sha256:([a-f0-9]{64})", src.read_bytes())
        if m:
            sha = m[1].decode()
            return src, CACHE / (sha + src.suffix), sha


def fetch(md):
    info = photo_info(md, md.read_text(encoding="utf-8-sig"))
    if not info:
        return
    src, dest, sha = info
    if dest.is_file():
        return
    url = "https://raw.githubusercontent.com/Anduin2017/HowToCook/master/dishes/"
    try:
        with urlopen(url + quote(src.relative_to(DATA).as_posix()), timeout=12) as response:
            body = response.read(12_000_000)
        if hashlib.sha256(body).hexdigest() == sha:
            dest.write_bytes(body)
            print(md.stem, dest.name, flush=True)
    except OSError:
        print("No image:", md.stem, flush=True)


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(fetch, (p for p in DATA.rglob("*.md") if p.stem in FEATURED)))
