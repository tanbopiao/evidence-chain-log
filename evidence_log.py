# -*- coding: utf-8 -*-
"""减责举证参考实现 v0.1 —— 只追加举证留痕日志

对应《关于完善数据规则 赋能人工智能创新发展的若干意见（征求意见稿）》
第（七）条减责举证口径缝隙：把「已落实、已采取」的举证形式落在
可验证的记录留存上——只增不改的审计日志＋完整性校验链，
使「来源可查验、使用过程可追溯」成为可操作的减责依据。

设计要点：
1. 只追加：不提供任何修改或删除已入链记录的接口；
2. 链式哈希：每条记录携带前一条记录的哈希，改动任何一条即断链；
3. 可第三方核验：导出 JSONL 后，任何第三方用 verify/CLI 即可独立复核，
   无需信任记录方。
"""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Dict, List, Optional

GENESIS_HASH = "0" * 64
_HASHED_FIELDS = ("seq", "ts", "event", "prev_hash")


def _canonical(payload: Dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _entry_hash(entry: Dict[str, Any]) -> str:
    payload = {k: entry[k] for k in _HASHED_FIELDS}
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


class EvidenceLog:
    """只追加的举证留痕日志。"""

    def __init__(self) -> None:
        self._records: List[Dict[str, Any]] = []
        self._prev: str = GENESIS_HASH

    # ---- 写入（唯一入口，只追加） ----
    def append(self, event: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(event, dict):
            raise TypeError("event 必须是 dict")
        entry = {
            "seq": len(self._records) + 1,
            "ts": _now(),
            "event": event,
            "prev_hash": self._prev,
        }
        entry["hash"] = _entry_hash(entry)
        self._records.append(entry)
        self._prev = entry["hash"]
        return json.loads(json.dumps(entry, ensure_ascii=False))

    # ---- 导出 / 载入（JSONL，逐行一条记录） ----
    def export(self, path: str) -> int:
        with open(path, "w", encoding="utf-8") as f:
            for entry in self._records:
                f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
        return len(self._records)

    @classmethod
    def load(cls, path: str) -> "EvidenceLog":
        log = cls()
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    log._records.append(json.loads(line))
        if log._records:
            log._prev = log._records[-1]["hash"]
        return log

    # ---- 校验 ----
    def verify(self) -> Dict[str, Any]:
        """独立复核完整性校验链，返回可展示的核验报告。"""
        breaks: List[Dict[str, Any]] = []
        prev = GENESIS_HASH
        for i, entry in enumerate(self._records):
            expect_seq = i + 1
            if entry.get("seq") != expect_seq:
                breaks.append({"seq": entry.get("seq"), "reason": "seq 不连续"})
            if entry.get("prev_hash") != prev:
                breaks.append({"seq": entry.get("seq"), "reason": "prev_hash 断链"})
            try:
                recomputed = _entry_hash(entry)
            except KeyError:
                breaks.append({"seq": entry.get("seq"), "reason": "记录字段缺失"})
                break
            if entry.get("hash") != recomputed:
                breaks.append({"seq": entry.get("seq"), "reason": "哈希不匹配（记录被改动）"})
            prev = entry.get("hash", prev)
        return {
            "pass": not breaks,
            "checked": len(self._records),
            "head_hash": self._records[-1]["hash"] if self._records else GENESIS_HASH,
            "breaks": breaks,
        }

    # ---- 锚定（v0.2）：把链头哈希交给外部参照物，回执本身入链 ----
    def anchor(self, receipt: Dict[str, Any]) -> Dict[str, Any]:
        """把锚定回执作为特殊记录追加进链。

        回执由外部锚定适配器生成（见 anchor_adapters.py），
        本方法只负责入链——回执一旦入链同样受哈希链保护，
        事后改回执即断链。
        """
        if not isinstance(receipt, dict) or "anchored_hash" not in receipt:
            raise ValueError("锚定回执必须是含 anchored_hash 的 dict")
        return self.append({"type": "anchor", "receipt": receipt})

    def anchors(self) -> List[Dict[str, Any]]:
        """列出全部锚定记录（只读视图）。"""
        return [dict(r) for r in self._records if r.get("event", {}).get("type") == "anchor"]

    # ---- 只读视图 ----
    def head(self) -> Optional[Dict[str, Any]]:
        return dict(self._records[-1]) if self._records else None

    def __len__(self) -> int:
        return len(self._records)
