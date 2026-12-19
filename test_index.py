# /// script
# requires-python = ">=3.10"
# dependencies = ["mdict-utils==1.3.14", "lxml>=5,<7", "lzokay==2.1.0"]
# ///
"""uv run test_index.py [待测 MDX 文件] [--sources 词典目录] [--previous 旧版文件]"""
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
    "潜水镜": "diving mask", "连体泳衣": "one-piece swimsuit",
    "卷纸": "toilet roll|paper towel", "被芯": "duvet insert",
    # Bedding, laundry, cleaning and personal care.
    "床笠": "fitted sheet", "抱枕": "throw pillow|cushion", "地毯": "carpet|rug",
    "地垫": "mat|doormat|bath mat", "晾衣架": "drying rack|clothes horse",
    "洗衣液": "liquid laundry detergent", "洗衣粉": "washing powder|powdered laundry detergent",
    "烘干机": "dryer|tumble dryer", "吸尘器": "vacuum cleaner|vacuum",
    "垃圾桶": "trash can|garbage can|bin", "回收桶": "recycling bin",
    "水龙头": "faucet|tap", "洗手池": "sink|washbasin", "洗手间": "restroom|bathroom|toilet",
    "马桶": "toilet|toilet bowl", "马桶刷": "toilet brush", "马桶搋子": "plunger",
    "免洗洗手液": "hand sanitizer", "棉花棒": "cotton swab|cotton bud",
    "牙线棒": "floss pick", "头绳": "hair tie|scrunchie",
    # Kitchen and food storage.
    "锅": "pot|pan|wok", "平底锅": "frying pan|skillet", "奶锅": "saucepan",
    "电饭煲": "rice cooker", "电饭锅": "rice cooker", "烧水壶": "kettle", "电热水壶": "electric kettle",
    "保温杯": "travel mug|insulated cup", "保温瓶": "vacuum flask|Thermos", "杯盖": "lid",
    "菜板": "cutting board|chopping board", "菜刀": "kitchen knife|cleaver|chef's knife",
    "漏勺": "slotted spoon|strainer", "盘子": "plate|dish|saucer", "餐具": "tableware|cutlery|flatware",
    "便当盒": "lunch box", "保鲜盒": "food storage container|airtight container",
    "保鲜袋": "food storage bag|freezer bag", "自封袋": "resealable bag|zip-top bag",
    "锡纸": "aluminum foil|aluminium foil", "烘焙纸": "parchment paper|baking paper",
    "烤盘": "baking sheet|baking tray", "量勺": "measuring spoon",
    "洗碗液": "dish soap|dishwashing liquid|washing-up liquid",
    "抹布": "cleaning cloth|dishcloth|rag", "百洁布": "scouring pad|sponge",
    # Power, cables and computers. Keep the capitalization of labels such as USB.
    "插座": "outlet|socket", "插排": "power strip", "插线板": "power strip", "排插": "power strip",
    "延长线": "extension cord|extension lead", "转接头": "adapter|adaptor",
    "充电头": "wall charger|power adapter", "电源适配器": "power adapter",
    "充电线": "charging cable", "USB线": "USB cable", "电源线": "power cord|power cable",
    "网线": "Ethernet cable|network cable", "耳机": "headphones|earbuds|headset",
    "耳塞": "earplugs", "蓝牙耳机": "wireless earbuds|wireless headphones",
    "移动硬盘": "external hard drive", "U盘": "USB flash drive|USB stick|thumb drive",
    "笔记本": "notebook|laptop", "笔记本电脑": "laptop|notebook computer", "台式机": "desktop computer",
    "显示器": "monitor|display", "摄像头": "webcam|security camera", "手机壳": "phone case",
    "手机膜": "screen protector", "钢化膜": "tempered glass screen protector",
    "手机支架": "phone stand|phone mount", "音箱": "speaker|loudspeaker",
    # Stationery and small objects.
    "圆珠笔": "ballpoint pen|ballpoint", "中性笔": "gel pen", "钢笔": "fountain pen",
    "自动铅笔": "mechanical pencil|propelling pencil", "马克笔": "marker|marker pen",
    "白板笔": "dry-erase marker|whiteboard marker", "订书针": "staple", "长尾夹": "binder clip",
    "便签纸": "sticky note|notepad", "打孔器": "hole punch", "图钉": "thumbtack|pushpin|drawing pin",
    "透明胶带": "clear tape|sticky tape", "双面胶": "double-sided tape", "封箱胶带": "packing tape",
    "固体胶": "glue stick", "纸箱": "cardboard box", "钥匙扣": "key ring|key chain",
    # Clothing, bags and accessories.
    "书包": "schoolbag|backpack", "单肩包": "shoulder bag", "斜挎包": "crossbody bag|messenger bag",
    "帆布包": "canvas bag|canvas tote bag", "钱包": "wallet|purse", "拖鞋": "slippers|slides|flip-flops",
    "球鞋": "sneakers|trainers", "跑鞋": "running shoes", "裤子": "pants|trousers",
    "短裤": "shorts", "T恤": "T-shirt", "卫衣": "sweatshirt|hoodie",
    "连帽卫衣": "hoodie|hooded sweatshirt", "毛衣": "sweater|jumper|cardigan",
    "外套": "jacket|coat", "羽绒服": "down jacket|puffer jacket",
    "裙子": "skirt|dress", "半身裙": "skirt", "毛线帽": "beanie",
    "眼镜": "glasses|eyeglasses|spectacles", "眼镜盒": "glasses case",
    # Airports, transport, cycling and sports.
    "行李": "luggage|baggage", "随身行李": "carry-on luggage|hand luggage",
    "托运行李": "checked baggage|checked luggage", "登机箱": "carry-on suitcase|carry-on",
    "拉杆箱": "rolling suitcase", "登机证": "boarding pass|boarding card",
    "机票": "plane ticket|airline ticket", "单程票": "one-way ticket|single ticket",
    "往返票": "round-trip ticket|return ticket", "安检": "security check|security checkpoint",
    "机场": "airport|airfield", "飞机场": "airport|airfield",
    "行李提取处": "baggage claim|baggage reclaim", "行李转盘": "baggage carousel",
    "过道座位": "aisle seat", "高铁": "high-speed rail|high-speed train",
    "地铁": "subway|metro|underground", "公交站": "bus stop", "人行道": "sidewalk|pavement",
    "斑马线": "crosswalk|pedestrian crossing|zebra crossing", "红绿灯": "traffic light|stoplight",
    "停车场": "parking lot|car park|parking garage", "停车位": "parking space",
    "加油站": "gas station|petrol station", "后备箱": "trunk|boot", "电梯": "elevator|lift",
    "扶梯": "escalator", "打气筒": "bike pump|pump", "自行车锁": "bike lock", "脚踏板": "pedal",
    "车把": "handlebars", "车铃": "bike bell", "水壶架": "bottle cage", "骑行手套": "cycling gloves",
    "护肘": "elbow pads", "瑜伽垫": "yoga mat", "跳绳": "jump rope|skipping rope",
    "羽毛球": "badminton|shuttlecock", "羽毛球拍": "badminton racket",
    # Campus, shopping and services.
    "公寓": "apartment|flat", "宿舍": "dorm|dormitory|residence hall",
    "食堂": "dining hall|cafeteria|canteen", "学生证": "student ID", "校园卡": "campus card",
    "作业": "homework|assignment", "论文": "paper|essay|thesis|dissertation",
    "成绩单": "transcript|report card", "课表": "class schedule|timetable", "助教": "teaching assistant",
    "实习": "internship", "小票": "receipt", "账单": "bill|check", "发票": "invoice",
    "外卖": "delivery|takeout|takeaway", "外带": "to go|takeaway", "打包盒": "to-go box|takeout container",
    "购物车": "shopping cart|shopping trolley", "快递": "package|parcel|courier",
}

