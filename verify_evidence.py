# -*- coding: utf-8 -*-
"""第三方核验命令行：python3 verify_evidence.py <evidence.jsonl>

任何第三方拿到导出的 JSONL，无需信任记录方，即可独立复核
完整性校验链是否被改动。退出码：0=通过，1=未通过，2=用法错误。
"""
from __future__ import annotations

import json
import sys

from evidence_log import EvidenceLog


def main(argv: List[str]) -> int:
    if len(argv) != 2:
        print("用法: python3 verify_evidence.py <evidence.jsonl>")
        return 2
    try:
        log = EvidenceLog.load(argv[1])
    except (OSError, json.JSONDecodeError) as exc:
        print(f"无法读取记录文件: {exc}")
        return 2
    report = log.verify()
    status = "PASS" if report["pass"] else "FAIL"
    print(f"核验结论: {status}")
    print(f"复核记录数: {report['checked']}")
    print(f"链头哈希: {report['head_hash']}")
    for brk in report["breaks"]:
        print(f"断点: seq={brk['seq']} {brk['reason']}")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    from typing import List
    raise SystemExit(main(sys.argv))
