# /// script
# requires-python = ">=3.10"
# dependencies = ["mdict-utils==1.3.14", "lxml>=5,<7"]
# ///
"""uv run build_index.py [词库目录]。读取本地三本双解词库，一次生成所有中文入口。"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from html import escape
import json
from math import log
from pathlib import Path
import re
import sys
import unicodedata
from phrase_index import collocations
from sources import BOOKS, find_sources

from lxml import etree, html
from mdict_utils.base.readmdict import MDX
from mdict_utils.base.writemdict import MDictWriter

TITLE = "中文反查"
HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]{1,14}")
HEADWORD = re.compile(rb"[A-Za-z][A-Za-z '-]{0,79}")
NOTES = re.compile(r"\([^()]*\)|〔[^〔〕]*〕|【[^【】]*】|\[[^\[\]]*\]")
WORDS = re.compile(r"[a-z]+")
STOP = set("""a about also an and another any are around as at be been being by can do does especially etc for from had has have he her his how if in into is it its made make many may more most of often on one or other out over particularly people person place put similar some someone something such than that the their them then there these they thing things this those to two type usually very what when where which while who with you your yourself used use using kind""".split())
EXCLUDED_OXFORD = {"idm-g", "pv-g", "dr-g", "un-g", "cl-g"}
EXCLUDED_LONGMAN = {"at-link", "phrvbentry", "runon", "collocate", "exas", "lexunit"}


@dataclass(slots=True)
class Sense:
    word: str
    form: str
    book: int
    gloss: str
    terms: tuple[str, ...]
    tokens: frozenset[str]
    priority: int
    noun: bool


def chinese_terms(gloss):
    plain = unicodedata.normalize("NFKC", gloss)
    while True:
        stripped = NOTES.sub("", plain)
        if plain == stripped:
            break
        plain = stripped
    chunks = (x.strip() for x in re.split(r"[,;、。/]", plain))
    return tuple(dict.fromkeys(t for t in chunks if HAN.fullmatch(t)))


def tokens(text):
    words = set(WORDS.findall(text.lower())) - STOP
    result = set()
    for w in words:
        if w.endswith("ing") and len(w) > 5:
            w = w[:-3]
        elif w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        elif w.endswith("s") and not w.endswith(("ss", "us")) and len(w) > 3:
            w = w[:-1]
        if len(w) > 2:
            result.add(sys.intern(w))
    return frozenset(result)


def extract(root, sources=None, progress=print):
    for book, path in find_sources(root) if sources is None else sources:
        name, _, selector = book
        book_id = BOOKS.index(book)
        progress(f"正在读取{name} · {path.name}")
        select = etree.XPath(selector)
        count = 0
        for key, record in MDX(str(path)).items():
            if not HEADWORD.fullmatch(key) or record.lstrip().startswith(b"@@@LINK="):
                continue
            if b"<" not in record:
                continue
            word = sys.intern(key.decode().strip())
            try:
                page = html.fromstring(record.decode())
            except etree.ParserError:
                continue
            priority = 0
            if name == "朗文":
                marks = page.xpath('//span[contains(@class,"level tooltip")][1]/text()')
                priority = max((x.count("●") for x in marks), default=0)
            for node in select(page):
                gloss = node.text_content().strip()
                terms = chinese_terms(gloss)
                if not terms:
                    continue
                parent = node.getparent()
                form = word
                if name == "柯林斯":
                    part = node.getprevious().text_content()
                    if any(x in part for x in ("PHRASE", "PHRASAL VERB","习语","短语动词")):
                        continue
                    english = parent.text_content().partition(gloss)[2].split("【", 1)[0]
                    noun = "名词" in part and "代名词" not in part and "动名词" not in part
                    if "N-PLURAL" in part:
                        bold = node.xpath("following-sibling::b[1]")
                        if bold and bold[0].text_content().lower() in {word.lower()+"s", word.lower()+"es"}:
                            form = bold[0].text_content()
                elif name == "朗文":
                    if any(EXCLUDED_LONGMAN.intersection(a.get("class","").split()) for a in node.iterancestors()):
                        continue
                    sense = parent.getparent()
                    if sense.xpath('./span[@class="lexunit"]'):
                        continue
                    english = parent.text_content().partition(gloss)[0]
                    parts = node.xpath('ancestor::span[@class="entryhead"][1]/span[@class="pos"]/text()')
                    noun = any(p.strip() == "noun" for p in parts)
                else:
                    if any(a.tag in EXCLUDED_OXFORD for a in node.iterancestors()):
                        continue
                    english = parent.text_content().partition(gloss)[0]
                    part = node.xpath('string((ancestor::*[self::subentry-g or self::h-g][1]/top-g//pos)[1])')
                    noun = part.strip() == "noun"
                count += 1
                yield Sense(word, form, book_id, gloss, terms, tokens(english), priority, noun)
        if count == 0:
            raise ValueError(f"{path.name} 中没有识别到{name}双解释义，请检查词库版本。")
        progress(f"{name}：{count:,} 条可索引释义")


def make_index(senses):
    by_term = defaultdict(list)
    frequency = Counter()
    word_level = defaultdict(int)
    for i, s in enumerate(senses):
        frequency.update(s.tokens)
        word_level[s.word] = max(word_level[s.word], s.priority)
        for t in s.terms:
            by_term[t].append(i)
    rarity = {w: log((len(senses)+1) / (n+1)) for w, n in frequency.items()}

    # Reverse the final Chinese component. Only expand queries that also have
    # their own definition evidence. A shared character alone is insufficient.
    children = defaultdict(set)
    for longer in by_term:
        if longer.startswith(("一", "不", "非", "使", "让", "无", "没有")):
            continue
        base = longer.removesuffix("子") or longer
        for start in range(1, min(5, len(base))):
            tail = base[start:]
            aliases = [tail+"子"]
            if len(tail) >= 2:
                aliases.append(tail)
            for q in aliases:
                if q in by_term and q != longer:
                    children[q].add(longer)
    return by_term, children, rarity, word_level, frequency


def candidates(query, senses, index):
    by_term, children, rarity, level, frequency = index
    direct = defaultdict(list)
    contexts = defaultdict(set)
    for i in by_term[query]:
        s = senses[i]
        target = s.form.lower() if s.noun and s.form != s.word and s.form.lower() in level else s.word
        direct[target].append(s)
        if s.noun and s.tokens:
            contexts[s.word].add(s.tokens)
    expanded = defaultdict(list)
    scores = defaultdict(float)
    branches = children.get(query, ())
    # Very productive endings (e.g. 性) would mostly group unrelated concepts.
    if 0 < len(branches) <= 150 and 0 < len(contexts) <= 30:
        neighbors = {i for t in branches for i in by_term[t]}
        competitors = defaultdict(set)
        for i in neighbors:
            other = senses[i]
            if other.word in contexts and other.noun and query not in other.terms:
                competitors[other.word].add(other.tokens)
        for i in neighbors:
            s = senses[i]
            if s.word in direct or not s.noun or not s.tokens:
                continue
            best = 0
            for base_word, definitions in contexts.items():
                mentioned = base_word.lower() in s.tokens
                context = s.tokens - {s.word.lower(), base_word.lower()}
                best_for_word = 0
                for definition in definitions:
                    common = definition & context
                    if not common:
                        continue
                    weights = sorted((rarity[t] for t in common), reverse=True)
                    strong = len(weights) > 1 or (mentioned and weights[0] >= 4.0)
                    if strong:
                        best_for_word = max(best_for_word, sum(weights[:3]) + 2 * mentioned)
                if best_for_word < 8:
                    continue
                # A related item can belong to a different sense of the same
                # headword, such as a prize rather than a drinking vessel.
                rival = max((sum(sorted((rarity[t] for t in d & context),
                                        reverse=True)[:3]) for d in competitors[base_word]), default=0)
                if best_for_word + 3 >= rival:
                    best = max(best, best_for_word)
            if best >= 8:
                expanded[s.word].append(s)
                scores[s.word] = max(scores[s.word], best)

    def sorted_rows(group, related):
        def rank(item):
            word, matches = item
            book_count = len({s.book for s in matches})
            # Prefer familiar words backed by multiple dictionaries; use the
            # English definitions' own vocabulary as a local frequency signal.
            familiar = log(1 + frequency.get(word.lower(), 0))
            strength = 1.2*book_count + 1.2*level[word] + familiar
            if related:
                strength += min(scores[word], 22)*0.18
            else:
                # Count evidence for this meaning, not just the frequency
                # of a polysemous English headword such as "paper".
                first = {s.book for s in matches if s.terms[0] == query}
                strength += 1.7*len(first) - min(s.terms.index(query) for s in matches)
            return (-strength, len(word), word.casefold(), word)
        rows = []
        for word, matches in sorted(group.items(), key=rank):
            term_books = defaultdict(set)
            for s in matches:
                for term in s.terms:
                    term_books[term].add(s.book)
            best = max(matches, key=lambda s: (
                len(s.gloss) <= 80, max(len(term_books[t]) for t in s.terms), s.book == 1,
                len(s.gloss) > len(query), -len(s.gloss)))
            form = next((s.form.lower() for s in matches if s.form != s.word), word)
            rows.append((word, form, best.gloss))
        return rows
    return sorted_rows(direct, False), sorted_rows(expanded, True)


def row(item):
    word, form, gloss = item
    destination = ""
    if word.casefold() != form.casefold():
        destination = f' <small style="opacity:.65">（查 {escape(word)}）</small>'
    return (f'<div style="margin:.28em 0"><a href="entry://{escape(word, quote=True)}">'
            f'<b>{escape(form)}</b></a>　{escape(gloss)}{destination}</div>')


def render(groups):
    direct, related = groups
    if not related:
        return "".join(map(row, direct))
    core = "".join(map(row, direct[:4]))
    suggestions = "".join(map(row, related[:8]))
    rest = direct[4:] + related[8:]
    more = ("<details><summary>更多候选</summary>" + "".join(map(row, rest)) + "</details>") if rest else ""
    return core + '<div style="margin-top:.55em;color:#777;font-size:.82em">相关说法</div>' + suggestions + more


def chinese_aliases(term):
    # Compact forms of swimming equipment and places. Constraining the
    # suffix prevents 游泳的人 from becoming an artificial word.
    if re.fullmatch("游泳[池帽裤衣镜馆场]", term):
        yield term[1:]
    for long, short in (("自行车", "单车"), ("照相机", "相机"), ("移动电话", "手机")):
        if long in term and len(term) <= 8 and "的" not in term:
            yield term.replace(long, short)


def reviewed_rows(native):
    notes = json.loads(Path(__file__).with_name("用法补充.json").read_text(encoding="utf-8"))
    result = {}
    for names, items in notes.items():
        rows = []
        for form, fallback, gloss in items:
            target = native.get(form.casefold()) or native.get(fallback.casefold())
            if not target:
                continue  # Editions differ. Only offer links to installed headwords.
            rows.append((target, form, gloss))
        if not rows:
            continue
        for name in names.split("|"):
            if name in result:
                raise ValueError(f"重复的用法补充：{name}")
            result[name] = rows
    return result


def build(senses, output, native, phrases):
    index = make_index(senses)
    aliases = defaultdict(set)
    for term in set(index[0]) | phrases.keys():
        for alias in chinese_aliases(term):
            aliases[alias].add(term)
    notes = reviewed_rows(native)
    pages = {}
    for term in sorted(index[0].keys() | phrases.keys() | aliases.keys() | notes.keys()):
        direct, related = candidates(term, senses, index) if term in index[0] else ([], [])
        chosen = list(notes.get(term, []))
        # Context-specific expressions are more helpful here than broad words
        # whose primary senses are a cloth towel or handkerchief.
        seen = {"towel", "handkerchief"} if term == "纸巾" else set()
        seen.update(r[1].casefold() for r in chosen)
        def append_unique(dest, rows):
            for item in rows:
                label = item[1].casefold()
                if label not in seen:
                    dest.append(item)
                    seen.add(label)
        append_unique(chosen, direct)
        extra = []
        for source_term in [term, *sorted(aliases.get(term, ()))]:
            if source_term != term and source_term in index[0]:
                literal, _ = candidates(source_term, senses, index)
                append_unique(chosen, literal)
            phrase_rows = [(target, en, source_term) for en, target in sorted(phrases.get(source_term, {}).items())]
            append_unique(extra, phrase_rows)
        append_unique(extra, related)
        pages[term] = render((chosen, extra))
    description = "本地双解词库的释义与搭配，另附日常用品选词提示。完整搭配没有独立词条时，会标出点击后打开的英文词。"
    writer = MDictWriter(pages, TITLE, description)
    import tempfile
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open("wb") as f:
            writer.write(f)
        tmp.replace(output)
    finally:
        tmp.unlink(missing_ok=True)
    return len(pages)


def generate(root, output, progress=print):
    progress("正在识别词库…")
    sources = find_sources(root)
    if any(output.resolve() == path.resolve() for _, path in sources):
        raise ValueError("请为生成的文件选择其他名称，以保留源词库。")
    senses = list(extract(root, sources, progress))
    progress("正在提取词条和搭配…")
    native, phrases = collocations(root, BOOKS, senses, sources=sources)
    progress("正在生成中文索引并写入 MDX…")
    return build(senses, output, native, phrases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=Path.home()/"词典")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().with_name(TITLE + ".mdx"))
    args = parser.parse_args()
    try:
        count = generate(args.source, args.output)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"{count:,} 个中文入口，文件 {args.output}")
