# -*- coding: utf-8 -*-
"""减责举证参考实现 v0.1 自测：追加、导出、第三方核验、篡改检测。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evidence_log import EvidenceLog, GENESIS_HASH  # noqa: E402


class EvidenceLogTest(unittest.TestCase):
    def _build(self):
        log = EvidenceLog()
        log.append({"action": "数据接入", "source": "客户A授权文件#001", "operator": "系统X"})
        log.append({"action": "授权校验", "result": "通过", "basis": "授权文件#001"})
        log.append({"action": "处理执行", "scope": "仅限授权范围", "tool": "分析任务#7"})
        return log

    def test_append_only_chain(self):
        log = self._build()
        self.assertEqual(len(log), 3)
        first = log.export(os.devnull)  # 导出计数
        self.assertEqual(first, 3)
        head = log.head()
        self.assertEqual(head["seq"], 3)
        self.assertNotEqual(head["hash"], GENESIS_HASH)

    def test_verify_pass(self):
        log = self._build()
        report = log.verify()
        self.assertTrue(report["pass"], report)
        self.assertEqual(report["checked"], 3)
        self.assertEqual(report["breaks"], [])

    def test_export_load_verify_roundtrip(self):
        log = self._build()
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            path = f.name
        try:
            log.export(path)
            reloaded = EvidenceLog.load(path)
            report = reloaded.verify()
            self.assertTrue(report["pass"], report)
            self.assertEqual(reloaded.head()["hash"], log.head()["hash"])
        finally:
            os.unlink(path)

    def test_tamper_detection(self):
        log = self._build()
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            path = f.name
        try:
            log.export(path)
            with open(path, "r", encoding="utf-8") as f:
                lines = [json.loads(l) for l in f if l.strip()]
            lines[1]["event"]["result"] = "拒绝"  # 篡改第二条记录
            with open(path, "w", encoding="utf-8") as f:
                for entry in lines:
                    f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
            reloaded = EvidenceLog.load(path)
            report = reloaded.verify()
            self.assertFalse(report["pass"])
            self.assertTrue(any(b["seq"] == 2 for b in report["breaks"]), report)
        finally:
            os.unlink(path)

    def test_chain_linkage_break(self):
        log = self._build()
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            path = f.name
        try:
            log.export(path)
            with open(path, "r", encoding="utf-8") as f:
                lines = [json.loads(l) for l in f if l.strip()]
            del lines[1]  # 抽掉中间一条，链应断
            with open(path, "w", encoding="utf-8") as f:
                for entry in lines:
                    f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
            reloaded = EvidenceLog.load(path)
            report = reloaded.verify()
            self.assertFalse(report["pass"])
        finally:
            os.unlink(path)

    def test_cli_verify(self):
        log = self._build()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "evidence.jsonl")
            log.export(path)
            r = subprocess.run(
                [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_evidence.py"), path],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("PASS", r.stdout)
            # 篡改后 CLI 应报 FAIL
            with open(path, "r", encoding="utf-8") as f:
                lines = [json.loads(l) for l in f if l.strip()]
            lines[0]["event"]["source"] = "被替换的来源"
            with open(path, "w", encoding="utf-8") as f:
                for entry in lines:
                    f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
            r2 = subprocess.run(
                [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_evidence.py"), path],
                capture_output=True, text=True,
            )
            self.assertEqual(r2.returncode, 1)
            self.assertIn("FAIL", r2.stdout)


    def test_anchor_receipt_in_chain(self):
        from anchor_adapters import LocalAnchorFile

        log = self._build()
        with tempfile.TemporaryDirectory() as d:
            anchor_path = os.path.join(d, "anchor_ledger.jsonl")
            receipt = LocalAnchorFile(anchor_path).anchor(log.head()["hash"])
            entry = log.anchor(receipt)
            self.assertEqual(entry["event"]["type"], "anchor")
            # 锚定记录入链后整体仍须通过核验
            report = log.verify()
            self.assertTrue(report["pass"], report)
            self.assertEqual(len(log.anchors()), 1)
            # 锚定账本里能查到被锚定的链头哈希（锚定时刻的链头）
            self.assertTrue(LocalAnchorFile(anchor_path).verify_anchor(receipt["anchored_hash"]))

    def test_anchor_receipt_tamper_detected(self):
        from anchor_adapters import LocalAnchorFile

        log = self._build()
        with tempfile.TemporaryDirectory() as d:
            anchor_path = os.path.join(d, "anchor_ledger.jsonl")
            receipt = LocalAnchorFile(anchor_path).anchor(log.head()["hash"])
            log.anchor(receipt)
            with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
                path = f.name
            try:
                log.export(path)
                with open(path, "r", encoding="utf-8") as f:
                    lines = [json.loads(l) for l in f if l.strip()]
                lines[-1]["event"]["receipt"]["anchored_hash"] = "被替换的哈希"
                with open(path, "w", encoding="utf-8") as f:
                    for entry in lines:
                        f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
                reloaded = EvidenceLog.load(path)
                self.assertFalse(reloaded.verify()["pass"])
            finally:
                os.unlink(path)

    def test_anchor_rejected_on_broken_chain(self):
        from anchor_adapters import LocalAnchorFile

        log = self._build()
        log.append({"action": "越权操作", "result": "拦截"})  # 正常追加
        # 人为破坏内存链：伪造一条不接链的记录
        broken = EvidenceLog()
        broken._records = log._records[:-1]
        broken._prev = "f" * 64
        with tempfile.TemporaryDirectory() as d:
            anchor_path = os.path.join(d, "anchor_ledger.jsonl")
            receipt = LocalAnchorFile(anchor_path).anchor(broken.head()["hash"])
            # 库层 anchor 只校验回执形态，不前置检查链完整性（由 CLI 层把关）；
            # 断链后核验必须暴露问题
            broken.anchor(receipt)
            self.assertFalse(broken.verify()["pass"])

    def test_cli_anchor_and_verify(self):
        log = self._build()
        with tempfile.TemporaryDirectory() as d:
            log_path = os.path.join(d, "evidence.jsonl")
            anchor_path = os.path.join(d, "anchor_ledger.jsonl")
            log.export(log_path)
            cli = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidence_cli.py")
            r = subprocess.run(
                [sys.executable, cli, "anchor", log_path, "--local", anchor_path],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("锚定回执已入链", r.stdout)
            r2 = subprocess.run(
                [sys.executable, cli, "verify", log_path],
                capture_output=True, text=True,
            )
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            self.assertIn("PASS", r2.stdout)
            r3 = subprocess.run(
                [sys.executable, cli, "anchors", log_path],
                capture_output=True, text=True,
            )
            self.assertEqual(r3.returncode, 0, r3.stdout + r3.stderr)
            self.assertIn("锚定记录数: 1", r3.stdout)

    def test_cli_anchor_refuses_broken_chain(self):
        log = self._build()
        with tempfile.TemporaryDirectory() as d:
            log_path = os.path.join(d, "evidence.jsonl")
            anchor_path = os.path.join(d, "anchor_ledger.jsonl")
            log.export(log_path)
            with open(log_path, "r", encoding="utf-8") as f:
                lines = [json.loads(l) for l in f if l.strip()]
            lines[0]["event"]["source"] = "被替换"
            with open(log_path, "w", encoding="utf-8") as f:
                for entry in lines:
                    f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
            cli = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evidence_cli.py")
            r = subprocess.run(
                [sys.executable, cli, "anchor", log_path, "--local", anchor_path],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 1)
            self.assertIn("拒绝锚定", r.stdout)


if __name__ == "__main__":
    unittest.main()
