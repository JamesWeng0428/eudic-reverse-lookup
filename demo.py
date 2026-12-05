# /// script
# requires-python = ">=3.10"
# dependencies = ["mdict-utils==1.3.14", "lxml>=5,<7"]
# ///
"""Build and verify a tiny reverse index from three original example entries."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from lxml import html
from mdict_utils.base.readmdict import MDX
from mdict_utils.base.writemdict import MDictWriter

from build_index import BOOKS, build, extract
from phrase_index import collocations


def demo(output):
    # Each record exercises a different bilingual entry layout.
    examples = [
        ("柯林斯双解.mdx", "cup",
         '<div class="collins_en_cn"><div><span tid="1">可数名词</span>'
         '<span>杯子</span> A small drinking vessel with a handle.</div></div>'),
        ("LDOCE6-demo.mdx", "glass",
         '<span class="entryhead"><span class="pos">noun</span><span><span class="def">'
         'A drinking vessel made of glass.<tran>杯子</tran></span></span></span>'),
        ("demo第9版.mdx", "mug",
         '<h-g><top-g><pos>noun</pos></top-g><def>A deep cup with a handle.'
         '<chn>杯子</chn></def></h-g>'),
    ]
    with TemporaryDirectory() as directory:
        root = Path(directory)
        for name, headword, markup in examples:
            with (root / name).open("wb") as stream:
                MDictWriter({headword: markup}, "Original demo", "").write(stream)
        senses = list(extract(root))
        assert {s.word for s in senses} == {"cup", "glass", "mug"}
        native, phrases = collocations(root, BOOKS, senses)
        build(senses, output, native, phrases)
    pages = dict(MDX(str(output)).items())
    links = html.fromstring(pages["杯子".encode()].decode()).xpath("//a/@href")
    assert set(links) == {"entry://cup", "entry://glass", "entry://mug"}, links
    print("杯子 → " + ", ".join(links))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("demo.mdx"))
    args = parser.parse_args()
    demo(args.output)
