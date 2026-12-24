# 验收结果

| Skill 版本 | 独立测试 | 结论 |
| --- | --- | --- |
| `fe443b7` | [英国 20 天](trials.md#fe443b7--英国原条件完整待核稿及换住) | 通过预算取舍、待核行程和调整一晚住宿的复核。**未证实四人能在 £7,500 内订齐。** |
| `3ed2800` | [费城 1 天、东京 3 天、北海道 20 天](trials.md#3ed2800--费城东京和北海道) | 三个独立会话使用同一版 Skill 完成规划，均通过内容和网页复核。 |

`fe443b7` 只独立复测了英国。其他三例的结论仅适用于表中列出的版本。价格、余量和实际路况需在出行前重新确认。

## 复核方法

按 [场景](scenarios.md) 生成 philly、tokyo、britain 三个目录，在 britain/before 保留修改前数据和网页。分别运行 browser.cjs 后，用 `python3 -B evals/verify_cases.py /path/to/cases` 检查这些指定用例。其他路线无需使用这组固定日期和预算。

已有原始快照时，可按下列命令复核换住前后的数据。快照保存在本地，不随 Skill 发布。行程是否充实、路程是否合理仍需按[评审方法](rubric.md)逐日判断。

```sh
# 英国
python3 -B -c "from pathlib import Path; from evals.verify_cases import compare; p=Path('/path/to/audit'); compare(p/'twenty',p/'twenty-before','britain')"

# 北海道、费城和东京
python3 -B evals/verify_cases.py /path/to/audit --snapshots --hokkaido
```