# Any one of these equivalents must appear in the first five visible links.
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
    # Independent checks on terms primarily supplied by dictionary definitions.
    "枕头套": "pillowcase|pillow case", "床罩": "bedspread|coverlet", "毛毯": "blanket",
    "床上用品": "bedding|bed linen", "衣柜": "wardrobe|closet", "窗帘": "curtain|curtains",
    "洗衣机": "washing machine|washer", "洗衣篮": "laundry basket|hamper", "晾衣绳": "clothesline|washing line",
    "熨斗": "iron", "扫帚": "broom", "簸箕": "dustpan", "拖把": "mop",
    "空调": "air conditioner|air conditioning", "遥控器": "remote|remote control",
    "加湿器": "humidifier", "风扇": "fan", "台灯": "desk lamp|table lamp|reading lamp",
    "灯泡": "light bulb|bulb", "卷尺": "tape measure|measuring tape", "螺丝刀": "screwdriver",
    "钳子": "pliers", "锤子": "hammer", "电钻": "power drill|electric drill|drill",
    "扳手": "wrench|spanner", "工具箱": "toolbox|tool box|toolkit", "梯子": "ladder",
    "护发素": "conditioner|hair conditioner", "牙签": "toothpick", "浴帽": "shower cap",
    "漱口水": "mouthwash", "剃须刀": "razor|shaver", "镊子": "tweezers",
    "叉子": "fork", "吸管": "straw|drinking straw", "汤勺": "ladle", "炒锅": "wok",
    "高压锅": "pressure cooker", "烤箱": "oven", "冰柜": "freezer", "洗碗机": "dishwasher",
    "咖啡机": "coffee maker|coffeemaker|coffee machine", "开罐器": "can opener|tin opener",
    "水果刀": "paring knife|fruit knife", "擀面杖": "rolling pin", "削皮器": "peeler",
    "杯垫": "coaster", "茶杯": "teacup|tea cup", "碗": "bowl", "量杯": "measuring cup|measuring jug",
    "路由器": "router", "硬盘": "hard disk|hard drive", "触控板": "trackpad|touchpad",
    "平板电脑": "tablet|tablet computer", "鼠标": "mouse", "麦克风": "microphone|mic",
    "荧光笔": "highlighter", "铅笔": "pencil", "直尺": "ruler", "安全别针": "safety pin",
    "胶水": "glue", "文件夹": "folder|file", "碎纸机": "shredder|paper shredder",
    "白板": "whiteboard", "黑板": "blackboard|chalkboard", "粉笔": "chalk",
    "书架": "bookshelf|bookcase", "书签": "bookmark", "书桌": "desk", "名片": "business card",
    "牛仔裤": "jeans", "袜子": "sock|socks", "衬衫": "shirt", "夹克": "jacket",
    "连衣裙": "dress", "棒球帽": "baseball cap", "凉鞋": "sandal|sandals", "雨衣": "raincoat",
    "太阳镜": "sunglasses", "拉链": "zipper|zip", "零钱包": "coin purse|change purse|purse",
    "护照": "passport", "签证": "visa", "登机口": "gate|boarding gate",
    "靠窗座位": "window seat", "空乘人员": "flight attendant", "航班": "flight",
    "出租车": "taxi|cab", "火车站": "railway station|train station|station", "站台": "platform",
    "安全带": "seat belt|seatbelt|safety belt", "方向盘": "steering wheel", "驾照": "driver's license|driving licence",
    "轮胎": "tire|tyre", "内胎": "inner tube", "刹车": "brake|brakes", "车座": "saddle|seat",
    "呼吸管": "snorkel", "浮板": "float|kickboard", "跑步机": "treadmill", "哑铃": "dumbbell|dumb-bell",
    "网球拍": "tennis racket|tennis racquet", "乒乓球": "table tennis|ping-pong", "排球": "volleyball",
    "图书馆": "library", "教室": "classroom", "课本": "textbook|coursebook", "实验室": "lab|laboratory",
    "奖学金": "scholarship", "学费": "tuition|tuition fees", "学分": "credit|credits",
    "研究生": "graduate student|postgraduate", "本科生": "undergraduate|undergrad",
    "截止日期": "deadline|closing date", "简历": "cv|résumé|resume|curriculum vitae", "实习生": "intern",
    "面试": "interview", "超市": "supermarket", "收银台": "checkout|till", "收银员": "cashier",
    "信用卡": "credit card", "借记卡": "debit card", "自动取款机": "atm|cash machine",
    "零钱": "change|small change", "优惠券": "coupon|voucher", "小费": "tip|gratuity",
    "收据": "receipt", "菜单": "menu", "购物袋": "shopping bag|carrier bag", "邮票": "stamp|postage stamp",
}
FIRST = {
    "泳镜": "swimming goggles", "泳衣": "swimsuit", "纸巾": "tissue",
    "杯子": "cup", "被子": "quilt", "饭盒": "lunch box", "洗衣液": "liquid laundry detergent",
    "马桶": "toilet", "平底锅": "frying pan", "网线": "Ethernet cable", "耳机": "headphones",
    "笔记本": "notebook", "笔记本电脑": "laptop", "手机壳": "phone case", "插座": "outlet",
    "充电头": "wall charger", "订书针": "staple", "短裤": "shorts", "打气筒": "bike pump",
    "飞机场": "airport", "羽毛球": "badminton", "后备箱": "trunk", "成绩单": "transcript", "作业": "homework",
    "实习": "internship", "小票": "receipt", "账单": "bill", "发票": "invoice",
}
ABSENT = {
    "纸巾": {"towel", "handkerchief"}, "泳镜": {"goggle", "ski goggles"}, "杯子": {"trophy"},
    "充电线": {"data cable", "power bank"}, "网线": {"charging cable"}, "插排": {"extension cord"},
    "随身行李": {"checked baggage"}, "托运行李": {"carry-on luggage"},
    "羽毛球拍": {"shuttlecock"}, "订书针": {"stapler"}, "免洗洗手液": {"liquid hand soap"},
}
TARGETS = {
    ("泳镜", "swimming goggles"): "goggles", ("泳衣", "swimsuit"): "swimsuit",
    ("纸巾", "paper towel"): "paper towel", ("被套", "duvet cover"): "duvet",
    ("被子", "duvet"): "duvet", ("床笠", "fitted sheet"): "sheet", ("电饭煲", "rice cooker"): "cooker",
    ("插排", "power strip"): "socket", ("USB线", "USB cable"): "cable", ("网线", "Ethernet cable"): "cable",
    ("U盘", "USB flash drive"): "flash drive", ("T恤", "T-shirt"): "T-shirt",
    ("学生证", "student ID"): "ID card", ("随身行李", "carry-on luggage"): "luggage",
    ("打气筒", "bike pump"): "pump", ("瑜伽垫", "yoga mat"): "mat", ("小票", "receipt"): "receipt",
}
HINTS = {
    "泳镜": ["swim goggles"], "泳衣": ["统称"], "纸巾": ["擦鼻", "餐桌", "厨房"],
    "被子": ["绗缝", "被套", "美式"], "杯子": ["玻璃杯", "马克杯"], "洗手间": ["公共场所", "做客"],
    "水龙头": ["美式", "英式"], "耳机": ["头戴", "麦克风"], "网线": ["路由器"],
    "笔记本": ["笔记", "电脑"], "裙子": ["半身裙", "连衣裙"], "羽毛球": ["运动", "球拍"],
    "行李": ["不可数", "a piece of luggage"], "成绩单": ["课程", "中小学"], "作业": ["不可数", "two assignments"],
    "外卖": ["送到", "自取", "英式"], "账单": ["餐厅", "电费"],
}


