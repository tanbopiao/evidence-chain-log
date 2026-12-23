---
name: evidence-chain-log
description: 把「合规措施已落实」从一句口号，变成拿得出手、可第三方核验的证据。
---

# evidence-chain-log · 只追加的举证留痕链

把「合规措施已落实」从一句口号，变成拿得出手、可第三方核验的证据。

## 何时使用

- 定位：把「合规措施已落实」从一句口号，变成拿得出手、可第三方核验的证据。
- 详细能力边界与用法以本仓 README 为权威说明。

## 最小用法

```bash
pip install evidence-chain-log
```

## 自检

```bash
python3 test_evidence_log.py   # 11 项用例：追加成链、核验、导出重载、篡改检测、抽链断链、锚定入链、锚定篡改检测、断链拒锚
```
