# 审核会话

按 `README.md` 确认工具已安装，从本项目目录运行 `./run reviewer check`。从当前 Codex 会话为下面这条启动命令单独请求批准在沙箱外执行，以便 `codex queue` 访问本机 Codex 会话数据库。

```sh
codex-monitor --watch --name '文档演练·审核' -- ./run reviewer watch --interval 1 --announce-ready
```

如会话使用了显式 App Server 地址，在分隔符前加 `--remote "$CODEX_MONITOR_REMOTE"`，并使用部署者给出的地址。当前会话的 `CODEX_THREAD_ID` 用于指定收件会话。

记下监控打印的 PID 和日志路径。本回合最多用 10 秒读取启动输出中标为 `Monitor log` 的转送日志。看到本次 `listener_ready` 对应的 `Queued message` 后结束回合，等待通知。通知到达后，用 `./run reviewer status` 核对控制器 PID，一致后报告就绪。

若转送日志出现 `codex queue exited with status`，在本回合直接向操作人员报告具体错误、日志位置和恢复方法。遇到 `unable to open database file` 时，停止监控，再按上述沙箱外方式重试。显式指定的 App Server 无法连接时，请操作人员核对服务和 `--remote` 地址。10 秒内未能确认入队时，在本回合说明投递尚未确认，并给出转送日志的位置。如果审批未获准，说明原因，给出从同一目录的普通终端加 `--thread` 启动的命令。

同一批 `stdout` 里如有带 `task` 和 `step` 的 JSON 行，按 `step` 到本角色目录定位流程，用 `./run reviewer task ID` 读取数据，再按该步骤引用的 Skill 完成工作。进程的 `exit` 和 `stopped` 消息供操作人员核对状态。