def page_from_record(data):
    # An empty page should fail that query, not abort the rest of the audit.
    return html.fromstring(data.decode()) if data.strip() else html.Element("div")


def evaluate(path):
    found = {}
    for key, data in MDX(str(path)).items():
        term = key.decode()
        if term in CASES or term in ALTERNATIVES:
            found[term] = page_from_record(data)
    passed = 0
    for term, required in CASES.items():
        if term not in found:
            print(f"{term}：缺入口")
            continue
        page = found[term]
        # Exclusions apply to the whole page. Hidden hints or links cannot count as answers.
        all_labels = {a.text_content().strip() for a in page.xpath("//a")}
        unwanted = all_labels & ABSENT.get(term, set())
        for details in page.xpath("//details"):
            details.drop_tree()
        visible = page.xpath("//a")[:6]
        labels = [a.text_content().strip() for a in visible]
        targets = {a.text_content().strip(): a.get("href") for a in visible}
        missing = set(required.split("|")) - set(labels)
        hints = [h for h in HINTS.get(term, []) if h not in page.text_content()]
        routes = [(w, head) for (q, w), head in TARGETS.items()
                  if q == term and targets.get(w) != "entry://" + head]
        first = term not in FIRST or labels[:1] == [FIRST[term]]
        if missing or unwanted or hints or routes or not first:
            print(term, labels, "缺少", sorted(missing), "多余", sorted(unwanted),
                  "应排第一", FIRST.get(term) if not first else "-", "缺提示", hints, "跳转异常", routes)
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
        nodes = page_from_record(data).xpath("//a")
        if not nodes:
            errors.append((word, "没有可点击的英文"))
        labels = set()
        for node in nodes:
            links += 1
            label = node.text_content().strip().casefold()
            if label in labels:
                errors.append((word, f"重复的英文表达：{label}"))
            labels.add(label)
            href = node.get("href", "")
            if not label or not href.startswith("entry://") or href[8:] not in heads:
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
    if args.previous and not args.sources:
        parser.error("--previous 需要同时指定 --sources")
    passed = evaluate(args.index)
    if args.sources:
        passed = audit(args.index, args.sources, args.previous) and passed
    sys.exit(0 if passed else 1)
