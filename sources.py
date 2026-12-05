"""Find supported bilingual MDX layouts, including renamed dictionaries."""
from fnmatch import fnmatchcase
from itertools import islice

from lxml import etree, html
from mdict_utils.base.readmdict import MDX


BOOKS = (
    ("柯林斯", "柯林斯双解.mdx", '//div[@class="collins_en_cn"]/div/span[@tid]/following-sibling::span[1]'),
    ("朗文", "LDOCE6*.mdx", '//span[@class="def"]/tran'),
    ("牛津", "*第9版*.mdx", '//def/chn'),
)


def detect(path, layouts):
    """Require an actual bilingual definition before accepting a renamed file."""
    selectors = [(book, etree.XPath(book[2])) for book in layouts]
    try:
        for _, record in islice(MDX(str(path)).items(), 512):
            if b"<" not in record or record.lstrip().startswith(b"@@@LINK="):
                continue
            try:
                page = html.fromstring(record.decode("utf-8"))
            except (ValueError, etree.ParserError):
                continue
            for book, select in selectors:
                if any(node.text_content().strip() for node in select(page)):
                    return book
    except Exception:
        # Other MDX files in the same folder may be encrypted or unrelated.
        return None
    return None


def find_sources(root, books=BOOKS):
    if not root.is_dir():
        raise ValueError("请选择一个可以读取的词库文件夹。")
    files = sorted(f for f in root.rglob("*") if f.suffix.casefold() == ".mdx" and f.is_file())
    if not files:
        raise ValueError("文件夹里没有 MDX 词库。可以选择包含词库子文件夹的上级目录。")
    matches = {book: [] for book in books}
    other = []
    for path in files:
        book = next((b for b in books if fnmatchcase(path.name.casefold(), b[1].casefold())), None)
        if book:
            matches[book].append(path)
        else:
            other.append(path)
    missing = [book for book in books if not matches[book]]
    if missing:
        for path in other:
            if path.name.startswith("中文反查"):
                continue
            book = detect(path, missing)
            if book:
                matches[book].append(path)
    result = []
    for book, paths in matches.items():
        if len(paths) > 1:
            locations = "\n".join(str(p.relative_to(root)) for p in paths)
            raise ValueError(f"找到多份{book[0]}词库。请选择只包含其中一份的文件夹。\n{locations}")
        if paths:
            result.append((book, paths[0]))
    if not result:
        raise ValueError("没有识别出支持的双解词库。请选择含柯林斯双解、朗文第六版英汉或牛津高阶第九版英汉 MDX 的文件夹。")
    return result
