"""Index short, aligned Oxford collocations and Longman noun phrases."""
from collections import defaultdict
import re
import unicodedata

from sources import find_sources

from lxml import etree, html
from mdict_utils.base.readmdict import MDX

PHRASE = re.compile(r"[a-z]+(?:[- ][a-z]+){1,3}")
CHINESE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]{2,12}")
COUNT = re.compile(r"^(?:一副|一件|一顶|一条|一把|一张|一只|一双|一个|一床)")
HEAD = re.compile(r"^(?:a pair of |a |an |the )", re.I)
STRUCTURAL = set("i we you he she it they my his her our its to is are be has was were your their some very how and or etc".split())


def english_text(node):
    # Ignore translations and explanatory parentheses interleaved with an example.
    return " ".join("".join(node.xpath('.//text()[not(ancestor::chn or ancestor::gl-blk)]')).split())


def parallel_pairs(english, chinese, heads):
    en = HEAD.sub("", english.strip().lower())
    zh = COUNT.sub("", unicodedata.normalize("NFKC", chinese).strip())
    if "/" not in en and "/" not in zh:
        yield en, zh
        return
    # For example, "swimming/ski/safety goggles" and "游泳／滑雪／安全护目镜".
    if not re.fullmatch(r"[a-z]+(?:/[a-z]+){1,4} [a-z]+", en):
        return
    modifiers, noun = en.split()
    en_parts, zh_parts = modifiers.split("/"), zh.split("/")
    if len(en_parts) != len(zh_parts) or not all(zh_parts):
        return
    ends = [h for h in heads if len(h) >= 2 and zh_parts[-1].endswith(h) and h != zh_parts[-1]
            and not any(h.startswith(mod) for mod in zh_parts[:-1])]
    if not ends:
        return
    shared = max(ends, key=len)
    for i, modifier in enumerate(en_parts):
        chinese_part = zh_parts[i] if i == len(zh_parts)-1 else zh_parts[i]+shared
        yield modifier+" "+noun, chinese_part


def collocations(root, books, senses, sources=None):
    sources = find_sources(root, books) if sources is None else sources
    native = {}
    for _, path in sources:
        for k in MDX(str(path)).keys():
            word = k.decode().strip()
            native.setdefault(word.casefold(), word)
            if word == word.lower():
                native[word] = word
    noun_terms = defaultdict(set)
    for s in senses:
        if s.noun:
            noun_terms[s.word].update(s.terms)

    lookup = defaultdict(dict)
    for (name, _, _), path in sources:
        if name not in ("朗文", "牛津"):
            continue
        oxford = name == "牛津"
        select = etree.XPath('//x[chn and cl-blk/cl]' if oxford else '//exaen[following-sibling::example]')
        for key, record in MDX(str(path)).items():
            word = key.decode()
            if word not in noun_terms or (b"<cl-blk>" if oxford else b"<exaen>") not in record:
                continue
            for node in select(html.fromstring(record.decode())):
                if oxford:
                    pos = node.xpath('string((ancestor::*[self::subentry-g or self::h-g][1]/top-g//pos)[1])')
                    if pos.strip() != 'noun':
                        continue
                    marked = node.find('cl-blk/cl')
                    if HEAD.sub("", english_text(node).lower()) != english_text(marked).lower():
                        continue
                    english, chinese = english_text(marked), node.find('chn').text_content()
                else:
                    english, chinese = node.text_content(), node.getnext().text_content()
                for en, zh in parallel_pairs(english, chinese, noun_terms[word]):
                    if not PHRASE.fullmatch(en) or not CHINESE.fullmatch(zh):
                        continue
                    if set(en.split()) & STRUCTURAL:
                        continue
                    target = native.get(en)
                    if not target:
                        # Only a marked Oxford noun collocation may link to its
                        # containing headword. Never turn a sentence match into a link.
                        if not oxford or en.split()[-1] not in (word.lower(), word.lower()+"s") and not en.startswith(word.lower()+" "):
                            continue
                        target = word
                    lookup[zh][en] = target
    return native, lookup
