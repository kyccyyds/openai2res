<p align="center">
  <img src="docs/preview/cover.png" width="100%" alt="openai2res · Responses API ⇄ Chat Completions 本地协议转换代理">
</p>

<p align="center"><strong>让只支持 Chat Completions 的兼容接口，也能顺畅接入 OpenAI Codex。</strong></p>
<p align="center">
  <a href="https://github.com/kyccyyds/openai2res/releases/latest/download/openai2res.zip"><strong>下载源码包 ↓</strong></a>　 · 　
  <a href="#想快速部署把下面这段话发给你的-ai"><strong>AI 快速部署</strong></a>　 · 　
  <a href="#工作原理与工具模式">工具模式</a>　 · 　
  <a href="#快速开始">快速开始</a>　 · 　
  <a href="#配置说明">配置说明</a>　 · 　
  <a href="#项目结构">项目结构</a>　 · 　
  <a href="#许可证">AGPL v3</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9%2B-0284c7?style=flat-square" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/FastAPI-httpx-0f766e?style=flat-square" alt="FastAPI and httpx">
  <img src="https://img.shields.io/badge/Protocol-Responses%20%E2%87%84%20Chat-0f172a?style=flat-square" alt="Responses API to Chat Completions">
  <img src="https://img.shields.io/badge/Local%20Only-127.0.0.1-334155?style=flat-square" alt="Local Only">
  <img src="https://img.shields.io/badge/License-AGPL--3.0--only-0f766e?style=flat-square" alt="AGPL-3.0-only">
</p>

## 想快速部署？把下面这段话发给你的 AI

推荐用 **Codex / Claude Code / Antigravity 等支持本机终端的 AI 助手**。准备好下面三项，就可以展开提示词发给它。

| 准备项 | 你需要做的事 |
| --- | --- |
| **01　运行环境** | 本机已安装 Python 3.9+（Windows 下推荐勾选 `Add Python to PATH`）。 |
| **02　上游接口信息** | 准备好兼容 OpenAI 的 `target_base_url`（不含 `/chat/completions`）与 `target_model`。 |
| **03　API 密钥** | **切勿把密钥发进聊天！** 由 AI 生成 `config.json` 后，你在本机编辑器里手动填入 `api_key`。 |

> [!WARNING]
> **发送前先改第一行的安装目录、上游地址、模型名与端口。** 绝对不要把真实 `api_key`、账号密码或 `~/.codex/auth.json` 内容粘贴到聊天里。
>
> **填写示例**　请将 openai2res 部署到「D:\Tools\openai2res」，上游地址为「https://api.example.com/v1」，目标模型为「your-model-name」，本地端口「8080」，工具模式「emulate」。

<details>
<summary><strong>展开部署提示词</strong>　复制代码框中的完整内容，填好第一行后发给你的 AI</summary>

```text
请将 openai2res 部署到「填写安装目录」，上游地址为「填写 target_base_url」，目标模型为「填写 target_model」，本地端口「8080」，工具模式「emulate」。
项目地址为 https://github.com/kyccyyds/openai2res

先检查第一行。如果有空项、未替换的占位符，或示例值 D:\Tools\openai2res、https://api.example.com/v1、your-model-name，
请先向我确认，确认前不要下载文件、安装依赖或修改 ~/.codex 配置。

1. 检查系统 Python 3.9+、目标目录是否已有旧版部署，以及目标端口是否被占用。
   同时检查 ~/.codex/auth.json 与 ~/.codex/config.toml 是否存在，并提醒我不要在聊天里发送密钥。
2. 区分新装与升级。如果目标目录已有 config.json 或 backups/，先完整保留并单独备份，
   绝不要覆盖我的现有 api_key 或历史备份文件。
3. 阅读最新正式 Release 说明，优先下载 openai2res.zip 并校验 Release 提供的 SHA-256，
   解压到目标目录；也可以按我要求 git clone 上述公开仓库到目标目录。
4. 推荐在目标目录创建 .venv 虚拟环境并安装 requirements.txt（fastapi、uvicorn、httpx）。
   如目标目录尚无 config.json，从 config.example.json 复制一份，写入我确认的 local_port、
   target_base_url、target_model 和 tools_mode，将 api_key 保留为占位符并打开/提示我在本机填写，
   不要要求我在聊天中提供 api_key，也不要在日志或输出中打印密钥内容。
5. 做不修改 ~/.codex 的静态验证：使用 py_compile 检查所有 *.py，验证 config.json 的 JSON 格式
   和必需字段（local_port、target_base_url、api_key、target_model），并确认 api_key 已被我本人替换后再启动。
6. 启动前确认 Codex（codex.exe / Codex Desktop.exe）未在运行。提醒我启动后使用 Ctrl+C 优雅退出
   （切勿直接点关闭按钮），以便程序自动恢复 ~/.codex/auth.json 与 ~/.codex/config.toml。
   在我确认于 Codex 中切换并使用 [model_providers.Mimo] 之前，不要擅自改动其他 provider 配置。
7. 最后汇报：部署目录、版本与来源（Release 校验结果或 Git 提交）、Python/虚拟环境路径、
   配置文件位置、是否发现已有备份、启动命令，以及仍需我手动完成的步骤（如填入 api_key、关闭 Codex 后启动）。
```

