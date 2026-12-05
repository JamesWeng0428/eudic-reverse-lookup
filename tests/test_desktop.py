from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lxml import html
from mdict_utils.base.readmdict import MDX
from mdict_utils.base.writemdict import MDictWriter

from desktop import export_index

CUP = '<div class="collins_en_cn"><div><span tid="1">可数名词</span><span>杯子</span> A cup.</div></div>'


def fixture(path):
    with path.open("wb") as stream:
        MDictWriter({"cup": CUP}, "Fixture", "").write(stream)


def check_cup(path):
    pages = dict(MDX(str(path)).items())
    page = html.fromstring(pages["杯子".encode()].decode())
    assert page.xpath('//a[@href="entry://cup"]')


class ExportTests(unittest.TestCase):
    def test_renamed_single_dictionary_and_repeat(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            nested = root / "我的词库"
            nested.mkdir()
            fixture(nested / "my dictionary.MDX")
            (root / "中文反查.mdx").write_bytes(b"existing")
            for n in (2, 3):
                output, count = export_index(root, root, lambda _: None)
                self.assertGreater(count, 0)
                self.assertEqual(output.name, f"中文反查 ({n}).mdx")
                check_cup(output)
            self.assertEqual((root / "中文反查.mdx").read_bytes(), b"existing")

    def test_empty_unsupported_and_duplicate(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for phrase in ("没有 MDX", "没有识别出", "多份柯林斯"):
                if phrase == "没有识别出":
                    (root / "other.mdx").write_bytes(b"broken")
                if phrase == "多份柯林斯":
                    fixture(root / "one.mdx")
                    fixture(root / "two.mdx")
                with self.assertRaisesRegex(ValueError, phrase):
                    export_index(root, root, lambda _: None)
                self.assertFalse((root / "中文反查.mdx").exists())
