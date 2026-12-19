"""Keep the reference benchmark consistent and runnable with tiny MDX fixtures."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import test_index
from test_formats import write_book


class BenchmarkTests(unittest.TestCase):
    def test_queries_cover_usage_groups_and_extra_checks_are_active(self):
        required = test_index.CASES
        alternatives = test_index.ALTERNATIVES
        self.assertFalse(required.keys() & alternatives.keys())
        queries = required.keys() | alternatives.keys()
        path = Path(__file__).resolve().parents[1] / "用法补充.json"
        for names in json.loads(path.read_text(encoding="utf-8")):
            self.assertTrue(queries.intersection(names.split("|")), names)
        for term in test_index.ABSENT.keys() | test_index.HINTS.keys():
            self.assertIn(term, required)
        for term, label in test_index.FIRST.items():
            self.assertIn(label, required[term].split("|"))
        for term, label in test_index.TARGETS:
            self.assertIn(label, required[term].split("|"))

    def test_empty_record_or_hidden_hint_cannot_pass(self):
        visible = '<a href="entry://pen">pen</a>'
        with TemporaryDirectory() as name, patch.multiple(
            test_index, CASES={"笔": "pen"}, ALTERNATIVES={}, HINTS={"笔": ["写字"]},
            TARGETS={("笔", "pen"): "pen"}, FIRST={}, ABSENT={}
        ):
            for markup, expected in [
                ("", False),
                (visible + "<details>写字</details>", False),
                ('<a href="entry://pencil">pen</a>写字', False),
                (visible + "写字", True),
            ]:
                with self.subTest(markup=markup), redirect_stdout(StringIO()):
                    path = Path(name) / "index.mdx"
                    write_book(path, {"笔": markup})
                    self.assertEqual(test_index.evaluate(path), expected)

    def test_audit_distinguishes_duplicate_labels_from_shared_targets(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            source = root / "input"
            source.mkdir()
            write_book(source / "source.mdx", {"cable": "n. 电缆"})
            out = root / "output.mdx"
            one = '<a href="entry://cable">network cable</a>'
            for second, expected in [("Network cable", False), ("Ethernet cable", True)]:
                with self.subTest(label=second), redirect_stdout(StringIO()):
                    write_book(out, {"网线": one + f'<a href="entry://cable">{second}</a>'})
                    self.assertEqual(test_index.audit(out, source), expected)
