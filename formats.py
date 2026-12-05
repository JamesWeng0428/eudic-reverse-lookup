"""Extract bilingual definitions; identify entry structure independently of filename."""
from functools import lru_cache
import re
from lxml import etree, html

HAN_TEXT = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
POS_LINE = re.compile(r"^\s*(?:\d+[.)、]\s*)?(n|v|vt|vi|adj|adv|prep|conj|pron|num|interj)\.\s*(.+)$", re.I)
SHORT_GLOSSES = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]{1,14}(?:\s*[,;，；、/]\s*[\u3400-\u4dbf\u4e00-\u9fff]{1,14})*[。；;]?")
EXCLUDED = set("""ex-g x-g xs sentence sentences example-group example-translation eg-zh usage-note idioms idiom-g reference crossref xref labelx label-g labels-g l xi variants sense-examples x xt ex exa examp example examples example-sentence exas dexamp eg usage note labels label labelx undt cf colloc collocate quotation quote translation-example idiom idm-g pv-g dr-g un-g cl-g script style head footer nav""".split())
DEFINITION = set("def definition meaning gloss ddef def-block defblock".split())
TRANSLATION = set("translation trans tran dtrans gloss-zh def-zh def-cn def_cn defcn trans-zh zh-def chinese-definition".split())
CHINESE = set("chn zh zh-cn cn chinese".split())


@lru_cache(maxsize=512)
def markers(tag, classes):
    return {tag, *classes.lower().split()}


def marks(node):
    return markers(node.tag, node.get("class", ""))


def excluded(node):
    for ancestor in (node, *node.iterancestors()):
        flags = marks(ancestor)
        if flags & EXCLUDED or any(isinstance(f, str) and f.startswith(
            ("example-", "example_", "examp-", "usage-", "usage_", "label-", "sentence-", "sentence_")
        ) for f in flags):
            return True
    return False


COLLINS = etree.XPath('//div[@class="collins_en_cn"]/div/span[@tid]/following-sibling::span[1]')
LONGMAN = etree.XPath('//span[@class="def"]/tran')
OXFORD = etree.XPath('//def/chn')
OALD10 = etree.XPath("//deft/chn")
COBUILD = etree.XPath('//*[contains(concat(" ",normalize-space(@class)," ")," C1_explanation_box ")]/*[contains(concat(" ",normalize-space(@class)," ")," C1_text_blue ")]')
OLD_LONGMAN = etree.XPath('//font[translate(@color,"ABCDEF","abcdef")="#ff5000"]')
EXCLUDED_LONGMAN = {"at-link", "phrvbentry", "runon", "collocate", "exas", "lexunit"}


def plain_rows(lines):
    for line in lines:
        match = POS_LINE.fullmatch(line.strip())
        if match and SHORT_GLOSSES.fullmatch(match[2]):
            yield "词性简释", match[2], "", match[1].lower() == "n", None, 0


def generic_rows(page):
    for node in page.iter():
        if not isinstance(node.tag, str):
            continue
        flags = marks(node)
        is_zh = bool(flags & CHINESE) or node.get("lang", "").lower().startswith("zh")
        previous = node.getprevious()
        paired = previous is not None and bool(marks(previous) & DEFINITION)
        parent = node.getparent()
        if not paired and previous is not None and parent is not None and "sense" in marks(parent):
            # Unnamed bilingual spans directly within a sense: require a lexical
            # translation and an adjacent English definition, excluding metadata.
            paired = (isinstance(previous.tag, str) and not excluded(previous)
                      and not marks(previous) & {"pos", "grammar", "register"}
                      and bool(SHORT_GLOSSES.fullmatch(node.text_content().strip()))
                      and bool(re.fullmatch(r"[A-Za-z][A-Za-z' ,()-]* [A-Za-z' ().-]+", previous.text_content().strip())))
        if not (is_zh or flags & (TRANSLATION | DEFINITION) or paired):
            # Some lightweight dictionaries put the POS in a separate inline tag.
            if node.tag in {"b", "strong", "i", "em", "span", "pos"} and node.tail and node.text and not len(node) and len(node.text.strip()) <= 7 and not excluded(node):
                yield from plain_rows([(node.text + " " + node.tail).strip()])
            continue
        if excluded(node) or any(isinstance(c.tag, str) and marks(c) & EXCLUDED for c in node.iterdescendants()):
            continue
        ancestors = list(node.iterancestors())
        context = any(marks(a) & DEFINITION for a in ancestors)
        if is_zh and not (context or paired or flags & (TRANSLATION | DEFINITION)
                          or any("sense" in marks(a) for a in ancestors)):
            continue
        gloss = node.text_content().strip()
        if not gloss:
            continue
        if HAN_TEXT.search(gloss) and not re.search(r"[A-Za-z!?！？]|[。].+", gloss):
            english = previous.text_content() if paired else ""
            yield "通用释义标签", gloss, english, False, None, 0
    # Compact POS definitions also occur inside otherwise unmarked HTML.
    for text in page.xpath('//text()[not(ancestor::script or ancestor::style)]'):
        if POS_LINE.match(text.strip()) and not excluded(text.getparent()):
            yield from plain_rows(text.splitlines())


