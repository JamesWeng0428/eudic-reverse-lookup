"""Check reviewed usage notes without requiring any publisher dictionaries."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from lxml import html

from build_index import Sense, build, candidates, generate, make_index, reviewed_rows
from sources import MDX
from test_formats import write_book


def lookup(entries):
    with TemporaryDirectory() as name:
        root = Path(name)
        write_book(root / "source.mdx", entries)
        out = root / "index.mdx"
        generate(root, out, lambda _: None)
        return {k.decode(): html.fromstring(v.decode()) for k, v in MDX(str(out)).items()}


class UsageTests(unittest.TestCase):
    def test_all_aliases_and_labels_with_full_headwords(self):
        path = Path(__file__).resolve().parents[1] / "用法补充.json"
        notes = json.loads(path.read_text(encoding="utf-8"))
        native = {form.casefold(): form for items in notes.values() for form, _, _ in items}
        resolved = reviewed_rows(native)
        self.assertEqual(len(resolved), sum(len(keys.split("|")) for keys in notes))
        for keys, items in notes.items():
            expected = [(form, form, gloss) for form, _, gloss in items]
            for name in keys.split("|"):
                with self.subTest(query=name):
                    self.assertEqual(resolved[name], expected)
        self.assertEqual(reviewed_rows({}), {})

    def test_duplicate_keys_aliases_and_labels_rejected_even_without_targets(self):
        row = '[["lamp", "", "灯具"]]'
        bad = [
            '{"灯": ' + row + ', "灯": ' + row + '}',
            '{"灯|台灯": ' + row + ', "台灯": ' + row + '}',
            '{"灯": [["lamp", "", "灯具"], ["Lamp", "", "灯"]]}',
            '{"灯|": ' + row + '}',
            '{"灯": [["lamp", "", ""]]}',
        ]
        for source in bad:
            with self.subTest(source=source), patch.object(Path, "read_text", return_value=source):
                with self.assertRaises(ValueError):
                    reviewed_rows({})

    def test_fallback_and_exact_phrase_across_aliases(self):
        entries = {"cooker": "n. 炊具"}
        for exact in (False, True):
            if exact:
                entries["rice cooker"] = "n. 电饭锅"
            pages = lookup(entries)
            for query in ("电饭锅", "电饭煲"):
                with self.subTest(query=query, exact=exact):
                    page = pages[query]
                    target = "rice cooker" if exact else "cooker"
                    self.assertEqual(page.xpath("//a/@href"), ["entry://" + target])
                    self.assertEqual(page.xpath("//a/b/text()"), ["rice cooker"])
                    self.assertEqual("（查 cooker）" in page.text_content(), not exact)
            self.assertNotIn("网线", pages)

    def test_multiple_labels_for_one_headword_and_mixed_script_keys(self):
        pages = lookup({"cable": "n. 电缆", "flash drive": "n. 闪存盘", "T-shirt": "n. 汗衫"})
        self.assertEqual(pages["网线"].xpath("//a/b/text()"), ["Ethernet cable", "network cable"])
        self.assertEqual(pages["网线"].xpath("//a/@href"), ["entry://cable"] * 2)
        self.assertEqual(pages["USB线"].xpath("//a/@href"), ["entry://cable"])
        self.assertEqual(pages["U盘"].xpath("//a/@href"), ["entry://flash drive"])
        self.assertEqual(pages["T恤"].xpath("//a/@href"), ["entry://T-shirt"])

    def test_reviewed_choices_precede_native_without_losing_unlisted_senses(self):
        pages = lookup({"mesh": "n. 网线", "cable": "n. 电缆", "Ethernet cable": "n. 网线"})
        page = pages["网线"]
        self.assertEqual(page.xpath("//a/@href"), ["entry://Ethernet cable", "entry://cable", "entry://mesh"])
        self.assertIn("路由器", page.text_content())

    def test_related_phrases_do_not_hide_reviewed_choices(self):
        native = {w.casefold(): w for w in ("tissue", "napkin", "paper towel", "wipe", "Kleenex")}
        with TemporaryDirectory() as name:
            path = Path(name) / "test.mdx"
            build([], path, native, {"纸巾": {"soft tissue": "tissue"}})
            page = html.fromstring(dict(MDX(str(path)).items())["纸巾".encode()].decode())
            self.assertEqual(page.xpath("//a[not(ancestor::details)]/b/text()"),
                             ["tissue", "napkin", "paper towel", "wet wipe", "Kleenex", "soft tissue"])

    def test_tied_related_glosses_follow_source_order(self):
        def sense(word, book, term):
            return Sense(word, word, book, term, (term,), frozenset({"weight", "pressure"}),
                         0, True, False)

        senses = [sense("burden", 0, "负担"), sense("stress", 0, "心理负担")]
        senses.extend(sense("other", 0, "其他") for _ in range(6))
        senses.append(sense("stress", 1, "精神负担"))
        index = make_index(senses)
        # Model two distinctive words shared by the definitions in a large dictionary.
        index[2].update(weight=5, pressure=5)
        _, related = candidates("负担", senses, index)
        self.assertEqual(related, [("stress", "stress", "心理负担")])

    def test_filter_keeps_direct_evidence_when_no_reviewed_choice_exists(self):
        entries = {"towel": "n. 纸巾"}
        self.assertEqual(lookup(entries)["纸巾"].xpath("//a/@href"), ["entry://towel"])
        entries["tissue"] = "n. 纸巾"
        self.assertEqual(lookup(entries)["纸巾"].xpath("//a/@href"), ["entry://tissue"])
