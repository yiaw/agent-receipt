"""Tests for examples/anchor_head.py.

The example is standalone on purpose, so these tests load it by path
and never import agent_receipt. They run against the real example
chains shipped in examples/ as data.
"""
import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "anchor_head", ROOT / "examples" / "anchor_head.py")
anchor_head = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(anchor_head)

REAL_CHAIN = ROOT / "examples" / "rantai-nyata-2026-12-12.json"
EXAMPLE_CHAIN = ROOT / "examples" / "chain-contoh.json"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class TestAnchorRealChains(unittest.TestCase):
    def test_real_chain_anchors_to_its_head(self):
        receipts = load(REAL_CHAIN)
        self.assertEqual(anchor_head.validate_chain(receipts), [])
        anchor = anchor_head.build_anchor(receipts, label="test")
        self.assertEqual(anchor["head_hash"], receipts[-1]["receipt_hash"])
        self.assertEqual(anchor["receipt_count"], 2)
        self.assertEqual(anchor["last_sequence"], 2)
        self.assertEqual(anchor["label"], "test")
        self.assertEqual(len(anchor["chain_sha256"]), 64)

    def test_example_chain_anchors(self):
        receipts = load(EXAMPLE_CHAIN)
        self.assertEqual(anchor_head.validate_chain(receipts), [])
        anchor = anchor_head.build_anchor(receipts)
        self.assertEqual(anchor["head_hash"],
                         "249cc1d469c712b908406328603c34e7454ea17ac23a91b7b1f6812e406bb980")
        self.assertNotIn("label", anchor)

    def test_markdown_mentions_head_and_limit(self):
        anchor = anchor_head.build_anchor(load(REAL_CHAIN))
        md = anchor_head.render_markdown(anchor)
        self.assertIn(anchor["head_hash"], md)
        self.assertIn("does not by itself prove the HMAC", md)


class TestAnchorRefusesBadChains(unittest.TestCase):
    def test_tampered_content_refused(self):
        receipts = load(REAL_CHAIN)
        receipts[0]["result_hash"] = "f" * 64
        problems = anchor_head.validate_chain(receipts)
        self.assertTrue(any("does not recompute" in p for p in problems))

    def test_broken_link_refused(self):
        receipts = load(EXAMPLE_CHAIN)
        receipts[1]["previous_hash"] = "0" * 64
        problems = anchor_head.validate_chain(receipts)
        self.assertTrue(any("previous_hash does not point" in p
                            for p in problems))

    def test_duplicate_marker_refused(self):
        receipts = load(EXAMPLE_CHAIN)
        receipts[1]["marker"] = receipts[0]["marker"]
        problems = anchor_head.validate_chain(receipts)
        self.assertTrue(any("duplicate marker" in p for p in problems))

    def test_empty_and_malformed_chains_refused(self):
        self.assertTrue(anchor_head.validate_chain([]))
        self.assertTrue(anchor_head.validate_chain({"not": "a list"}))
        self.assertTrue(anchor_head.validate_chain(["not an object"]))
        self.assertTrue(anchor_head.validate_chain([{"sequence": 1}]))


class TestAnchorCli(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = anchor_head.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_json_on_real_chain(self):
        code, out, _ = self.run_cli([str(REAL_CHAIN)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["receipt_count"], 2)

    def test_cli_accepts_store_directory(self):
        with tempfile.TemporaryDirectory() as store:
            Path(store, "chain.json").write_text(
                REAL_CHAIN.read_text(encoding="utf-8"), encoding="utf-8")
            code, out, _ = self.run_cli([store, "--format", "markdown"])
            self.assertEqual(code, 0)
            self.assertIn("Head hash", out)

    def test_cli_invalid_chain_exits_1(self):
        receipts = load(EXAMPLE_CHAIN)
        receipts[1]["marker"] = receipts[0]["marker"]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "chain.json")
            path.write_text(json.dumps(receipts), encoding="utf-8")
            code, _, err = self.run_cli([str(path)])
            self.assertEqual(code, 1)
            self.assertIn("refusing to anchor", err)

    def test_cli_unreadable_input_exits_2_without_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "chain.json")
            path.write_text("{not json", encoding="utf-8")
            code, _, err = self.run_cli([str(path)])
            self.assertEqual(code, 2)
            self.assertIn("cannot read chain", err)
        code, _, _ = self.run_cli(["/nonexistent/chain.json"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