def definitions(word, markup):
    if not HAN_TEXT.search(markup):
        return
    if "<" not in markup:
        yield from plain_rows(markup.splitlines())
        return
    try:
        page = html.fromstring(markup)
    except (etree.ParserError, ValueError):
        return
    lower = markup.lower()
    if "collins_en_cn" in lower:
        for node in COLLINS(page):
            part = node.getprevious().text_content()
            if any(x in part for x in ("PHRASE", "PHRASAL VERB", "习语", "短语动词")):
                continue
            gloss = node.text_content().strip()
            if not gloss:
                continue
            english = node.getparent().text_content().partition(gloss)[2].split("【", 1)[0]
            noun = "名词" in part and "代名词" not in part and "动名词" not in part
            form = None
            if "N-PLURAL" in part:
                bold = node.xpath("following-sibling::b[1]")
                if bold and bold[0].text_content().lower() in {word.lower()+"s", word.lower()+"es"}:
                    form = bold[0].text_content()
            yield "柯林斯", gloss, english, noun, form, 0
        return
    if "c1_explanation_box" in lower:
        for node in COBUILD(page):
            box = node.getparent()
            label = box.xpath('string(./*[@class="C1_explanation_label"])')
            if "PHRASE" not in label and "短语" not in label:
                gloss = node.text_content().strip()
                if not gloss:
                    continue
                english = box.text_content().partition(gloss)[2].strip()
                first = re.match(r"[A-Za-z]+", english)
                form = None
                if "N-PLURAL" in label and first and first[0].lower() in {word.lower()+"s", word.lower()+"es"}:
                    form = first[0]
                yield "柯林斯 COBUILD", gloss, english, "名词" in label, form, 0
        return
    longman = LONGMAN(page) if "<tran" in lower else []
    if longman:
        levels = page.xpath('//span[contains(@class,"level tooltip")][1]/text()')
        priority = max((x.count("●") for x in levels), default=0)
        for node in longman:
            parent = node.getparent()
            if any(EXCLUDED_LONGMAN.intersection(a.get("class", "").split()) for a in node.iterancestors()):
                continue
            if parent.getparent() is not None and parent.getparent().xpath('./span[@class="lexunit"]'):
                continue
            parts = node.xpath('ancestor::span[@class="entryhead"][1]/span[@class="pos"]/text()')
            gloss = node.text_content().strip()
            if not gloss:
                continue
            yield "朗文", gloss, parent.text_content().partition(gloss)[0], "noun" in (s.strip() for s in parts), None, priority
        return
    if "#ff5000" in lower:
        nodes = OLD_LONGMAN(page)
        if nodes:
            for node in nodes:
                raw = node.text_content().strip()
                if not raw.startswith("•"):
                    continue
                # A bold phrase immediately before the definition names a separate expression.
                english = node.xpath("preceding-sibling::font[1]")
                if not english or english[0].get("color"):
                    continue
                previous = english[0].getprevious()
                if previous is not None and previous.get("style") == "color:blue":
                    continue
                yield "朗文旧版", raw[1:].strip().rstrip(":：;；"), english[0].text_content(), False, None, 0
            return
    oxford = OXFORD(page) if "<chn" in lower else []
    if oxford:
        for node in oxford:
            if excluded(node):
                continue
            gloss = node.text_content().strip()
            if not gloss:
                continue
            part = node.xpath('string((ancestor::*[self::subentry-g or self::h-g][1]/top-g//pos)[1])')
            yield "牛津", gloss, node.getparent().text_content().partition(gloss)[0], part.strip()=="noun", None, 0
        return
    oxford10 = OALD10(page) if "<deft" in lower else []
    if oxford10:
        part = page.xpath('string((//*[contains(concat(" ",normalize-space(@class)," ")," webtop ")]/*[@class="pos"])[1])')
        for node in oxford10:
            if not excluded(node):
                definition = node.getparent().xpath('preceding-sibling::*[self::def or contains(concat(" ", normalize-space(@class), " "), " def ")][1]')
                english = definition[0].text_content() if definition else ""
                yield "牛津 OALD10", node.text_content().strip(), english, part.strip()=="noun", None, 0
        return
    yield from generic_rows(page)
