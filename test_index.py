# /// script
# requires-python = ">=3.10"
# dependencies = ["mdict-utils==1.3.14", "lxml>=5,<7", "lzokay==2.1.0"]
# ///
"""uv run --with lxml --with mdict-utils python test_index.py [待测 MDX 文件]"""
import argparse
from pathlib import Path
import sys
from lxml import html
from sources import MDX, dictionary_files, distinct_files

# Each expected expression should be visible among the first six links.
CASES = {
    "泳镜": "swimming goggles", "游泳镜": "swimming goggles", "游泳护目镜": "swimming goggles",
    "泳衣": "swimsuit|bathing suit", "游泳衣": "swimsuit|bathing suit", "泳装": "swimwear|swimsuit",
    "泳帽": "swimming cap", "泳裤": "swimming trunks", "泳池": "swimming pool",
    "滑雪镜": "ski goggles", "护目镜": "goggles", "防晒霜": "sunscreen", "脚蹼": "flipper",
    "纸巾": "tissue|napkin|paper towel", "面巾纸": "tissue", "抽纸": "tissue", "手帕纸": "tissue",
    "餐巾纸": "napkin", "餐纸": "napkin", "厨房纸": "paper towel", "厨房用纸": "paper towel",
    "湿巾": "wet wipe", "湿纸巾": "wet wipe", "厕纸": "toilet paper", "卫生纸": "toilet paper",
    "卷筒卫生纸": "toilet roll", "杯子": "cup|glass|mug", "水杯": "cup|glass",
    "被子": "quilt|duvet|comforter", "被套": "duvet cover", "被罩": "duvet cover",
    "枕套": "pillowcase", "床单": "sheet", "钥匙": "key", "沙发": "sofa|couch",
    "帽子": "hat|cap", "勺子": "spoon", "锅铲": "spatula", "打蛋器": "whisk", "饭盒": "lunch box",
    "保鲜膜": "plastic wrap", "垃圾袋": "bin bag", "洗洁精": "washing-up liquid", "毛巾": "towel",
    "浴巾": "bath towel", "洗手液": "liquid hand soap", "沐浴露": "shower gel", "指甲剪": "nail clippers",
    "牙线": "dental floss", "棉签": "cotton bud", "洗发水": "shampoo", "双肩包": "backpack",
    "人字拖": "flip-flops", "运动鞋": "sneaker", "雨伞": "umbrella", "隐形眼镜": "contact lens",
    "鼠标垫": "mouse pad", "便利贴": "sticky note", "耳塞式耳机": "earbuds",
    "充电宝": "power bank", "数据线": "data cable", "骑行头盔": "cycling helmet",
    "订书机": "stapler", "卷笔刀": "pencil sharpener", "马克杯": "mug", "衣架": "hanger",
}
ALTERNATIVES = {
    "剪刀": "scissors",
    "牙刷": "toothbrush",
    "牙膏": "toothpaste",
    "肥皂": "soap",
    "梳子": "comb",
    "吹风机": "hairdryer|hair dryer",
    "浴缸": "bathtub|bath",
    "浴帘": "shower curtain",
    "浴袍": "bathrobe|dressing gown",
    "绷带": "bandage",
    "温度计": "thermometer",
    "水壶": "kettle|water bottle",
    "砧板": "chopping board|cutting board",
    "漏斗": "funnel",
    "开瓶器": "bottle opener",
    "筷子": "chopsticks|chopstick",
    "围裙": "apron",
    "微波炉": "microwave|microwave oven",
    "冰箱": "fridge|refrigerator",
    "烤面包机": "toaster",
    "枕头": "pillow",
    "床垫": "mattress",
    "毯子": "blanket",
    "百叶窗": "blinds|blind|venetian blind",
    "门铃": "doorbell",
    "插头": "plug",
    "电池": "battery",
    "手电筒": "flashlight|torch",
    "打印机": "printer",
    "键盘": "keyboard",
    "回形针": "paper clip|paperclip",
    "信封": "envelope",
    "橡皮擦": "eraser|rubber",
    "手套": "glove|gloves",
    "围巾": "scarf",
    "鞋带": "shoelace|shoelaces",
    "行李箱": "suitcase",
    "登机牌": "boarding pass|boarding card",
    "游泳圈": "swim ring|rubber ring|swimming ring",
    "护膝": "knee pad|knee pads",
}
FIRST = {"泳镜": "swimming goggles", "泳衣": "swimsuit", "纸巾": "tissue"}
ABSENT = {"纸巾": {"towel", "handkerchief"}, "泳镜": {"goggle", "ski goggles"}, "杯子": {"trophy"}}
TARGETS = {("泳镜", "swimming goggles"): "goggles", ("泳衣", "swimsuit"): "swimsuit",
           ("纸巾", "paper towel"): "paper towel", ("被套", "duvet cover"): "duvet"}
