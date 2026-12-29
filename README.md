# 竞澜研究 · 竞品分析助手

输入一个研究主题和 2～3 个竞品，按**定位与功能、商业模式、差异化**并排比较。点开表格里的来源编号，可以回到对应的网页摘录。找不到匹配原文的字段会标为「待核实」。

[查看 Dify 与 FastGPT 的历史对比报告](reports/g3/comparison.md) · [本地运行](#本地运行) · [离线测试](#离线测试)

![竞澜研究 Jinglan Insight 品牌插图](assets/brand-cover.jpg)

## 本地运行

推荐使用 Python 3.12。以下命令适用于 macOS 和 Linux，在仓库根目录执行。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
```

打开 [本地工作台](http://127.0.0.1:8501)，第一次体验无需 API 密钥。

1. 点击「打开 Dify / FastGPT 示例」，载入仓库内的[历史样例](reports/g3/comparison.json)。
2. 在「竞品对比」里点击来源编号，查看摘录与原文链接。切换到「研究建议」或「全部来源」查看完整报告。
3. 点击「下载 Markdown」，保存包含对比表、核验摘录和来源链接的报告。

示例使用已保存的资料，打开原文链接才会访问对应网站。FastGPT 的商业模式一栏引用了第三方说明，当前许可和价格请以官网为准。

## 调研自己的竞品

启动前，在本机进程环境中配置下列任一变量。项目只读取已有环境变量，[配置样例](.env.example)仅列出变量名。请勿提交密钥。

| 环境变量 | 工作台的调研方式 |
| --- | --- |
| `OPENROUTER_API_KEY` | 优先使用。通过 DDGS 搜索公开网页，由 DeepSeek 从候选段落中选出证据，再由程序匹配摘录。 |
| `DEEPSEEK_API_KEY` | 通过 GPT Researcher 和 DuckDuckGo 分别调研各个竞品，再抓取来源页核对摘录。 |

可以先运行 `.venv/bin/python researcher.py --check-config` 检查凭证是否存在及 SDK 版本。此命令不调用模型，也不验证余额、网络或模型可用性。

选择「新建调研」，例如输入主题「AI Agent 开发平台」和竞品「Dify、FastGPT」。点击「开始调研」只校验输入，点击「确认并调用研究引擎」才会联网。通过 OpenRouter 比较这两个产品时，还可以选择「使用官网定向调研（备用）」，直接读取预选官网页面。启动前设置 `JINGLAN_OFFICIAL_SOURCES=1` 也会启用此模式，仅适用于这对产品。

**使用边界**

- 联网调研会将查询内容或网页摘录发送给外部搜索和模型服务，可能产生费用。请使用公开信息，避免输入内部资料。
- 摘录匹配只说明抓取时的页面包含对应文字。结论、产品差异和建议仍需人工复核，抓取失败时无法判断产品是否具备某项能力。
- 工作台仅供本机使用，请保持监听地址为 `127.0.0.1`。单查询命令行入口可通过 `.venv/bin/python researcher.py --help` 查看参数。

## 离线测试

安装运行依赖后即可执行以下命令，无需密钥或新发起的调研。

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python comparison.py --validate reports/g3/comparison.json
.venv/bin/python reports/g3/verify_minimal.py
```

测试覆盖输入校验、示例阅读、来源摘录匹配、模型错误处理、报告导出和新建调研时的状态清理。页面测试检查导出内容与下载控件，实际浏览器下载需另行验证。也可安装 [开发依赖](requirements-dev.txt) 后运行 `.venv/bin/python -m pytest -q`。

## 项目与来源

竞澜研究（Jinglan Insight）使用 [Streamlit](https://github.com/streamlit/streamlit) 构建本地工作台，研究流程使用 [GPT Researcher](https://github.com/assafelovic/gpt-researcher)、[DDGS](https://github.com/deedy5/ddgs) 和 [OpenAI Python SDK](https://github.com/openai/openai-python)。[运行依赖](requirements.txt)固定直接依赖版本，未完整锁定传递依赖。品牌插图与项目标记见[品牌说明](BRANDING.md)，示例中的第三方资料保留原文链接。
