# 写作会话

按 `README.md` 安装工具，从本项目目录运行 `./run writer check`，再从当前 Codex 会话启动写作监听。

```sh
codex-monitor --watch --name '文档演练·写作' -- ./run writer watch --interval 1
```

如会话使用了显式 App Server 地址，在分隔符前加 `--remote "$CODEX_MONITOR_REMOTE"`，并使用部署者给出的地址。当前会话的 `CODEX_THREAD_ID` 用于指定收件会话。

记下监控打印的 PID 和日志路径，用 `./run writer status` 确认监听已启动，然后结束当前回合，等通知启动下一回合。处理监控 `stdout` 消息中带 `task` 和 `step` 的 JSON 行。进程的 `exit` 和 `stopped` 消息供操作人员核对状态。按 `step` 到本角色目录找到流程，用 `./run writer task ID` 读取数据，再按该步骤引用的 Skill 完成工作。
