# Track 5 · A+B+C 交接包（给 D）

> 交接人：C 负责人 · 日期：2026-12-09
> 【D 修订 2026-12-09】截图核对：100% 那张扫描的是 `C_para_after.md`（截图标题栏可见），不是 B 原始草稿；B 原始草稿未单独存档扫描结果。测试数更正为 19。
> 内容：论文检索（A）、草稿生成（B）、评分与改写（C）三个模块的**可运行代码 + 实测证据**
> 你（D）要做的是：把这三块接进同一个界面、建仓库、出 `uv.lock` / `Readme.pdf` / 系统流程图。

---

## 一、目录结构

```
Track5_ABC_handover/
├── task_a/                  A：论文检索（paper_search 包）
│   ├── paper_search/        ← 核心代码（Python 标准库，无第三方依赖）
│   ├── examples/            ← 离线示例 + 检索验证记录
│   └── tests/               ← 单元测试（python -m unittest discover -s tests -v）
├── task_b/                  B：草稿生成
│   ├── draft_generator.py   ← 核心（OpenAI Responses API + Structured Outputs）
│   └── example_draft.md
├── integration/             C 与 A/B 的串联
│   ├── pipeline_abc.py      ← A→B→C 一条命令跑完（入口）
│   ├── c_pipeline.py        ← C 的三阶段改写流水线
│   ├── c_paraphrase.py      ← 阶段 1：多采样改写
│   ├── c_scrub.py           ← 阶段 2：定向清除套话
│   ├── c_para_rewrite.py    ← 阶段 3：段落级重写
│   ├── skills/              ← 引用的开源 skill（Aboudjem/humanizer-skill, MIT, 342★）
│   ├── README_C.md          ← C 的方法与分数说明（可直接并入 Documentation）
│   ├── human_edit_pack.md   ← 备用：人工改写提纲
│   └── outputs/             ← 各阶段产物（草稿、改前、改后）
└── evidence/                ← GPTZero 截图（C 的评分证据）
    ├── gptzero_100_before.png
    ├── gptzero_59_scrub.png
    ├── gptzero_21_final.png
    └── CAPTIONS.md
```

---

## 二、快速跑通（5 分钟）

```powershell
# 1) 设密钥（不要提交进 git）
$env:OPENAI_API_KEY = 'sk-...'      # B 和 C 需要
$env:OPENAI_MODEL   = 'gpt-4.1-mini' # 可选，默认 gpt-4.1-mini

# 2) 进入 integration
cd Track5_ABC_handover\integration

# 3) 离线跑通 A→B→C（用 A 自带的 3 篇示例论文，不联网检索）
python pipeline_abc.py --offline --section Abstract
```

在线检索（真实查 ACL 论文）：

```powershell
python pipeline_abc.py --topic "retrieval augmented generation hallucination" --venue ACL --limit 3
```

> A 的 Semantic Scholar 经常返回 429，它会**自动切到 OpenAlex**，无需额外配置。日志里会打印
> `warning: semantic: HTTP 429` 和最终 `providers=['openalex']`，这是**预期行为**，不是故障。

---

## 三、三个模块的接口（接界面时用这些）

### A · 检索

```python
from paper_search import search            # task_a 加入 sys.path
report = search(topic, venue, limit=5, source="auto")
papers = report["papers"]                  # list[dict]
# 字段：id(P1,P2…), title, abstract, url, authors, year, venue, doi, link_status
```
- `report["warnings"]` 要显示在界面上；
- `papers` 为空时**不要**进入 B（会生成无依据草稿）；
- 只有 `link_status == "verified_paper"` 的条目才算链接已核验。

### B · 生成

```python
from draft_generator import (normalize_papers, response_payload, fetch_response,
                             parse_response, validate_draft, render_markdown)
papers_map = normalize_papers(papers)
draft = validate_draft(parse_response(fetch_response(
    response_payload(model, topic, papers_map), key)), papers_map)
md = render_markdown(draft)
```
- 需要环境变量 `OPENAI_API_KEY` 与 `OPENAI_MODEL`；
- `validate_draft` 会强制：六章节齐全、引用必须是 A 给的 id、Related Work 至少一个引用；
- 失败会抛 `DraftError`，界面上应显示错误并**停止**，不要重试到无限。

### C · 改写 + 评分

