# 双会话文档审核

写作和审核会话在同一个项目目录里工作，共享 `work/` 中的文档，各用一个监听和独立的状态库。演练使用本地合成数据。需要 macOS 或 Linux、Git、Python 3.9+、uv，以及已登录且支持 `codex queue --resume` 的 Codex CLI。

## 安装工具

可以先运行下面的命令，也可以由写作会话读到本节后安装。

```sh
uv tool install git+https://github.com/ccx-lang/agent-control
agent-control --version
```

使用支持 `watch --announce-ready` 的版本。已安装较旧版本时，运行以下命令更新并核对版本。

```sh
uv tool install --upgrade git+https://github.com/ccx-lang/agent-control
agent-control --version
```

使用独立工具目录时，场景的 `./run` 会使用 `UV_TOOL_BIN_DIR` 下的 `agent-control`。如果 `codex-monitor` 不在当前的 `PATH`，执行 `export PATH="$(uv tool dir --bin):$PATH"`。

进入本检出的 `collaboration/` 安装 `codex-monitor`。已安装时可直接查看它的用法。

```sh
mkdir -p state
git clone https://github.com/ccx-lang/codex-monitor.git state/codex-monitor-src
install -m 755 state/codex-monitor-src/codex-monitor "$(uv tool dir --bin)/codex-monitor"
codex-monitor --help
```

## 在两个终端打开 Codex

从部署仓库根目录，在第一个终端启动写作会话。写作会话收到启动通知并报告就绪后，在第二个终端从同一仓库根目录执行同一条命令，启动审核会话。

```sh
codex -C collaboration --sandbox workspace-write --ask-for-approval on-request
```

给每个新会话发一句对应的开场白。

- 给写作会话发送 `请阅读 README.md 和 writer/rule.md，开始担任写作角色。`
- 给审核会话发送 `请阅读 README.md 和 reviewer/rule.md，开始担任审核角色。`

Codex 可能询问是否信任项目目录，请按自己的配置确认。会话执行以下操作时可能请求审批，具体以终端显示的命令和路径为准。

| 操作 | 需要的访问 |
| --- | --- |
| 安装框架和监控工具 | 访问 GitHub，构建依赖可能访问 PyPI。uv 需要写入工具、缓存和可执行文件目录。已在终端安装时，会话通过 `PATH` 运行工具。 |
| 启动和停止监听 | 会话会单独申请在沙箱外运行监控命令。`codex queue` 需要访问本机 Codex 会话数据库，即使控制器可以在工作区沙箱内写自己的数据库。在审批窗口核对仓库、角色和命令。 |
| 保存文档、事件和状态 | 在 `collaboration/work/` 和 `collaboration/state/` 写文件，每个角色在 `state/` 写自己的 SQLite 数据库。如果用 `AGENT_CONTROL_SCENARIO_STATE` 指定工作区外的状态目录，会话还需要该目录的写权限。 |

相同的选项也可以在 Codex 的 `/permissions` 中查看。[Codex 沙盒与审批](https://learn.chatgpt.com/docs/sandboxing)

## 提交起始事件

两个会话各收到自己的 `listener_ready` 通知并报告就绪后，从本检出的 `collaboration/` 在另一个终端执行下列命令。使用独立的工具目录时，这个终端也沿用同一个 `UV_TOOL_BIN_DIR`。

```sh
./run writer status
./run reviewer status
./run writer emit --event-file events/start.json
```

写作会话起草并送审。首份请求会重复发送一次，第二次应返回 `duplicate: true`。审核会话读初稿后给出具体修改意见，再验证修订稿。过程中写作会话会用同一个状态库重启一次监听。验收结束时，`./run writer pending` 和 `./run reviewer pending` 均应返回空数组。

关闭终端窗口后，后台监控和控制器可能仍在运行。先按监控启动时打印的 `kill -TERM PID` 停止各自监控，确认进程退出，再退出会话或关闭独立的 App Server。遗失监控 PID 时，用相应角色的 `status` 找到控制器 PID，再用 `ps -ww -p PID -o ppid=,command=` 核对其父进程。如果 App Server 已关闭且监控仍在重试投递停止消息，对同一个监控 PID 再发一次 `SIGTERM` 并确认已退出。

状态默认保存在 `state/`。需要保留多轮时，可以在启动会话和发送事件前设置同一个 `AGENT_CONTROL_SCENARIO_STATE` 目录。重启时继续使用原目录。

### 完整重启 Codex

如果要由操作人员安排完整重启，在启动写作会话前设置 `REHEARSAL_OPERATOR_RESTART=1`。初稿写完后，写作会话会停止自己的监控并结束当前回合。操作人员确认原写作待办仍在，再停止审核监控并确认两边的监控已退出。用同一份会话存储重启 App Server，恢复原来的两个会话，再从原项目目录启动两个角色的监控，分别沿用原状态库。

从操作人员的终端启动监控时，为每个角色传入对应会话的 `--thread`。如果使用了显式 App Server 地址，同时传入相同的 `--remote`。控制器用 `watch --announce-ready` 启动，写作会话核对就绪通知后，收到原任务的恢复通知即继续处理。业务交接由原会话完成。

## 离线检查

从本目录运行两个角色的协议用例。

```sh
./run writer test
./run reviewer test
```

用例核对重复请求、独立的审核业务键，以及修订任务和原写作任务分别由对应事件完成。
