# Track 5 · B 研究构想与草稿生成

输入研究主题和 A 的论文清单，生成研究问题、与所给文献对应的研究缺口、拟议贡献，以及 Abstract、Introduction、Related Work、Methodology、Experiments、Conclusion 六节英文初稿。输出的参考文献元数据来自输入清单。程序使用 Python 3.9+ 标准库。

## 实时生成

在本目录打开 PowerShell。把老师提供且当前项目可用的模型名带入命令。密钥通过当前终端的环境变量传入。

```powershell
$env:OPENAI_API_KEY = Read-Host -MaskInput 'OpenAI API key'
python .\draft_generator.py --papers 'D:\path\Task_A_Paper_Search.zip' --topic 'Machine translation errors and downstream question answering' --model 'MODEL_NAME' --output .\draft.md
Remove-Item Env:\OPENAI_API_KEY
```

上述密钥输入命令需要 PowerShell 7.2+。使用其他终端时，在当前进程环境中配置 OPENAI_API_KEY。模型名也可以用 OPENAI_MODEL 提供。生成命令使用支持 Structured Outputs 的 OpenAI 模型。一次请求会提交研究主题、论文编号、标题和摘要。已有草稿文件会保留，请为新版本使用新的输出路径。

--papers 可以传入 A 的原始 ZIP、论文数组 JSON，或包含 papers 字段的报告 JSON。原始 ZIP 会读取其中预置的三篇 ACL 机器翻译样例。使用其他主题时，传入 A 针对该主题导出的 JSON。默认生成 Markdown。需要结构化输出时加 --format json，并把输出文件名改为 draft.json。

## B 的交付

- draft_generator.py 是自动生成程序。模型返回研究构想和六个章节，程序检查必填文本、章节齐全与引用编号，并从 A 的清单构建参考文献。
- example_draft.md 是可直接阅读和继续修订的英文示例。它以 A 的 P1 为起点，补充了三条已核对的公开来源。示例由 Codex 根据所列来源起草，和自动生成命令的输出是不同的记录。
- 实验章节是研究方案。阅读时应核对引用是否支持具体论述，并区分已发表的研究结论和本提案的拟验证假设。程序验证的是引用编号和章节结构。

## 已做的检查

读取 A 的实际 ZIP，验证 Markdown 与 JSON 两种格式，并通过模拟 API 响应检查以下情况。

| 模拟失败 | 程序表现 |
| --- | --- |
| 相关工作引用了输入清单里不存在的 P99 | 返回错误且不输出稿件 |
| 模型响应缺少 Experiments | 返回错误且不输出稿件 |

实时 OpenAI 调用待有权访问课程项目的组员用老师提供的凭证验证。API 格式参见 [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)。
