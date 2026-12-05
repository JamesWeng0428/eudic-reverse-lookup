import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from lxml import html
from mdict_utils.base.writemdict import MDictWriter

from build_index import generate
from sources import MDX
from test_desktop import CUP


def write_book(path, entries):
    with path.open("wb") as stream:
        MDictWriter(entries, "Original test records", "").write(stream)


def mixed_folder(root):
    # Original wording in the OALD10/OALDPE structure, including an example and a label.
    entry = ('<div class="entry"><div class="webtop"><span class="pos">noun</span></div>'
             '<li class="sense"><span class="sensetop"><span class="labels">formal<labelx>'
             '<chn>正式用语</chn></labelx></span><span class="def">a small fabric bag</span>'
             '<deft><chn>布袋</chn></deft><span class="x">The bag is wet.<xt>'
             '<chn>湿漉漉</chn></xt></span></span></li></div>')
    write_book(root / "renamed.MDX", {"pouch": entry})
    write_book(root / "柯林斯双解.mdx", {"ladle": '<div class="def-block"><div class="def">a deep spoon</div><span class="trans dtrans">汤勺</span><div class="examp"><span class="trans dtrans">杂物</span></div></div>'})
    write_book(root / "english.mdx", {"cat": "<div>an animal</div>"})
    (root / "broken.mdx").write_bytes(b"invalid mdx")
    shutil.copyfile(root / "renamed.MDX", root / "second copy.mdx")


def links(output):
    return {k.decode(): html.fromstring(v.decode()).xpath("//a/@href") for k, v in MDX(str(output)).items()}


class FormatTests(unittest.TestCase):
    def test_mixed_editions_and_false_positives(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            mixed_folder(root)
            write_book(root / "another.mdx", {"fork": "n. 叉子", "bag": '<div class="sense"><span lang="zh">袋子</span></div>',
                "cove": '<div><b>n.</b> 海湾</div>', "cup": CUP})
            write_book(root / "examples.mdx", {"x": '<div class="examples"><span class="translation">随便</span></div>'})
            write_book(root / "revised.mdx", {"teacup": CUP})
            report = []
            output = root / "out.mdx"
            generate(root, output, lambda _: None, report.append)
            result = links(output)
            for query, word in [("布袋", "pouch"), ("汤勺", "ladle"), ("叉子", "fork"), ("海湾", "cove"), ("袋子", "bag")]:
                self.assertIn("entry://"+word, result[query])
            self.assertIn("entry://teacup", result["杯子"])
            self.assertIn("entry://cup", result["杯子"])
            for term in ("正式用语", "湿漉漉", "杂物", "随便"):
                self.assertNotIn(term, result)
            self.assertEqual(len(report), 8)
            self.assertEqual(sum("已采用" in line for line in report), 4)
            self.assertTrue(any("文件内容相同" in s for s in report))
            self.assertTrue(any("无法完整读取" in s for s in report))
            # A renamed previous export in the same directory is identified by its header.
            report.clear()
            generate(root, output, lambda _: None, report.append)
            self.assertTrue(any("已生成的中文反查" in line for line in report))

    def test_collocation_can_use_noun_evidence_from_another_edition(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            write_book(root / "edition1.mdx", {"shed": '<span class="entryhead"><span class="pos">verb</span><span class="def">lose<tran>脱落</tran></span><exaen>garden shed</exaen><example>园艺棚</example></span>'})
            write_book(root / "edition2.mdx", {"shed": "n. 棚子", "garden shed": "n. 工具棚"})
            out = root / "out.mdx"
            generate(root, out, lambda _: None)
            self.assertEqual(links(out)["园艺棚"], ["entry://garden shed"])

    def test_cobuild_plural_form(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            write_book(root / "glasses.mdx", {
                "goggle": '<div class="C1_explanation_box"><span class="C1_explanation_label">N-PLURAL 复数名词</span><span class="C1_text_blue">泳镜</span>Goggles protect the eyes.</div>',
                "goggles": "n. 护目镜",
            })
            out = root / "out.mdx"
            generate(root, out, lambda _: None)
            self.assertNotIn("entry://goggle", links(out)["泳镜"])

    def test_empty_gloss_uppercase_tags_and_aligned_text(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            write_book(root / "vocabulary.mdx", {
                "jug": '<span class="def">a container<TRAN>水壶</TRAN></span>',
                "wok": '<div class="sense"><b class="definition">a cooking pan</b><span>炒锅</span></div>',
                "paddle": '<div class="sense"><span class="a1">a short oar</span><span class="b2">船桨</span></div>',
                "skip": '<def><chn></chn></def>',
                "lid": '<div class="example-box"><span class="translation">标签</span></div>',
            })
            out = root / "out.mdx"
            generate(root, out, lambda _: None)
            result = links(out)
            self.assertIn("entry://jug", result["水壶"])
            self.assertIn("entry://wok", result["炒锅"])
            self.assertIn("entry://paddle", result["船桨"])
            self.assertNotIn("标签", result)

    def test_late_definition_and_transactional_skip(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            entries = {f"a{i:04}": "@@@LINK=utensil" for i in range(650)}
            entries["utensil"] = "n. 器具"
            write_book(root / "late.mdx", entries)
            write_book(root / "bad.mdx", {"mug": CUP})
            # A later read failure must discard the entire file, including its headwords.
            from build_index import collocations
            def fail_on_bad(reader, layouts):
                if Path(reader._fname).name == "bad.mdx":
                    raise OSError("damaged block")
                yield from collocations(reader, layouts)
            report = []
            output = root / "output.mdx"
            with patch("build_index.collocations", fail_on_bad):
                generate(root, output, lambda _: None, report.append)
            self.assertEqual(links(output), {"器具": ["entry://utensil"]})
            self.assertTrue(any("damaged block" in line for line in report))

    def test_preserve_unreadable_input(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            mixed_folder(root)
            bad = root / "broken.mdx"
            with self.assertRaisesRegex(ValueError, "输出文件"):
                generate(root, bad, lambda _: None)
            self.assertEqual(bad.read_bytes(), b"invalid mdx")
