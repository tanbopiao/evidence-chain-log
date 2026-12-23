# evidence-chain-log · 只追加的举证留痕链

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
把「合规措施已落实」从一句口号，变成拿得出手、可第三方核验的证据。

AI 系统出了事，最难自证的不是「做了什么」，而是「当时确实这么做了、之后没人改过」。本工具提供一件小事的完整实现：

- 数据从接入、授权校验到处理执行，每一步追加进一条**只增不改**的留痕链，每条记录挂上前一条的哈希；
- 任何第三方用一行命令即可独立复核——改动或抽掉任何一条，核验立刻报断链；
- 支持把链头哈希交给**外部时间戳锚定**（本地锚定账本或 HTTP 存证服务），使「记录何时已存在」不依赖记录方自证。

纯 Python 标准库实现，零第三方依赖，Python 3.8+ 可运行。

## 安装

```bash
pip install evidence-chain-log
```

## 快速上手（命令行）

```bash
# 1. 追加业务记录（接入 → 授权校验 → 处理执行）
evidence-chain-log append evidence.jsonl '{"action":"数据接入","source":"客户A授权文件#001","operator":"系统X"}'
evidence-chain-log append evidence.jsonl '{"action":"授权校验","result":"通过","basis":"授权文件#001"}'
evidence-chain-log append evidence.jsonl '{"action":"处理执行","scope":"仅限授权范围","tool":"分析任务#7"}'

# 2. 独立复核完整性（任何第三方、任何机器）
evidence-chain-log verify evidence.jsonl

# 3. 把链头哈希交给外部锚定（二选一）
evidence-chain-log anchor evidence.jsonl --local anchor_ledger.jsonl    # 本地锚定账本
evidence-chain-log anchor evidence.jsonl --url https://your-tsa.example/anchor  # HTTP 存证服务

# 4. 查看锚定记录
evidence-chain-log anchors evidence.jsonl
```

也可以直接用源码方式运行：`python3 evidence_cli.py <子命令> …`。

## 作为库使用

```python
from evidence_log import EvidenceLog
from anchor_adapters import LocalAnchorFile

log = EvidenceLog()
log.append({"action": "数据接入", "source": "授权文件#001"})
receipt = LocalAnchorFile("anchor_ledger.jsonl").anchor(log.head()["hash"])
log.anchor(receipt)          # 锚定回执入链，同样受哈希链保护
report = log.verify()        # {"pass": True, "checked": 2, ...}
```

## 设计要点

1. **只追加**：不提供任何修改或删除已入链记录的接口；
2. **链式哈希**：每条记录携带前一条记录的哈希，改动任何一条即断链；
3. **锚定入链**：锚定回执本身作为特殊记录入链，事后改回执同样断链；链不完整时命令行拒绝锚定；
4. **适配器注入**：锚定目标由调用方传入，本工具不持有任何凭据；
5. **可第三方核验**：导出 JSONL 后，无需信任记录方即可独立复核。

## 边界声明

- 本工具提供的是**举证能力**（可验证的记录留存与完整性证明），不构成、也不承诺任何监管或司法对责任减免的认定结果。证据效力由有权机关依法认定。
- 本项目为社区实践工具，自测通过不等于任何官方评估或认证。

## 自测

```bash
python3 test_evidence_log.py   # 11 项用例：追加成链、核验、导出重载、篡改检测、抽链断链、锚定入链、锚定篡改检测、断链拒锚
```

## 问题反馈与支持

使用中遇到问题，欢迎发邮件到 195162494@qq.com（附上你的使用场景说明），我们会尽快回复。

## 许可

Apache License 2.0，见 [LICENSE](LICENSE)。


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is evidence-chain-log?**
evidence-chain-log · 只追加的举证留痕链 (evidence-chain-log) — 把「合规措施已落实」从一句口号，变成拿得出手、可第三方核验的证据。. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

## Agent 一键接入

```bash
pip install evidence-chain-log
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)
