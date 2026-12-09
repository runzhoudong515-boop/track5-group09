# Track 5 · 交接给 E（测试与评估）

> 交接人：D · 2026-12-09
> 仓库链接：（D 推送后填写）
> 你要做的：用相同提示词与普通 ChatGPT / Claude 对比，组织 ≥3 位读者盲测，汇总 ≥10 个失败案例，写 `Evaluation.pdf`。

---

## 1. 先做一件事：按 README 在你自己的电脑上跑起来

这一步同时也是 D 的验收（"另一位组员能按说明在自己电脑上运行"），所以请**只看 `README.md`**，不要问 D。

1. `git clone <仓库链接>`，然后进入仓库文件夹
2. 按 README 第 1 节操作：`uv sync --locked` → 新建 `.env` 填 key（key 由 D 私聊发你）→ `uv run streamlit run app.py`
3. 卡在哪一步、报了什么错，**截图发给 D**，D 会修 README

跑通后请回复 D 一句"已在我电脑上跑通（系统 + Python 版本）"，D 会写进文档。

没有 key 也能看结果：在侧边栏选 **Saved demo run**。

---

## 2. 现成的测试材料

| 用途 | 文件 |
|---|---|
| 检索结果（3 篇 ACL 论文，P1–P3） | `integration/outputs/01_papers.json` |
| 本系统 B 草稿（六节） | `integration/outputs/02_draft.md` / `.json` |
| C 各阶段文本 | `integration/outputs/C_para_after.md` → `C_scrub2_after.md` → `C_final_after.md` |
| GPTZero 截图（100 → 59 → 21% AI） | `evidence/` 与 `evidence/CAPTIONS.md` |
| B 的生成提示词（与 ChatGPT/Claude 对比时用同一份） | `task_b/draft_generator.py` 里的 `response_payload()` |

**对比实验建议**

1. 拿同一个主题和同一份 `01_papers.json`，把 `response_payload()` 里的指令原样贴给普通 ChatGPT 和 Claude，得到两份草稿。
2. 三份草稿（本系统 C_final / ChatGPT / Claude）都用 GPTZero Advanced Scan 5.0b 各扫一次。
3. 再逐条核对引用：每个 `[P#]` 引用的论述，在对应论文的摘要里能不能找到支持。
4. 读者盲测：去掉标题和来源标记，打乱顺序，让 ≥3 位读者判断"人写 / AI 写"，然后统计正确率。

可以在界面第 4 步的表单里录入分数，再导出 `scores.json`。

---

## 3. 已有的失败案例（8 个，按模块）

每个模块需要提交 2 个。下面是已经整理好的，你再补 2 个自己的，凑够 10 个。

| # | 模块 | 输入 / 情境 | 失败现象 | 根因 | 修复 / 现状 | 出处 |
|---|---|---|---|---|---|---|
| 1 | A | `machine vision`，ACL | 返回 5 篇机器翻译论文 | 只命中 "machine" 就达到了旧的半数阈值 | 改成严格超过半数；有回归测试 | `task_a/README.md` |
| 2 | A | `machine translation`，ACL 2024 | 返回的是 2023 年的论文 | 会议名标准化时丢掉了年份 | 单独提取年份做硬过滤；有回归测试 | `task_a/README.md` |
| 3 | B | 正常生成 | 间歇性报 `Unknown citations: P1,P2` | 正则把 `[P1, P2]` 当成一个 ID | 按逗号拆分，并在 prompt 里禁止组引用；连续 5 次通过 | `HANDOVER_D.md` §六 |
| 4 | B | 模型漏写 Experiments，或引用了不存在的 P99（模拟） | — | 模型不遵守结构 | `validate_draft` 拒绝并停止，不会输出稿件 | `task_b/README.md` |
| 5 | C | 改写时要求"保留 [P#]" | 输出里出现字面 `[P#]`，4 处引用丢失 | 模型把占位符当成字面量照抄 | 显式传入真实引用 token，产出后校验并补回 | `integration/README_C.md` |
| 6 | C | 句长重排 / 纯多采样改写 | GPTZero 仍为 100% AI | GPTZero 改用深度模型检测；同族模型改写后仍在同一分布 | 改用"清除高亮套话 + 段落重写"，降到 21% | `integration/README_C.md` |
| 7 | D | 运行 `pipeline_abc.py`（宣称 A→B→C） | 分数与报告不一致 | 集成脚本只用简单方式改写一节，不是三阶段流水线 | 新增 `c_pipeline.run()`，CLI 和界面统一调用它 | `README.md` §7 D1 |
| 8 | D | 在其他目录运行 C 脚本 | 报 "no key" 后退出 | `key.txt` 按当前目录查找 | 改为共享 `keys.py`，按文件位置解析；有测试 | `README.md` §7 D2 |

建议你自己补的方向（第 9、10 个）：
- 引用编号正确，但论述在摘要里**找不到支持**（引用对、内容幻觉）；
- C 改写后分数降了，但**意思被改变**或信息丢失（拿 `C_para_before.md` 和 `C_final_after.md` 对比）；
- 主题与检索到的论文领域不匹配（例如样例里，RAG 幻觉主题配的是机器翻译论文）。

---

## 4. 已知局限（写评估时请如实标注）

- GPTZero 结果都是单次扫描，同一文本重复扫描约有 ±5 分的波动；
- B 的原始草稿没有存档的 GPTZero 扫描结果，100% 那张截图扫的是 C 阶段 1 之后的文本；
- Experiments 一节是**计划**，没有声称任何实验结果。