```python
# 三阶段流水线（推荐）
python c_pipeline.py --draft outputs/02_draft.json --out outputs/C_final
# 或在代码里：final, report, stages = c_pipeline.run(sections)（D 已补充）
# 产物：C_final_after.md（最终文本）、C_final_report.json（引用校验结果）
```
- 每个阶段后做引用多重集校验，**漂移的章节自动回退**，所以输出一定保留原有引用；
- 成本：OpenAI token（`gpt-4o-mini` 为主），不消耗 GPTZero；
- GPTZero 打分是**人工网页操作**（免费额度有限），不接 API。

---

## 四、密钥与配置（重要）

- **本包不含任何密钥**，`key.txt` 已被排除；
- A 不需要 key（Semantic Scholar 可选 `S2_API_KEY`，OpenAlex 免 key）；
- B/C 必须有 `OPENAI_API_KEY`；
- 建议 D 在 `.env` 或系统环境变量里配置，并确认 `.gitignore` 含 `key.txt` / `.env`。

---

## 五、实测证据（C 的分数变化）

| 阶段 | 文本 | GPTZero | 截图 |
|---|---|---|---|
| C 阶段 1（多采样改写）后 | `C_para_after.md`（截图显示 789 词） | **AI 100%** | `evidence/gptzero_100_before.png` |
| + 定向清除套话 | `C_scrub2_after.md`（711 词） | **AI 59% / Human 41%** | `evidence/gptzero_59_scrub.png` |
| + 段落级重写 | `C_final_after.md`（648 词） | **AI 21% / Human 79%** | `evidence/gptzero_21_final.png` |

- 三次扫描都是 **Model 5.0b / Advanced Scan**；
- 引用数始终为 12（P1×5 / P2×3 / P3×4），零丢失；
- 期间失败的两条路线（句长重排、纯多采样改写）都是 100%，原因与结论写在 `integration/README_C.md`。

---

## 六、已知问题与修复记录（写进文档 / 失败案例）

| # | 现象 | 根因 | 处理 |
|---|---|---|---|
| 1 | B 间歇性报 `Unknown citations: P1,P2` | 正则把 `[P1, P2]` 当成一个 ID | 校验按逗号拆分 + prompt 禁止组引用；已改 `task_b/draft_generator.py`，连续 5 次通过 |
| 2 | C 首版输出出现字面 `[P#]`，4 处引用丢失 | 模型把“保留 `[P#]`”当字面量 | 改写时显式传入该句的真实引用 token，产出后校验并补回 |
| 3 | A 的 Semantic Scholar 经常 429 | 匿名访问限流 | 代码已自动回退 OpenAlex，界面需展示 `warnings` |
| 4 | 两次改写后 GPTZero 仍 100% | 自 2023 秋起 GPTZero 弃用 perplexity/burstiness，改为深度模型 | 改用“清除其高亮的套话 + 段落级重写”，降至 21% |

---

## 七、D 需要完成的部分

1. **界面**：把 A（检索）、B（生成）、C（改写+分数录入）串成一个页面或 CLI 菜单；
   - 建议页面顺序：输入 topic/venue → 显示 papers（含 warnings）→ 生成草稿 → 改写 → 记录 GPTZero 分数；
   - 错误处理：A 空结果停止；B `DraftError` 显示原因；C 引用校验失败时提示。
2. **仓库**：`paper_search/`、`task_b/`、`integration/` 放入同一仓库，保留 `examples/acl/`；
3. **`uv.lock`**：A 只依赖标准库，B/C 也只依赖标准库（HTTP 用 `urllib`），`uv sync --locked` 应该直接通过；
4. **`Readme.pdf`**：合并 A/B/C 的说明（`task_a/README.md`、`task_b/README.md`、`integration/README_C.md`）；
5. **系统流程图**：A → B → C → GPTZero（人工）→ 证据归档。

---

## 八、验收清单（交给 D 之前已核对）

- [x] `python -m unittest discover -s tests -v`（task_a）19 个测试通过
- [x] `pipeline_abc.py --offline` 端到端跑通（A→B→C）
- [x] `pipeline_abc.py --topic ... --venue ACL` 在线跑通（OpenAlex）
- [x] B 连续 5 次生成无 `Unknown citations` 错误
- [x] C 三阶段输出引用校验 PASS
- [x] 三张 GPTZero 截图归档
- [x] 包内无密钥、无 `__pycache__`

---

## 九、还缺什么（不在这三块内）

- [ ] 演示视频（C 的交付要求，建议录：检索 → 生成 → 改写 → 分数变化）
- [ ] E 的人类盲测（≥3 位读者）与失败案例汇总
- [ ] D 的界面 + 流程图
- [ ] 最终 `Documentation.pdf` 合并
