# Agent 自装手册 — evidence-chain-log

## 1. 环境确认

```bash
python3 --version
```

## 2. 安装

```bash
pip install evidence-chain-log
```

源码路径：

```bash
git clone https://github.com/tanbopiao/evidence-chain-log.git
cd evidence-chain-log
```

## 3. 验证

```bash
python3 test_evidence_log.py   # 11 项用例：追加成链、核验、导出重载、篡改检测、抽链断链、锚定入链、锚定篡改检测、断链拒锚
```

## 4. 首次调用自检

按 README 快速开始/用法节跑一遍，输出与 README 预期一致即接入完成。

## 5. 常见问题

- **安装失败**：确认网络可达与 Python 版本；具体依赖以 README 为准。
- **行为与 README 不符**：以 README 最新说明为准，必要时提 issue。
