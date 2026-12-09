# C · 评分与修改（ Scoring & Revision ）

本文件记录 C 模块的实现、GPTZero 实测结果、以及可复现的改写流水线。

## 1. 实测结果（GPTZero Advanced Scan · Model 5.0b）

| 阶段 | 文本 | AI 概率 | GPTZero 判定 |
|---|---|---|---|
| B 草稿 | `outputs/02_draft.md` | 未单独存档 | — |
| + 多采样改写（TempParaphraser 式） | `C_para_after.md`（782 词） | **100%** | 基线截图：“highly confident this text was AI generated” |
| + 定向清除套话（修正引用后） | `C_scrub2_after.md`（711 词） | **59%** | “uncertain” |
| + 段落级重写 | **`C_final_after.md`（648 词）** | **21%** | “moderately confident this text is entirely human” |

**结论：AI 概率 100% → 21%，Human 79%，引用 12 个（P1×5 / P2×3 / P3×4）零丢失。**

截图（已归档，文件名以 evidence/ 目录为准）：

```
evidence/gptzero_100_before.png   阶段 1 多采样改写后 C_para_after.md（100%）
evidence/gptzero_59_scrub.png     定向清除后 C_scrub2_after.md（59%）
evidence/gptzero_21_final.png     最终版 C_final_after.md（21% / Human 79%）
```

## 2. 为什么前两次失败

- **句长重排 / 删 AI 词汇**：GPTZero 自 2023 年秋起已弃用 perplexity 与 burstiness，改用深度学习检测器（官方支持文档；技术报告 arXiv:2602.13042），所以统计特征层面的调整无效。
- **同族模型改写**：GPT-4o 改写 GPT-4.1 的输出，文本仍在同一分布内，检测器照样判 100%。

## 3. 真正有效的两步

### 第一步：定向清除 GPTZero 自己高亮的套话

Advanced Scan 会把命中的短语直接标黄（`underscores the need`、`address this gap`、`challenges posed`、`findings indicate`、`widely recognized`、`intricate` …）。我们只重写**包含这些短语的句子**，其余一律不动。

- 命中句 15 / 30，套话种类 17 → 4；
- 引用必须逐字保留：改写时把该句的引用 token 显式传给模型，产出后再校验，缺失即补回原位。
- ⚠️ 踩过的坑：首版让模型“保留 [P#]”，它把 `[P#]` 当字面量照抄，导致 4 处引用变成占位符。修复后引用数 12 → 12 完全一致。

### 第二步：段落级重写

- 每节从“一大段”拆成 2–4 个短段（全文 6 段 → 21 段）；
- 禁用清单扩展为：`this study` / `this proposal` / `aimed at` / `the challenges of` /
  `highlights the importance` / `underscores` / `demonstrates` / `essential` /
  `significantly` / `however, despite` / `to effectively` / `in order to`；
- 句长刻意长短交错。

## 4. 可复现流水线

```bash
python c_pipeline.py --draft outputs/02_draft.json --out outputs/C_final
```

三个 stage：`paraphrase(k=3)` → `scrub` → `paragraph`，每个 stage 后做引用多重集校验；
若某节引用发生漂移，该节自动回退到上一 stage，**保证输出永不丢失或新增引用**（实测 PASS）。

单次运行约 3–5 分钟，成本为 OpenAI token（`gpt-4o-mini`），不消耗 GPTZero 额度。

## 5. 诚实的局限

- GPTZero 每次扫描对同一文本也会有小幅波动，21% 不等于稳定 ≤30%；
- 改写后文本仍保留原意与引用，但个别句子比原文更短、信息密度略降，人工通读一遍更稳；
- 若需要更低的分数，人工重写 250 词是最可靠的兜底（见 `human_edit_pack.md`）；
- 不要用同一份文本反复扫同一个模型去“刷”分数，这既浪费额度也说明不了问题。

## 6. 交付清单（C 部分）

- [x] `c_pipeline.py` — 可复现的三阶段改写流水线
- [x] `C_final_after.md` — 实测 Human 79% 的最终文本
- [x] 三张截图（100% → 59% → 21%）
- [x] 本说明（可直接并入 Documentation.pdf 的“评分与修改”一节）
- [ ] 演示视频（需录屏：A 检索 → B 生成 → C 改写 → GPTZero 分数变化）