</details>

## 工作原理与工具模式

openai2res 在本地监听 `http://127.0.0.1:8080`，提供 `/v1/responses` 与 `/v1/chat/completions` 两个端点：

- 收到 Codex 发来的 **Responses API** 请求后，转换为上游兼容的 **Chat Completions** 格式，并强制替换 `model` 为配置中的 `target_model`。
- 将上游返回的 JSON 或流式响应重新封装为标准的 **Responses API SSE 事件流**（含 `response.created`、`response.output_item.*`、`response.output_text.*`、`response.completed`）。
- 针对 `/v1/chat/completions` 请求，保留原协议并仅替换目标模型后透传（支持流式与非流式）。

![openai2res 四种工具调用模式与安全恢复流程](docs/preview/modes.png)

> [!TIP]
> 在 `emulate` 模式下，代理会自动把请求发往上游时的 `stream` 设为 `false`，等完整文本返回后解析 `<tool_call>` JSON 或 `<function=name><parameter=k>v</parameter></function>` XML 标签，再打包成 Codex 可识别的 `function_call` SSE 事件。

## 快速开始

### 1. 获取源码

- **方式 A（推荐）**：下载 [最新发布包的 openai2res.zip](https://github.com/kyccyyds/openai2res/releases/latest/download/openai2res.zip) 并解压到固定目录（建议核对 Release 页面的 SHA-256）。
- **方式 B（Git）**：

```bash
git clone https://github.com/kyccyyds/openai2res.git
cd openai2res
```

### 2. 配置 `config.json`

复制 `config.example.json` 为 `config.json`，填入你的上游接口信息与密钥：

```json
{
  "local_port": 8080,
  "target_base_url": "https://api.example.com/v1",
  "api_key": "sk-your-api-key-here",
  "target_model": "your-model-name",
  "tools_mode": "emulate",
  "enable_logging": false
}
```

> [!IMPORTANT]
> `config.json`、`backups/` 和 `logs/` 已加入 `.gitignore`。分享项目或打包传播时请只包含 `config.example.json`，切勿泄漏你的真实 `api_key` 或 Codex 备份文件。

### 3. 启动服务

1. **先关闭 Codex**（`codex.exe` / `Codex Desktop.exe`）。
2. Windows 用户可直接双击 `start.bat`；也可在终端手动运行（推荐配合虚拟环境）：

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS / Linux:      source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

3. 看到「配置完成！可以打开 Codex 直接体验啦！」后，再打开 Codex 使用。
4. **退出时请务必在控制台按 `Ctrl+C`**，程序会自动把 `backups/` 中的 `auth.json.bak` 和 `config.toml.bak` 还原回 `~/.codex/`。

## 配置说明

| 字段 | 必填 | 默认值 / 示例 | 说明 |
| --- | --- | --- | --- |
| `local_port` | 是 | `8080` | 本地代理监听端口，绑定在 `127.0.0.1`（仅限本机访问）。 |
| `target_base_url` | 是 | `https://api.example.com/v1` | 目标上游 API 基础地址，**不要包含 `/chat/completions`**。 |
| `api_key` | 是 | `sk-your-api-key-here` | 上游 API 密钥，运行时也会写入本地临时 `~/.codex/auth.json` 并在退出时还原。 |
| `target_model` | 是 | `your-model-name` | 转发给上游时强制替换使用的模型名称。 |
| `tools_mode` | 否 | `emulate` | 工具调用处理策略：`emulate` / `convert` / `pass_through` / `remove`。 |
| `enable_logging` | 否 | `false` | 设为 `true` 时会在 `logs/` 下输出 `DEBUG` 级别调试日志（注意排查后及时关闭，避免日志留存请求内容）。 |

### 关于 `~/.codex/config.toml` 的改动范围

启动时程序会先将原有的 `~/.codex/auth.json` 和 `~/.codex/config.toml` 备份到 `backups/`，随后仅更新 `[model_providers.Mimo]` 段下的 `base_url` 为 `http://127.0.0.1:<local_port>/v1`（若该段不存在则追加），**不会影响其他 provider 的 `base_url`**。

> [!WARNING]
> 请勿直接点击控制台右上角的关闭按钮（`×`）强行关闭窗口，否则可能跳过 `Ctrl+C` 清理逻辑导致 `~/.codex` 配置未能自动还原。如不慎强退，可手动将 `backups/auth.json.bak` 与 `backups/config.toml.bak` 复制回 `~/.codex/`。

## 项目结构

| 文件 | 作用 |
| --- | --- |
| `main.py` | 启动入口：中英双语提示、检测 Codex 运行状态、备份配置、注册退出还原与启动 Uvicorn。 |
| `routes.py` | FastAPI 路由（`POST /v1/responses`、`POST /v1/chat/completions`），上游转发、超时与错误处理。 |
| `converter.py` | 请求转换：将 Responses API 的 `instructions` / `input` / `function_call*` / `tools` 转为 Chat Completions 格式。 |
| `parser.py` | `emulate` 模式的工具调用解析器，支持 `<tool_call>` JSON 与 `<function=...>` XML 两种格式。 |
| `response_converter.py` | 响应转换：将 Chat Completions JSON 封装为标准 Responses API SSE 事件序列。 |
| `codex_manager.py` | 检测 Codex 进程、`~/.codex` 配置备份与恢复、以及仅限定 `[model_providers.Mimo]` 段的 `base_url` 更新。 |
| `config.py` | 配置加载校验与按系统语言自动切换中 / 英提示文案。 |
| `config.example.json` | 脱敏配置模板，复制为 `config.json` 后填写个人密钥即可。 |
| `start.bat` | Windows 一键检测 Python、安装依赖并启动服务的批处理脚本。 |
| `requirements.txt` | Python 依赖清单（`fastapi`、`uvicorn`、`httpx`）。 |

## v1.0.0 开源整理说明

- 修复 `converter.py` 中 `emulate` 模式提示词示例闭合标签笔误（`</think>` → `</tool_call>`），与 `parser.py` 的匹配正则保持一致。
- 修复 `codex_manager.py` 更新 `base_url` 时的全局正则问题，改为仅作用域 `[model_providers.Mimo]` 段内更新或插入。
- 剥离真实配置与备份文件，新增 `config.example.json` 与 `.gitignore`，并统一采用 `AGPL-3.0-only` 开源协议。

## 常见问题

<details>
<summary><strong>启动提示「检测到 Codex 正在运行」怎么办？</strong></summary>

请先完全退出 Codex 客户端（以及任务管理器中残留的 `codex.exe` / `Codex Desktop.exe`），再启动 `openai2res`，避免配置备份与写入冲突。

</details>

<details>
<summary><strong>上游报错「不支持 tools 参数」或工具调用不生效怎么办？</strong></summary>

优先尝试将 `tools_mode` 设为 `emulate`（本版本已修复提示词闭合标签）；如果上游完全支持标准 OpenAI `tools` 结构可改用 `convert`；如果只做纯文本对话可设为 `remove`。排查时可临时将 `enable_logging` 设为 `true` 查看 `logs/` 中的上游响应。

</details>

<details>
<summary><strong>如果直接关闭了窗口，怎么恢复 Codex 配置？</strong></summary>

先关闭 Codex，把项目目录下 `backups/auth.json.bak` 重命名覆盖回 `~/.codex/auth.json`，把 `backups/config.toml.bak` 重命名覆盖回 `~/.codex/config.toml` 即可。

</details>

## 作者与许可证

作者：杨可铭（嘉兴南湖学院）/ Yang Keming (Jiaxing Nanhu University) · `ykm946b@gmail.com`

Copyright © 2026 Yang Keming

openai2res 采用 [GNU Affero 通用公共许可证第 3 版](LICENSE)（`AGPL-3.0-only`）。你可以自用、修改、分发，也可以收费。软件按现状提供，不附带任何担保。具体权利与义务以许可证全文为准。

- **修改后部署为网络服务**时，请按协议要求向交互用户提供对应修改版本的完整源码入口。
- **分发修改版**时，请保留版权与许可声明，注明修改内容和日期，按同一协议许可受覆盖的作品。
- **保护个人凭据**。分发源码或日志前请务必确认不包含真实 `config.json`、`api_key`、`backups/` 或 `logs/`。

<p align="center"><a href="https://github.com/kyccyyds/openai2res/releases/latest">最新发布</a> · <a href="#想快速部署把下面这段话发给你的-ai">AI 快速部署</a> · <a href="#工作原理与工具模式">查看工作原理</a></p>