HINTS = {"泳镜": ["swim goggles"], "泳衣": ["统称"], "纸巾": ["擦鼻", "餐桌", "厨房"]}


def evaluate(path):
    found = {}
    for key, data in MDX(str(path)).items():
        term = key.decode()
        if term in CASES or term in ALTERNATIVES:
            found[term] = html.fromstring(data.decode())
    passed = 0
    for term, required in CASES.items():
        if term not in found:
            print(f"{term}：缺入口")
            continue
        page = found[term]
        visible_links = page.xpath('//a[not(ancestor::details)]')
        labels = [a.text_content().strip() for a in visible_links]
        targets = {a.text_content().strip(): a.get("href") for a in page.xpath("//a")}
        missing = set(required.split("|")) - set(labels[:6])
        unwanted = set(targets) & ABSENT.get(term, set())
        hints = all(h in page.text_content() for h in HINTS.get(term, []))
        routes = all(targets.get(w) == "entry://"+head for (q,w),head in TARGETS.items() if q == term)
        first = term not in FIRST or labels[:1] == [FIRST[term]]
        if missing or unwanted or not all((first, hints, routes)):
            print(term, labels[:6], "缺少", sorted(missing), "多余", sorted(unwanted), "首词/提示/跳转", first,hints,routes)
            continue
        passed += 1
    for term, choices in ALTERNATIVES.items():
        links = found[term].xpath('//a[not(ancestor::details)]') if term in found else []
        shown = {a.text_content().strip().lower() for a in links[:5]}
        if shown.intersection(choices.split("|")):
            passed += 1
        else:
            print(term, "前五项缺少", choices)
    total = len(CASES) + len(ALTERNATIVES)
    print(f"通过 {passed}/{total}")
    return passed == total


def audit(path, root, previous=None):
    heads = set()
    from build_index import read_source
    for i, path_in in enumerate(distinct_files(dictionary_files(root), lambda *_: None)):
        try:
            book = read_source(path_in, i)
        except (MemoryError, InterruptedError):
            raise
        except Exception:
            continue
        if book and book[0]:
            heads.update(book[1])
        del book
    seen, errors = set(), []
    links = 0
    for key, data in MDX(str(path)).items():
        word = key.decode()
        if word in seen:
            errors.append((word, "重复的中文入口"))
        seen.add(word)
        nodes = html.fromstring(data.decode()).xpath("//a")
        if not nodes:
            errors.append((word, "没有可点击的英文"))
        for node in nodes:
            links += 1
            href = node.get("href", "")
            if not node.text_content().strip() or not href.startswith("entry://") or href[8:] not in heads:
                errors.append((word, href))
    if previous:
        old = {k.decode() for k in MDX(str(previous)).keys()}
        errors.extend((w, "旧入口丢失") for w in old-seen)
        print(f"保留旧入口 {len(old & seen):,}/{len(old):,}，新增 {len(seen-old):,}")
    print(f"检查 {len(seen):,} 个入口、{links:,} 个链接，发现 {len(errors)} 处问题")
    for error in errors[:10]:
        print(error)
    return not errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path, nargs="?", default=Path(__file__).with_name("中文反查.mdx"))
    parser.add_argument("--sources", type=Path, help="检查全部跳转在采用的源词库中是否有对应词条")
    parser.add_argument("--previous", type=Path, help="对比旧版中文入口，配合 --sources 使用")
    args = parser.parse_args()
    passed = evaluate(args.index)
    if args.sources:
        passed = audit(args.index, args.sources, args.previous) and passed
    sys.exit(0 if passed else 1)
