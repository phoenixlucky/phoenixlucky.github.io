---
title: "AI CLI 工具指南：官方命令、SDK 区别与安全使用"
date: "2025-09-12 16:08:20"
updated: "2026-12-16"
published_at: "2025-09-12T08:08:20.857762295Z"
slug: "ai-cli-gong-ju-gai-nian-jie-shao"
permalink: "/archives/ai-cli-gong-ju-gai-nian-jie-shao"
author: "Ethan Wilkins"
categories: ["AI与新技术"]
tags: ["AI", "RAG", "入门"]
excerpt: "按官方注册表与文档核对 Codex CLI、Claude Code、Gemini CLI、llm、aichat 的安装与命令，区分 CLI 与 SDK，并给出 DeepSeek API 的正确调用方式。"
cover: "https://image.baidu.com/search/down?url=https://tvax3.sinaimg.cn//large/0072Vf1pgy1fodqoysytvj31hc0u0qcq.jpg"
cover_file: null
halo_post: "e763ea8a-1d8e-4810-a4dd-6f45c6444559"
halo_head_snapshot: "4e5a22c2-d850-4c3d-87d7-6b01b8266c4d"
halo_base_snapshot: "2f724f34-e8fb-4364-880e-e00c59d4f1f7"
halo_raw_type: "markdown"
restored_by: "base+patch"
in_current_site: false
---
## 一、什么是 AI CLI 工具

AI CLI 工具是在终端里提供人工智能能力的软件。按形态可以分成三类：

1. **通用问答类**：在终端输入提示词，结果输出到标准输出，适合批处理、管道和脚本集成，例如 `llm`、`aichat`。
2. **编程智能体类**：能读项目文件、修改代码、运行测试并请求命令权限，例如 OpenAI Codex CLI、Claude Code、Gemini CLI。它们不只是“生成一段代码”，使用时会接触本地文件和命令执行，应审查权限和改动。
3. **SDK/API 客户端**：在 Python、Node.js 等程序里调用模型 API，本身不是 CLI。例如官方 `openai` 库只是 SDK，不能把它当成终端 AI 工具。

本文命令按 **2026-12-16** 的官方 npm 注册表、PyPI 说明与项目文档核对。AI 工具更新很快，安装前请以链接的官方文档为准；看到旧教程要求安装不存在的包，不要照抄。

## 二、当前可核实的工具与命令

| 工具 | 类型与提供方 | 官方安装方式（示例） | 启动或非交互示例 |
|---|---|---|---|
| **OpenAI Codex CLI** | OpenAI 开源的本地编程智能体 | `npm install -g @openai/codex`；也可用官方独立安装脚本/Homebrew | `codex`；脚本中用 `codex exec "检查这个仓库的测试失败原因"` |
| **Claude Code** | Anthropic 的终端编程智能体 | 官方推荐独立安装器：macOS/Linux `curl -fsSL https://claude.ai/install.sh \| bash`；Windows PowerShell `irm https://claude.ai/install.ps1 \| iex`；Windows 还可用 `winget install Anthropic.ClaudeCode`。官方已将 npm 安装标为弃用 | `claude`；非交互 `claude -p "解释 src/main.py 的入口逻辑"` |
| **Gemini CLI** | Google 开源终端 AI 工具 | `npm install -g @google/gemini-cli`，或临时体验 `npx @google/gemini-cli` | `gemini`；非交互 `gemini -p "解释这段报错"` |
| **llm** | Simon Willison 的开源多模型 CLI 与 Python 库 | `pipx install llm`、`uv tool install llm` 或虚拟环境内 `pip install llm` | `llm -m <模型ID> "生成一个 Markdown 模板"`；模型插件/密钥按官方文档配置 |
| **aichat** | sigoden 的开源 Rust 多模型 CLI，支持 Shell 助手、REPL、RAG 等 | `cargo install aichat`、`brew install aichat`、`scoop install aichat`，或从 GitHub Releases 下载二进制 | `aichat "解释这个 shell 命令"`；也可用管道输入 |

### 容易装错的包名

