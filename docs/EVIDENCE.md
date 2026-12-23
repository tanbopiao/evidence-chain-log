# EVIDENCE · 声称即对账

## 声称即对账表

| 产品声称 | 证据类型 | 如何复现 | 预期结果 |
| --- | --- | --- | --- |
| 把「合规措施已落实」从一句口号，变成拿得出手、可第三方核验的证据。 | README 审读 | 阅读 README.md 开头定位节 | 定位与仓库内容一致 |
| 可经 `pip` 运行 | 命令实测 | `pip install evidence-chain-log` | 命令可跑通，输出与 README 一致 |

## 证据待补

本仓为存量仓，产品能力的逐项对账表待补；当前以 README 为权威说明，未在此编造数值。

## 一键复现

```bash
pip install evidence-chain-log
python3 test_evidence_log.py   # 11 项用例：追加成链、核验、导出重载、篡改检测、抽链断链、锚定入链、锚定篡改检测、断链拒锚
```

## 回链

维护者站点与成果总册：[huodouai.com](https://huodouai.com)
