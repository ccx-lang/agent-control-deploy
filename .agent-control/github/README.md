# GitHub 协作

安装后，从目标 Git 检出运行配置检查。第一次运行会列出要补的设置。

```sh
agent-control apps run github setup-check
```

各角色分开部署时，改用 `agent-control apps run github setup-check --role implementer`，并将 `implementer` 换成本机角色。三角色共用的 `apps.json` 仍需填完整。[检查配置](app-setup.md#检查配置)

在 `apps.json` 填写自己的三角色 GitHub App 的 slug 和 Client ID，将 App 安装到目标仓库，并放置对应私钥。按[GitHub App 配置](app-setup.md)核对权限和仓库安装范围。私钥和 Webhook 密钥由部署者管理。默认目录为 `~/.config/github-app-priv-key/`，既有部署可以通过 `AGENT_CONTROL_KEYS` 继续使用原目录。

角色流程和 Skill 位于本目录。主管用 `create` 将 Issue 放入队列，用 `ready` 开放下一项。讨论通知使用原有监听，新配置第一次运行时开始跟踪评论。打开目标仓库的 Agent 会话，按[运行监听](listener.md)启动自己的角色。计划接续旧会话时，沿用同一状态文件。

## 安装后的版本管理

提交 `.agent-control/github/` 内的角色流程、Skill、离线用例、标签、事件表、`stalls.json`、`apps.json` 和 `.installed.json`。安装记录用于合并模板更新，`apps.json` 只保存 App 的 slug 和 Client ID。

分支检出、状态库和会话本地规则留在本机。可把下面的条目加到项目的 `.gitignore`。

```gitignore
.agent-control-worktrees/
*.sqlite3
*.sqlite3-wal
*.sqlite3-shm
/.claude/settings.local.json
/.codex/rules/agent-control.local.rules
```

私钥和 Webhook 密钥保存在仓库外。按 [已打开会话的密钥目录](listener.md#已打开会话的密钥目录)设置运行环境。

## 安装及权限检查

按三个角色需要的权限创建 App。三个 App 的 slug 和 Client ID 填入同一个 `apps.json`，各运行账号只持有所需角色的私钥。按[创建仓库标签](app-setup.md#创建仓库标签)配置标签。配置检查后，可运行离线验收和预览实际查询，将 `implementer` 换成实际角色。

```sh
agent-control apps run github test
agent-control apps run github act implementer state-path
agent-control apps run github role implementer check --probe
```

默认保留会话审批。若需要为状态检查减少确认，可参考同目录的 `codex-example.rules` 和 `claude-code-example.json`。用 `uv tool dir` 找到工具目录，在规则中写明安装解释器的绝对路径并指定一个角色。解释器使用 `-I` 以限制来自当前目录与 Python 环境变量的模块加载。该工具环境和依赖可执行文件应放在会话不可写的位置。项目不应默认启用放行规则。

[正文](github-skills.md#正文文件)和 `--comments` 指定的行内意见会发到 GitHub。即使已隔离代码，检出内的敏感文件或标准输入仍可能泄露。对发布、Git 写入、文件参数和外部查询保留审批。Webhook 密钥只用来接受和验证 GitHub 的唤醒信号，由部署者指定。

## 选择目标仓库

从目标检出根目录运行。Git 的 `origin` 读取和推送地址要指向同一个 GitHub 仓库。支持 `https://github.com/OWNER/REPO.git` 及 GitHub 的标准 SSH 地址。

## 在放行后运行完整 CI

项目可以启用 `drafts.json`，让 PR 在审核和修订期间保持草稿。默认沿用直接打开 PR 的方式。配置 GitHub Actions、目标分支必需检查和超时见[草稿放行](app-setup.md#草稿放行)。

## 准备监控工具

Codex 会话需要公开的 [codex-monitor](https://github.com/ccx-lang/codex-monitor) 和支持队列投递的 Codex CLI。按该工具的指南安装，并确认 `codex-monitor --help` 可用。Claude Code 可用原生 Monitor。也可按[监听指南](listener.md)前台等待。

## 从旧配置迁移

1. 记下原监听的角色、状态库绝对路径和启动所在的会话，用原命令的 `pending` 核对未完成待办。Codex 部署同时核对原监控的转送日志。若在新会话接手，把未完成待办交给新会话。
2. 升级工具包，运行 `agent-control apps list` 确认应用版本。首次切换时从目标检出根目录运行 `agent-control apps install github`，把旧配置中实际改过的流程、Skill、事件表、App 身份及标签合并到安装目录。保留步骤编号、标题及引用文件名。若现有安装目录是符号链接，先移到本机备份位置，再用安装命令生成普通文件和 `.installed.json`。已经有安装记录的项目用 `agent-control apps update github` 更新。
3. 沿用原私钥与 Webhook 密钥，按[密钥目录说明](listener.md#已打开会话的密钥目录)设置环境。运行 `agent-control apps run github setup-check --role ROLE`，用实际角色替换 `ROLE`。已有 Webhook 接收器按[可选的 Webhook 唤醒](app-setup.md#可选的-webhook-唤醒)换成安装版命令，沿用原密钥、端口和转送地址。
4. 按[启动与重启](listener.md#启动与重启)停止原监听，确认 `agent-control apps run github role ROLE status --state STATE` 返回 `running: false`。用安装版 `watch --state STATE --no-recovery` 接续，`STATE` 使用原状态库的绝对路径。原待办和查询进度留在状态库，待发通知照常投递，已通知的待办跳过启动恢复提示。核对就绪状态和 `pending` 后，再整理已备份的旧配置。

## 使用内容过滤器的仓库

安装版推送使用独立的 Git 配置，并跳过检出的钩子。它不会运行 Git LFS 上传或项目的内容过滤器。使用这些工具的仓库请由维护者按照仓库已有的推送流程处理。文件时间刷新后，隔离检查可能把经过过滤的文件报告为未提交的修改。
