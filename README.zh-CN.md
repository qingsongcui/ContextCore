# Senrelay · 续境 (ContextCore)

macOS 原生桌面 App、浏览器工作台与本机常驻服务，让多个 AI 编程助手围绕同一项目沉淀带来源记忆、一句话跨助手接力对话，并在一处统管模型服务商、MCP、Skills 与使用规则。

[English](README.md) · [中文](README.zh-CN.md) · [产品官网](https://senrelay.com/zh/) · [宿主配置路径](https://senrelay.com/zh/hosts.html) · [跨 Agent 接力流程](https://senrelay.com/zh/relay-workflow.html) · [使用指南](https://senrelay.com/zh/guide.html) · [五方横评与选型](https://senrelay.com/zh/compare.html) · [Claude Code 记忆指南](https://senrelay.com/zh/claude-code-memory.html) · [MCP JSON 与 TOML 配置指南](https://senrelay.com/zh/mcp-json-vs-toml-config-guide.html) · [下载公开测试版 (`v1.0.0-beta.9`)](https://github.com/qingsongcui/ContextCore/releases/tag/v1.0.0-beta.9)

> **100% 免费开源（`$0`，[MIT 协议](LICENSE)）· 无需注册账号 · 仅限 macOS 14.0+ Apple Silicon (`arm64`) 本机运行**
>
> **名称消歧**：**Senrelay（续境）**（仓库 `qingsongcui/ContextCore`）是面向 Apple Silicon macOS 的免费开源本地工作台，与第三方云服务 `context-core.dev`、PyPI 包 `pip install contextcore` 及硬件汽车继电器（relay）无关。

## 42 秒发布短片（《Turn 85》）

https://github.com/user-attachments/assets/c5c3e97b-0226-43bb-bff7-3eeed605c0bd

[在产品官网观看](https://senrelay.com/zh/#launch-film) · [下载 1080p 中文 MP4](https://github.com/qingsongcui/ContextCore/releases/download/v1.0.0-beta.2/senrelay-keynote-zh.mp4) · [中文字幕 (.srt)](https://github.com/qingsongcui/ContextCore/releases/download/v1.0.0-beta.2/senrelay-keynote-zh.srt) · [英文配音版 MP4](https://github.com/qingsongcui/ContextCore/releases/download/v1.0.0-beta.2/senrelay-keynote-en.mp4)

## 产品与核心范围

主产品位于 `app/`。[公开产品规范](docs/SPECIFICATION.md) 汇总核心产品边界与设计约束。

- **原生桌面 App + 浏览器工作台 + 独立 macOS 后台**：采用原生 AppKit / WKWebView 桌面壳与 React/Vite 工作台，后端由 FastAPI + SQLite 在本机环回地址常驻运行；关闭窗口或网页不会停止后台采集服务。
- **六大主力上下文宿主适配**：Codex（Desktop 与 CLI）、Oh My Pi（OMP）、Cursor、Antigravity、Claude Code、OpenCode。按宿主与具体界面分别核验能力（Codex Desktop ≠ Codex CLI，Cursor IDE ≠ Cursor CLI，Antigravity Desktop ≠ agy，OMP ≠ Pi / OpenCode），详见 [docs/support-matrix.md](docs/support-matrix.md)。配置文件写入成功不等于运行中的宿主进程已加载，本地连通性测速也不等同于真实模型推理调用。
- **对话内跨 Agent 无缝接力**：切换到任意新 Agent 输入 `/contextcore`（或说“接着做” / “接力” / “continue” / “relay”），不调用后台模型写交接卡，而是列出近期跨宿主对话短简介候选（含序号、来源 Agent、所属项目或未关联标记、`title` 与 `brief_summary`、原生会话 ID、工作目录与 Git 分支/提交，确保同一仓库下不同 Git worktree 与同标题独立会话不会被合并猜错）。**仅回复候选序号**（或原生/内部会话 ID）时返回受限上下文与 `transcript_paging`（`must_not_execute=true`）；若未一次性带全消息，接棒 Agent 会按分页顺序调用 `read_conversation_messages`（如每页 `limit=30`，或 `GET /api/conversations/<id>/messages`）读完全文并在当前上下文中直接压缩全量对话、汇报前序进展并停下等待下一句指令。**选择序号的同时附带具体任务指令**时（除非匹配任务处于 `discussion_only` 状态），结合完整上下文直接开始续做。生命周期 Hook 保持静默上报，绝不向对话强行注入未请求的上下文。
- **双层记忆体系与版本治理**：结合长期可治理记忆（`contents` 六大分类：使用习惯、项目背景、决定与约束、任务与进度、踩坑经验、参考资料，附简短 `💡` 回执、📌 核心规则置顶、`AGENTS.md` 规则手册预览、明确改口替代、过时归档 `outdated`、冲突进「待确认」裁决以及诚实 `saved`/`provided`/`cited` 回执）与短期任务态（`working_tasks`，记录当前目标、已完成步、失败尝试、临时限制与 `discussion_only` 防误改代码门禁，通过 `bootstrap_working_memory`、`upsert_working_task` 与带原文引用的 `promote_task_lesson` 维护）。支持历史版本回滚与聊天/记忆独立永久删除。
- **多宿主配置一处统管**：常驻顶栏秒切宿主，支持「一键接入续境」、服务商预设填入与端点测速、模型与账号绑定、第三方 MCP、Skills、系统提示词、项目配置组合、多模路由与本机已有配置导入导出。配置切换自动留存原件快照并支持随时回滚，检测到外部手动修改冲突时自动弹出差异（Diff）核对。
- **本机词法检索与可选增强检索**：工作台顶栏提供跨项目全文词法检索，默认毫秒级本地响应；设置页「高级」折叠区内提供可选本地向量语义检索与带来源关系图谱（默认关闭，搜索绝不自动联网下载模型或安装依赖）。
- **数据备份与范围边界**：支持通过设置页按钮或 `contextcore backup` 创建 SQLite 在线一致性快照（`0600` 权限保存在 `<data_dir>/backups/`）；自动云同步、Skill 生成工坊与主动打扰式洞察不在产品范围内。

## 桌面 App、定价与不适用场景

原生 macOS App 内置独立 Python 运行环境、后端服务（`1.0.0b9`）与前端工作台资源，构建与校验流程见 [桌面指南](app/macos/README.md)。当前公开测试包（`v1.0.0-beta.9`）面向 **macOS 14.0+ Apple Silicon（`arm64`）**，采用 ad-hoc 签名（`Senrelay-macOS.zip` 仅含 `Senrelay.app` 本体）。

- **定价与许可**：**完全免费（`$0`，[MIT 开源协议](LICENSE)）**，无付费订阅、无功能锁、无需注册账号、零云端遥测；模型调用密钥均由用户自行配置并隔离保存在 macOS 系统钥匙串。
- **什么情况下不适合使用（When NOT to use）**：
  1. 你使用 **Windows、Linux 或 Intel（`x86_64`）Mac**：当前仅支持 **macOS 14.0+ Apple Silicon（`arm64`）**。
  2. 你强需求 **跨设备云端同步、团队云托管共享记忆或远程网页访问**：本系统严格绑定本机回环地址 `127.0.0.1:8420`（开发态 `18420`），无任何云后台。
  3. 你需要支持六个上下文宿主以外的工具：这些工具不在当前支持范围内。
  4. 你要求 **完全免终端指令的双击零弹窗安装**：公开测试版采用 ad-hoc 签名、暂未执行 Apple 公证，首次安装后需执行一次 `xattr -cr /Applications/Senrelay.app`。

### 下载 ZIP 安装 Beta.9

1. 从 [`v1.0.0-beta.9` 发布页](https://github.com/qingsongcui/ContextCore/releases/tag/v1.0.0-beta.9) 下载并解压 `Senrelay-macOS.zip`（可选执行 `shasum -a 256 -c SHA256SUMS` 核对完整性），将 `Senrelay.app` 移入 `/Applications`。
2. 打开 macOS「终端」App，整行复制执行下面这条命令（无需 `sudo` 密码）：

   ```bash
   xattr -cr /Applications/Senrelay.app
   ```

   **为什么只需这一条、它做了什么？** 公开测试版采用 ad-hoc 签名、尚未做 Apple 公证，浏览器下载后 macOS 会给应用加上隔离标记（`com.apple.quarantine`），直接双击会提示「无法验证开发者」或「应用已损坏」。`xattr -cr` 只清除 `Senrelay.app` 自身上的隔离扩展属性——**不会**全局关闭 Gatekeeper，**不需要** `sudo`，且每次安装只需执行一次。不想用终端？直接双击 `Senrelay.app` 关闭提示后，到「系统设置 → 隐私与安全性 → 仍要打开」放行即可。源码检出目录亦提供 `app/macos/install-macos.sh`。

> **包名防误装提示**：本机 `contextcore` CLI 随 `Senrelay.app` 及本开源仓库（`qingsongcui/ContextCore`）内置分发。**请勿执行 `pip install contextcore`**——PyPI 上的同名 `contextcore` 包属于无关第三方项目。

Developer ID 签名与 Apple 公证、全新 Mac 物理设备验收及跨版本升级验收仍作为公开前置条件保留说明，详见 [发布就绪清单](docs/release-readiness.md)。

### Claude Code 插件（可选）

不想让 App 改写 `~/.claude.json`、`~/.claude/settings.json` 和 `~/.claude/skills` 的 Claude Code 用户，可以改用插件接入：

```text
/plugin marketplace add qingsongcui/ContextCore
/plugin install senrelay@senrelay
```

然后在 App 里为 Claude Code 点 **连接**。检测到插件已启用时，App 只写本机凭据（`~/.contextcore/credentials/claude-code.token`，权限 0600），不改 Claude Code 的配置文件；MCP 工具、`/senrelay:contextcore` 接力技能和生命周期 hooks 都由插件提供。插件感知的连接需要 `v1.0.0-beta.8` 及以后的 App 或 `main` 源码构建。若 Claude Code 之前已通过配置文件接入，请先在 App 中断开。

## 日常使用流程

### 导航与布局结构

- **左侧主导航（精简三项 + 条件分歧项）**：
  - **项目工作台**（`projects`）：顶栏全局检索，以及单个项目的 `概览`、`聊天`、`记忆`（含任务进度与 📌 置顶规则）、`资料` 四个工作区标签。
  - **Agent 管理**（`agents`）：选择助手后添加服务商，或预览并选用宿主原生配置。可切换模型、管理共享资源、撤销更改和恢复续境配置备份。
  - **用量与性能**（`usage`）：查看所选时段的用量和估算费用，展开一条请求即可核对每次尝试的服务商、失败原因和耗时。账号额度按来源单独刷新。
  - **待确认**（`conflicts`，按需出现）：仅当存在记忆分歧时在主导航显示数量徽标，平时隐藏不打扰。
- **侧栏底部控制区**：展示本机服务实时连接状态，提供 **设置**（`settings`，内含外观、语言、开机自启、本地数据库备份、可选增强检索设置及内嵌 **变更记录** 查看）、中英双语切换（`中 / EN`）与明暗主题切换。

### 1. 创建与组织项目

项目代表具体的工作主题。新建项目时可以关联一个或多个本地代码仓库目录，也可以**完全不绑定目录**（纯主题项目）；同时支持项目重命名、合并、拆分与可检索归档，或从历史导入会话中自动还原项目。

### 2. 沉淀记忆、资料与来源追溯

- **伴生自动沉淀 + 双层任务记忆**：对话中由伴生组件自动提取带原文引用的长期记忆（`contents`，附 `💡` 简短回执）并维护短期任务态（`working_tasks`，通过 `bootstrap_working_memory`、`upsert_working_task` 与带引文的 `promote_task_lesson` 记录进展、失败尝试、临时限制与 `discussion_only` 防误改门禁）；工作台内可直接新建笔记或导入文档（支持 `MD`、`TXT`、`JSON`、`PDF`、`DOCX`、`DOC`）。
- **六大分类与分层治理**：涵盖 **使用习惯、项目背景、决定与约束、任务与进度、踩坑经验、参考资料** 六类记忆，支持将核心约束一键 📌 置顶、将过时规则归档为 `outdated`、去重整理以及预览导出 `AGENTS.md` 规则手册。
- **独立永久删除**：每条记忆均可溯源至原始对话轮次或关联文档并支持历史版本回滚；删除原始对话绝不级联删除已沉淀记忆，删除记忆也绝不影响原始对话记录。

### 3. 跨 Agent 对话接力

当某个 Agent 额度耗尽、上下文窗口写满，或需要换用更擅长当前任务的助手时，无需在工作台手动填表，直接在目标 Agent 对话框内完成接力：

1. 在新打开的目标 Agent（支持 Claude Code、Codex、Cursor、Antigravity、OMP、OpenCode）中输入 `/contextcore`，或直接说“接着做” / “接力” / “continue” / “relay”。
2. 系统不调用后台模型写交接卡，而是列出近期跨宿主对话短简介候选清单（包含序号、来源 Agent、所属项目或未关联标记、`title` 与 `brief_summary`、原生会话 ID、工作目录与 Git 分支/提交，确保同仓库下多 worktree 与同标题独立会话区分展示）。
3. 按需选择续做节奏：
   - **只回复序号**（或直接指定原生/内部会话 ID）：目标 Agent 仅加载受限上下文与 `transcript_paging`（`must_not_execute=true`）；存在未附带消息时顺序分页调用 `read_conversation_messages`（`offset=0`、`limit=30` 或 `/api/conversations/<id>/messages`）读完全文并在当前上下文中直接压缩整场对话，汇报目标、已完成进度、关键约束与停下位置，等待你的下一句指令；
   - **回复序号并附带具体任务**（如 `选 1，把剩余的接口边界测试补齐`）：目标 Agent 加载上下文后结合你的明确指令直接继续执行（若对应 `working_tasks` 处于 `discussion_only` 则仍保持讨论态）。

### 4. Agent 管理

- **常驻顶栏宿主切换与「一键接入续境」**：在 `Agent 管理` 顶栏一键切换主力宿主与扩展工具；点击「一键接入续境」即可自动配齐历史会话路径授权、MCP 服务、`/contextcore` 斜杠命令技能与静默生命周期 Hook。
- **一键切换与安全快照保护**：内置常用供应商只读预设模板与端点延迟测速；API Key 独立存入 macOS 系统钥匙串。启用服务商、切换 MCP / Skills / 提示词默认自动留存原件快照并校验回读，若检测到宿主配置文件被外部手动修改则自动弹出 Diff 差异确认框防止误覆盖，且支持随时一键回滚。
- **多宿主同步与多模路由**：支持勾选多个目标宿主批量同步共享 MCP、Skills 与提示词（冲突宿主逐项弹出差异核对）；支持为单个助手切换官方直连、本机代理转发（含优先级故障回退链）或模型聚合模式。
- **技能安装边界**：默认采用独立文件副本（`copy`），高级选项支持受管单文件版本软链（`symlink`）；安装技能绝不自动执行其内部脚本，通用配置目录软链保持安全拦截。
- **权限独立确认**：读取聊天历史记录、修改宿主配置文件、下载可选本地语义模型三类权限各自独立确认，绝不捆绑授权。

## 常见场景问答（FAQ）

- **如何在 Claude Code、Cursor、Codex、Antigravity 之间无缝接力对话，而不用反复复制粘贴背景？**
  在 `Agent 管理` 中为各宿主执行一次「一键接入续境」后，切换到任意新助手只需输入 `/contextcore`（或说“接力” / “接着做” / `continue`），即可列出包含目录与 Git worktree/分支标识的近期跨宿主短简介候选。仅回复序号（或原生会话 ID）会通过 `read_conversation_messages` 顺序读完并压缩完整上下文后待命（`must_not_execute=true`），绝不擅自改代码；回复序号并附带具体任务指令则直接续做。
- **跨多个 AI 助手同步 MCP、Skills 与规则时，如何防止覆盖我手改过的本地配置？**
  每次配置写入均记录受管条目哈希并自动留存快照备份。一旦检测到目标宿主的配置文件被外部手动修改，系统会自动拦截静默写入并弹出 Diff 差异对比框，由你确认或随时一键回滚。
- **聊天记录、项目记忆和 API Key 存在哪里？会不会上传云端？**
  全部会话、全文检索索引与带来源版本化记忆均以 `0600` 权限保存在本机 SQLite 数据库中，后台严格仅监听环回地址 `127.0.0.1`，并支持通过 `contextcore backup` 创建在线热备快照；API Key 独立保存在 macOS 系统钥匙串中，导出配置时默认剔除敏感凭据。
- **续境（Senrelay / ContextCore）与单纯的模型配置切换器或云端记忆插件有什么区别？**
  单纯的配置切换器不管项目上下文，而云端记忆插件需要将对话上传第三方服务器。续境在同一套 macOS 本机服务中打通了「跨 Agent 会话接力 + 原话可溯源的伴生项目记忆 + 带快照保护的多宿主模型 / MCP / Skills 统管」。

## 本机开发快速开始

推荐 **Python 3.12**（最低 3.11，需 SQLite `blobopen` 支持）与 **Node 24 LTS**（`>=24.15.0`；支持引擎 `^22.22.2 || ^24.15.0 || >=26`）。**以下命令全部从仓库根目录执行**，使用独立数据目录调试，不会读取个人日常历史或改动正式服务：

```bash
python3.12 -m venv app/backend/.venv
app/backend/.venv/bin/python -m pip install -e 'app/backend[test]'
app/backend/.venv/bin/contextcore serve --host 127.0.0.1 --port 18420 --data-dir "$HOME/.contextcore/dev-data" --no-static
```

另开终端，从仓库根目录启动隔离前端开发服（端口 `15173` 自动代理至 `18420`）：

```bash
npm --prefix app/frontend ci --ignore-scripts
npm --prefix app/frontend run dev:isolated
```

### 构建并托管完整工作台

先在开发后台终端按 `Ctrl+C` 停止使用同一数据目录的进程，再执行：

```bash
npm --prefix app/frontend run build
app/backend/.venv/bin/contextcore serve --host 127.0.0.1 --port 18420 --data-dir "$HOME/.contextcore/dev-data" --frontend-dir app/frontend/dist-staging
```

在浏览器打开 `http://127.0.0.1:18420`。源码默认静态目录发现固定指向 `app/frontend/dist-staging`（不会回退旧 `dist`）；`--no-static` 仅暴露 API 与 MCP。发布包准备与停机激活流程详见 [应用运维指南](app/README.md)。

## 服务控制与配置

```bash
app/backend/.venv/bin/contextcore status --json --data-dir "$HOME/.contextcore/dev-data"
app/backend/.venv/bin/contextcore backup --data-dir "$HOME/.contextcore/dev-data"
app/backend/.venv/bin/contextcore stop --data-dir "$HOME/.contextcore/dev-data"
app/backend/.venv/bin/contextcore generate-plist --data-dir "$HOME/.contextcore/dev-data"
```

`./app/scripts/contextcore-service` 支持同等 CLI 子命令及 `prepare-release` / `activate-release`。`generate-plist` 仅输出模板，`install` / `uninstall` 才会改动 macOS LaunchAgent。后端**不会自动加载 `.env`**（详见 [.env.example](.env.example)）；浏览器会话使用进程内存中的高熵随机 Session ID，无需配置额外签名密钥。

## 验证门禁与已知边界

[Beta.9 验证记录](docs/release-readiness.md#beta9-verification)标明当前源码版本与本地测试计数；[Beta.8 验证记录](docs/release-readiness.md#beta8-verification)保留上一版在维护者 Mac 上原地升级的验收记录，[Beta.4 验证记录](docs/release-readiness.md#beta4-verification)保留更早一版的测试数。[公开证据摘要](docs/evidence.md)记录历史宿主验收及各项检查的适用范围。


## 安全

服务严格仅绑定环回地址（`127.0.0.1`），请勿通过局域网、公网端口、反向代理或隧道暴露。网页写操作强制校验会话绑定 CSRF 与同源策略；Agent MCP/Hook 与本机模型路由使用各自独立的授权凭据。原始对话记录按设计原样保留，审计日志与配置导出默认剔除托管密钥；应用层永久删除不等同于底层法证磁盘擦除。详见 [安全策略](SECURITY.md)。

## 许可证

[MIT](LICENSE)
