# Track 5 · A 论文检索

输入研究关键词、目标会议和可选年份，输出带原始摘要和来源链接的论文列表。B 可直接读取 JSON，D 可导入 Python 函数。仅依赖 Python 3.9+ 标准库。

## 第一次运行

在解压后的 `task_a` 目录打开终端。下面用 ACL 机器翻译论文演示，实际主题和会议由调用方指定。

```bash
python3 -m paper_search "machine translation" --venue ACL --source demo --limit 6 -o results/demo.json
```

这一步无需网络或密钥。打开 `results/demo.json` 查看结果。要实时查询并生成给 B 的文件，运行以下命令。

```bash
python3 -m paper_search "machine translation" --venue ACL --year-from 2023 --year-to 2023 --limit 3 -o results/papers.json --report results/report.json
```

- `-o` 保存 UTF-8 JSON 数组。省略时输出到标准输出。诊断写到标准错误。
- `--report` 额外保存检索参数、可用来源、剔除原因、警告和论文。输出路径已存在时会覆盖。
- `--limit` 为 1–20，默认 5。年份范围包含两端。`--venue "ACL 2024"` 也会约束年份。
- `--source auto` 默认先查 Semantic Scholar，结果不足或接口失败时向 OpenAlex 补查。可指定 `semantic` 或 `openalex`。只有显式选择 `demo` 才会使用 6 篇本地样例。
- 实时检索默认检查链接。离线样例可加 `--verify` 联网重查。调试时 `--no-verify` 会跳过检查，输出标为 `unchecked`。
- 命令退出码 0 表示至少返回一条，1 表示没有合格记录，2 表示参数、文件或服务错误。调用失败后不要沿用旧文件。
- 实时查询会向学术数据库发送关键词、会议和年份，也会访问候选来源链接。可选密钥从本地环境变量 `S2_API_KEY`、`OPENALEX_API_KEY` 读取。程序不会自动加载 .env。请勿在代码、数据文件或 Git 里放密钥。

课程使用 uv 时，在同一目录运行以下命令。Windows 可用 `py` 代替 `python3`，也可以统一使用 uv。

```bash
uv sync --locked
uv run python -m paper_search "nearest neighbor machine translation" --venue ACL --source demo --limit 4 -o results/knn.json
uv run python -m unittest discover -s tests -v
```

## B 和 D 如何接入

给 B 的现成示例见 [examples/papers_for_b.json](examples/papers_for_b.json)。它来自一次在线检索，包含 3 篇 ACL 2023 论文。先用它联调，再替换为本组实际主题的结果。

```python
from paper_search import search_papers

papers = search_papers("machine translation", "ACL", limit=3, year_from=2023, year_to=2023)
for p in papers:
    print(p["id"], p["title"], p["url"])
```

D 将 `paper_search/` 放在项目根目录，保留同级 `examples/acl/papers.json` 以支持离线演示。若主项目已有 uv 配置，继续使用主项目的配置和锁文件即可。联网函数是同步调用，界面可放在后台任务中执行。

```python
from paper_search import SearchError, search

def retrieve_for_ui(topic, venue, limit=5):
    try:
        result = search(topic, venue, limit)
    except (SearchError, ValueError) as exc:
        return {"papers": [], "warnings": [str(exc)], "error": True}
    return result
```

界面显示 `warnings`，只在 `papers` 非空时交给 B。要求所有条目都有可核对的论文页时，仅使用 `link_status == "verified_paper"` 的记录。建议连同本轮 JSON 固定保存引用编号，切勿把不同查询的 P1 合并。

| 字段 | 含义 |
| --- | --- |
| `id` | 本轮引用编号 P1、P2 等。跨轮次可用 DOI 或来源记录关联 |
| `title`、`abstract` | 来源标题和摘要。OpenAlex 摘要按词位还原，空缺时剔除 |
| `authors`、`year` | 作者字符串数组和索引年份。作者信息可能不完整 |
| `venue`、`venue_raw` | 标准会议名和原始论文集名称 |
| `doi` | 数据库所列 DOI，可能为空，也可能是合并记录中的预印本 DOI |
| `source`、`record_url` | 数据来源和可追溯的索引地址 |
| `url`、`publication_url` | 展示链接和原始论文页候选地址。后者可为空或尚未核实 |
| `link_status`、`checked_at` | 核验类型和 UTC 时间。跳过检查时为 unchecked 和 null |

`verified_paper` 表示论文页响应成功且标题匹配。`verified_catalogue` 表示只核对到索引记录，OpenAlex 的链接会打开 JSON。核验不保证全文免费、文章结论正确或链接永久有效。写作时按摘要能支持的范围引用，具体指标和实验条件应回到原文核对。

## 检索方法和边界

1. 向 [Semantic Scholar](https://www.semanticscholar.org/product/api) 或 [OpenAlex](https://help.openalex.org/api/) 请求候选。每个来源最多取前 100 条，优先保留先查到的来源。接口限流时可能返回不足。
2. 二次核对年份与会议元数据。ACL、NeurIPS、ICML、CVPR 支持常见全称和缩写，主会筛选排除可识别的 Findings、Workshop 等。其他会议按名称严格匹配，覆盖有限。会议名称异常、摘要缺失或索引年份错误会导致漏检。
3. 建议使用简短英文关键词。去除常见英文虚词后，超过一半的不同关键词须出现在标题或摘要中，标题命中权重更高。未做自动翻译、同义词扩展和语义检索。两词查询要求两个词都命中。
4. 按 DOI 或规范化标题去重。在受限的 HTTPS 域名范围内核验候选标题，无法核对论文页时尝试索引记录。每个来源至多检查「所缺篇数的两倍加二」条候选，宁可少给也不自动补入示例。
5. `SearchError` 表示所有请求的检索服务都失败。成功查询但筛选后为空时返回空数组，可查看报告中的 `rejected`。字段 `malformed` 也包括元数据冲突。

## 测试和失败案例

无需网络即可运行 `python3 -m unittest discover -s tests -v`。在线抽查详见 [examples/verification.json](examples/verification.json)，记录了查询、实际来源、链接状态和时间。2026-12-08 的一次抽查中，ACL 3 篇、ICML 2 篇及 NeurIPS 1 篇核对到论文页，另有 NeurIPS 1 篇、CVPR 2 篇只核对到数据库记录。该次 Semantic Scholar 返回 HTTP 429，由 OpenAlex 完成检索。另有 6 篇离线样例单独联网复核，未计入上述 9 篇。抽查结果仅用于开发验证。

以下两个问题在开发过程中复现并修复，供 E 整理失败案例。两次均用本地 6 篇论文和默认上限 5，修复后均返回空列表。它们已经用于调试，不应计入独立测试集。

| 输入 | 修复前的结果与原因 | 修复措施及回归测试 |
| --- | --- | --- |
| `machine vision`，ACL | 返回 5 篇机器翻译论文。仅命中 machine 就达到了原先的半数阈值 | 改成严格超过半数，见 `test_two_term_false_positive` |
| `machine translation`，ACL 2024 | 返回 5 篇 2023 论文。会议标准化时丢掉了年份 | 单独提取年份并与范围校验，见 `test_edition_is_a_hard_filter` |

## 示例来源

[ACL Anthology](https://aclanthology.org/volumes/2023.acl-long/) 的 6 篇离线示例逐条保留作者和原文链接。摘要 © 2023 ACL，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供，仅转换为 JSON 格式。在线示例由 OpenAlex 返回，标题与 ACL Anthology 对应页面核对，摘要按索引词位还原。正式选题请重新检索。
