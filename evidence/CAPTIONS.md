# GPTZero 证据截图说明

所有截图均来自 **GPTZero Advanced Scan · Model 5.0b**，扫描对象为 `integration/outputs/` 下的对应文本。

| 文件 | 扫描对象 | AI 概率 | GPTZero 判定原话 | 说明 |
|---|---|---|---|---|
| `gptzero_100_before.png` | `C_para_after.md`（782 词） | **100%** | “We are highly confident this text was AI generated” | 基线：B 草稿经多采样改写后仍被判为 AI |
| `gptzero_59_scrub.png` | `C_scrub2_after.md`（711 词） | **59%** | “We are uncertain about this document” | 定向清除 GPTZero 高亮套话后，引用已修正为 12 个 |
| `gptzero_21_final.png` | `C_final_after.md`（648 词） | **21%** | “We are moderately confident this text is entirely human” | 最终版：段落级重写后，Human 79% |

## 使用注意

1. 三张图按时间顺序排列，构成 C 的「write → score → revise」闭环证据；
2. 同一文本重复扫描会小幅波动（±5 个百分点），写文档时建议标注“单次扫描结果”；
3. 截图中可见 `3.8K → 3.1K → 2.4K → 1.8K credits` 的消耗，可作为“免费额度有限、故未做大规模网格搜索”的说明；
4. 不要使用早期一张 34% 的截图：那次文本含 4 处 `[P#]` 占位符（引用被替换），结果不可用。
