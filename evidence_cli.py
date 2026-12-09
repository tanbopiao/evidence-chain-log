# -*- coding: utf-8 -*-
"""减责举证统一命令行 v0.2

用法：
  python3 evidence_cli.py append  <log.jsonl> '<事件JSON>'   追加一条业务记录
  python3 evidence_cli.py verify  <log.jsonl>                独立复核完整性
  python3 evidence_cli.py anchor  <log.jsonl> --local <锚定文件>
  python3 evidence_cli.py anchor  <log.jsonl> --url <锚定服务地址>
  python3 evidence_cli.py anchors <log.jsonl>                列出锚定记录

退出码：0=成功，1=核验未通过，2=用法或读取错误。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import List

from anchor_adapters import HttpAnchor, LocalAnchorFile
from evidence_log import EvidenceLog


def _load(path: str) -> EvidenceLog:
    return EvidenceLog.load(path)


def _save(log: EvidenceLog, path: str) -> None:
    log.export(path)


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="减责举证留痕链命令行")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_append = sub.add_parser("append", help="追加一条业务记录")
    p_append.add_argument("log")
    p_append.add_argument("event", help="事件 JSON 字符串")

    p_verify = sub.add_parser("verify", help="独立复核完整性校验链")
    p_verify.add_argument("log")

    p_anchor = sub.add_parser("anchor", help="把链头哈希交给外部锚定，回执入链")
    p_anchor.add_argument("log")
    p_anchor.add_argument("--local", dest="local", help="本地锚定账本文件路径")
    p_anchor.add_argument("--url", dest="url", help="HTTP 锚定服务地址")

    p_list = sub.add_parser("anchors", help="列出锚定记录")
    p_list.add_argument("log")

    args = parser.parse_args(argv)

    if args.cmd == "append" and not os.path.exists(args.log):
        log = EvidenceLog()  # 首次使用：文件不存在时直接开新账
    else:
        try:
            log = _load(args.log)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"无法读取记录文件: {exc}")
            return 2

    if args.cmd == "append":
        try:
            event = json.loads(args.event)
        except json.JSONDecodeError as exc:
            print(f"事件不是合法 JSON: {exc}")
            return 2
        entry = log.append(event)
        _save(log, args.log)
        print(f"已追加 seq={entry['seq']} hash={entry['hash']}")
        return 0

    if args.cmd == "verify":
        report = log.verify()
        print(f"核验结论: {'PASS' if report['pass'] else 'FAIL'}")
        print(f"复核记录数: {report['checked']}")
        print(f"链头哈希: {report['head_hash']}")
        for brk in report["breaks"]:
            print(f"断点: seq={brk['seq']} {brk['reason']}")
        return 0 if report["pass"] else 1

    if args.cmd == "anchor":
        if not log.verify()["pass"]:
            print("链完整性未通过，拒绝锚定——先修复断链再锚定")
            return 1
        if args.local:
            receipt = LocalAnchorFile(args.local).anchor(log.head()["hash"])
        elif args.url:
            try:
                receipt = HttpAnchor(args.url).anchor(log.head()["hash"])
            except Exception as exc:  # noqa: BLE001 —— CLI 边界统一报错
                print(f"锚定服务调用失败: {exc}")
                return 2
        else:
            print("请指定 --local <锚定文件> 或 --url <锚定服务地址>")
            return 2
        entry = log.anchor(receipt)
        _save(log, args.log)
        print(f"锚定回执已入链 seq={entry['seq']} anchored_hash={receipt['anchored_hash']}")
        return 0

    if args.cmd == "anchors":
        records = log.anchors()
        print(f"锚定记录数: {len(records)}")
        for r in records:
            receipt = r["event"]["receipt"]
            print(f"  seq={r['seq']} 类型={receipt.get('anchor_type')} 锚定哈希={receipt.get('anchored_hash')}")
        return 0

    return 2


def console_main() -> None:
    """pip 安装后的命令行入口（evidence-chain-log）。"""
    raise SystemExit(main(sys.argv[1:]))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
