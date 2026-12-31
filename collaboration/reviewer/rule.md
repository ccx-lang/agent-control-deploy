# 审核会话

按 `README.md` 确认工具已安装，从本项目目录运行 `./run reviewer check`。从当前 Codex 会话为下面这条启动命令单独请求批准在沙箱外执行，以便 `codex queue` 访问本机 Codex 会话数据库。

```sh
codex-monitor --watch --name '文档演练·审核' -- ./run reviewer watch --interval 1 --announce-ready
```

如会话使用了显式 App Server 地址，在分隔符前加 `--remote "$CODEX_MONITOR_REMOTE"`，并使用部署者给出的地址。当前会话的 `CODEX_THREAD_ID` 用于指定收件会话。

记下监控打印的 PID 和日志路径，然后结束当前回合。收到本次监控的 `listener_ready` 通知，用 `./run reviewer status` 核对它的 PID 后再报告就绪。如果审批未获准，说明原因，给出从同一目录的普通终端加 `--thread` 启动的命令。如果转送日志显示 `unable to open database file`，先停止该监控，再按上述沙箱外启动方式重试。

同一批 `stdout` 里如有带 `task` 和 `step` 的 JSON 行，按 `step` 到本角色目录定位流程，用 `./run reviewer task ID` 读取数据，再按该步骤引用的 Skill 完成工作。进程的 `exit` 和 `stopped` 消息供操作人员核对状态。
