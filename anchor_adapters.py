# -*- coding: utf-8 -*-
"""可信时间戳锚定适配器 v0.2

锚定＝把举证链的链头哈希交给外部参照物，使「记录何时存在」
不依赖记录方自证。适配器注入纪律：本模块不持有任何凭据，
锚定目标由调用方传入。

内置两种锚定方式（纯标准库，零依赖）：
1. LocalAnchorFile —— 本地锚定账本：把链头哈希追加写入一个
   只增不改的锚定文件，适合离线或内网场景；
2. HttpAnchor —— HTTP 锚定服务：把链头哈希 POST 到调用方
   指定的锚定服务地址，保存响应作为回执，适合对接 RFC 3161
   时间戳服务网关或企业内部存证服务。

边界声明：锚定提供的是「存在性证明」的参照物，不替代
监管对证据效力的认定。
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from typing import Any, Dict


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


class LocalAnchorFile:
    """本地锚定账本：只追加文件，每行一条锚定回执。"""

    def __init__(self, path: str) -> None:
        self.path = path

    def anchor(self, head_hash: str) -> Dict[str, Any]:
        receipt = {
            "anchor_type": "local_file",
            "anchored_hash": head_hash,
            "anchored_at": _now(),
        }
        receipt["receipt_sha256"] = hashlib.sha256(
            json.dumps(receipt, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(receipt, ensure_ascii=False, sort_keys=True) + "\n")
        return receipt

    def verify_anchor(self, head_hash: str) -> bool:
        """核验锚定账本中是否存在对指定链头哈希的锚定回执。"""
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    receipt = json.loads(line)
                    if receipt.get("anchored_hash") == head_hash:
                        return True
        except FileNotFoundError:
            return False
        return False


class HttpAnchor:
    """HTTP 锚定服务适配器：把链头哈希交给外部存证服务。"""

    def __init__(self, url: str, timeout: int = 10) -> None:
        self.url = url
        self.timeout = timeout

    def anchor(self, head_hash: str) -> Dict[str, Any]:
        payload = json.dumps({"hash": head_hash, "submitted_at": _now()}).encode("utf-8")
        req = urllib.request.Request(
            self.url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            body = resp.read().decode("utf-8")
        try:
            response = json.loads(body)
        except json.JSONDecodeError:
            response = {"raw": body}
        return {
            "anchor_type": "http",
            "anchor_url": self.url,
            "anchored_hash": head_hash,
            "anchored_at": _now(),
            "response": response,
        }