- **Claude Code**：npm 包是 `@anthropic-ai/claude-code`（提供 `claude` 命令），不是 `@anthropic/claude`（后者在 npm 返回 404）。官方目前推荐独立安装器，npm 方式仍列出但已标记弃用。
- **OpenAI**：npm 的 `openai` 是官方 JavaScript/TypeScript **SDK**，没有可执行 CLI；要编程智能体应安装 `@openai/codex`。Python 的 `openai` 包也首先是 SDK。
- **aichat**：它的官方项目是 Rust 写的 sigoden/aichat，安装方式是 Cargo/Homebrew/Scoop/发行版包管理器或预编译包。PyPI 上同名的 `aichat` 是另一个早期 Python 虚拟助手项目（0.0.5），`pip install aichat` 装到的不是本文这个工具。
- **DeepSeek**：调用其模型不要求安装名为 `deepseek` 的 CLI；官方示例使用 OpenAI 兼容 SDK（见下一节）。不要在脚本里写 `python -m deepseek`，它不是官方用法。

## 三、安装前后如何验证

```bash
node --version          # npm 安装方式需要 Node.js；Claude Code 官方 README 标注 Node.js 18+
npm --version
codex --version
claude --version
gemini --version
llm --version
aichat --version
```

只在已安装对应工具时执行相应版本命令。`command not found` 时先检查包是否安装成功、npm 全局 bin 目录是否在 `PATH`，不要盲目重复执行远程安装脚本。安装第三方 CLI 前应查看许可证、源码、维护状态和隐私政策。

## 四、用 Python SDK 调用 DeepSeek（这不是 CLI）

DeepSeek API 兼容 OpenAI 的 Chat Completions 接口格式。官方文档当前给出的 OpenAI 格式 Base URL 是 `https://api.deepseek.com`，示例模型为 `deepseek-flash`（另有推理模型等，以官方模型与价格页为准）。

```bash
python -m pip install openai
# Linux/macOS：在当前终端会话设置环境变量
export DEEPSEEK_API_KEY="你的密钥"
# Windows PowerShell：
# $env:DEEPSEEK_API_KEY="你的密钥"
```

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com",
)

response = client.chat.completions.create(
    model="deepseek-flash",
    messages=[
        {"role": "system", "content": "你是一个严谨的编程助手。"},
        {"role": "user", "content": "用 Python 写一个快速排序函数，并说明复杂度。"},
    ],
    stream=False,
)
print(response.choices[0].message.content)
```

密钥应放在环境变量或密钥管理器里，不要提交到 Git、写进入口脚本或发到聊天记录。上面是 API 调用示例，不会自动获得其他 CLI 的文件读写或命令执行能力；这些需要自行实现工具调用与权限控制。

## 五、按场景选择

- **想在终端快速提问、管道处理文本、把结果接入脚本**：先看 `llm` 或 `aichat`。它们本身不是完整的编码代理。
- **想在代码仓库中让 AI 阅读、修改、运行测试**：比较 Codex CLI、Claude Code、Gemini CLI。先在小仓库或干净分支试用，确认工具要求的登录/API 计费、命令沙箱和文件权限。
- **想在 Python 程序里接 DeepSeek 或其他模型**：用对应厂商 SDK 或 OpenAI 兼容客户端；这是库调用，不是安装一个“CLI”。
- **需要离线本地模型**：CLI 能否离线取决于模型是否在本地运行；云端 API 类工具即使界面在终端也需要联网。应另选本地推理运行时并评估硬件。

## 六、安全使用建议

1. **最小权限**：编程智能体可以读项目、改代码、运行命令，不要用管理员/root 身份跑未知任务，不要让它读取 SSH 私钥、浏览器配置、生产密钥等无关文件。
2. **先审 diff 再提交**：把生成代码当外部贡献者提交的补丁，执行测试、依赖审计和代码审查；重要系统操作先人工确认。
3. **保护数据**：粘贴日志、代码或文档前确认不会把客户数据、密钥、隐私发送给不允许的服务商；遵守组织的数据合规要求。
4. **警惕间接提示注入**：模型读取的网页、Issue、文档可能包含恶意指令。不要让高权限智能体同时处理不可信输入与敏感凭据。
5. **固定版本与关注更新**：CLI 参数会变化，团队脚本应锁定版本并在更新后重跑测试。

## 七、官方资料

- [OpenAI Codex CLI 源码](https://github.com/openai/codex)
- [Claude Code 源码与安装说明](https://github.com/anthropics/claude-code) 和 [CLI 参考](https://code.claude.com/docs/en/cli-reference)
- [Google Gemini CLI 源码](https://github.com/google-gemini/gemini-cli)
- [llm 官方文档](https://llm.datasette.io/en/stable/)
- [aichat 源码与安装说明](https://github.com/sigoden/aichat)
- [DeepSeek API 官方文档](https://api-docs.deepseek.com/)
