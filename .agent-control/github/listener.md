# 运行监听

在已打开的目标仓库会话里工作。`ROLE` 取角色文档指定的 `lead`、`implementer` 或 `reviewer`。框架、监控工具和角色 App 由部署者配置。[框架与监控工具安装](README.md#准备监控工具) · [App 配置](app-setup.md)

## 确认状态

从目标检出根目录运行 `agent-control apps run github act ROLE state-path`。命令在标准输出给出状态文件，在标准错误显示仓库名 `OWNER/REPO`。已有监听时，沿用原来的 `--state` 路径，包括自定义路径。

用 `agent-control apps run github role ROLE status --state STATE` 查看监听。`running: true` 表示状态锁被占用，`pid` 是控制器进程。沿用当前监听。如果它属于另一个会话，先决定继续用原会话还是交接。`running: false` 时才启动。

## 已打开会话的密钥目录

使用自定义私钥目录时，在会话执行的每条角色命令与监听启动命令上加同一环境变量。下面以实现者为例，将 `KEY_DIR` 和 `STATE` 换成实际绝对路径。其他角色使用自己的 App 和状态库。

```sh
env AGENT_CONTROL_KEYS="KEY_DIR" agent-control apps run github role implementer check --probe --state "STATE"
env AGENT_CONTROL_KEYS="KEY_DIR" agent-control apps run github act implementer inspect N
```

Codex 把 `env AGENT_CONTROL_KEYS="KEY_DIR"` 放在 `codex-monitor` 前。Claude Code 把它放在 Monitor 的控制器命令前。下一条独立工具调用也要带上这个变量。监听已启动时，按下节用原状态库交接并重启，启动时设置的环境才会生效。

## 启动与重启

以下命令中的 `OWNER/REPO`、`ROLE` 和 `STATE` 都用刚核对过的实际值。

- **Codex** 在当前会话里，单独请求批准在沙箱外运行 `codex-monitor --watch --name "GitHub 协作 OWNER/REPO ROLE" -- agent-control apps run github role ROLE watch --state "STATE" --announce-ready`。`codex queue` 需要访问本机 Codex 会话数据库。如果会话权限无法执行该命令，操作人员可从同一检出的普通终端运行它，在 `--` 前加 `--thread` 和目标会话 ID。记录监控工具打印的 PID 和日志路径。
- **Claude Code** 用 Monitor 运行 `agent-control apps run github role ROLE watch --state "STATE"`。在 `/tasks` 查询或停止对应的 Monitor。[Claude Code Monitor](https://code.claude.com/docs/en/sandboxing#commands-that-bash-sandboxing-covers)

启动后用 `status` 核对 `running: true` 和控制器 PID。Codex 会话在当前回合最多用 10 秒检查启动输出中标为 `Monitor log` 的转送日志。看到本次 `listener_ready` 对应的 `Queued message` 后结束回合，等待通知。收到后核对它的 PID 与 `status` 一致，再报告可以接收待办。若转送日志出现 `codex queue exited with status`，在本回合说明具体错误、日志位置和恢复方法。若报 `unable to open database file`，停止该监控，再按上述方式在沙箱外启动，沿用同一状态文件。显式指定的 App Server 无法连接时，核对服务和 `--remote` 地址。10 秒内未能确认入队时，在本回合说明投递尚未确认，并给出转送日志的位置。遇到 `controller is already running` 时核对原监听所属会话。配置排错用 `agent-control apps run github role ROLE check`，需要实际查询时再加 `--probe`。

如果状态库已存在并且监听已停止，先用 `agent-control apps run github role ROLE pending --state "STATE"` 核对未完待办。接续或计划重启时沿用这个状态库，控制器可运行 `agent-control apps run github role ROLE watch --state "STATE" --no-recovery`，避免给原活动任务重复发启动提示。待发通知仍会发送。Codex 继续使用本节的监控启动命令，保留其中的 `--announce-ready`，并在末尾加 `--no-recovery`。希望再次获得恢复提示时，使用默认启动命令。`recovery` 对应原任务 ID。停用或交接时，原会话收到退出通知后保持停止，由接续会话启动。

关闭 Codex 终端窗口后，后台监控和监听可能继续运行。先用监控打印的 `kill -TERM PID` 停止它，再关闭会话。遗失监控 PID 时，从 `status` 返回的控制器 PID 用 `ps -ww -p PID -o ppid=,command=` 找出父进程，核对它确实是同一仓库和角色的 `codex-monitor` 后再停止并接管。如果旧监控在 App Server 关闭后仍在重试投递停止消息，对同一监控 PID 再发一次 `SIGTERM`，确认它退出后用原状态文件重启。

没有后台监控时，运行 `agent-control apps run github role ROLE wait --timeout 120 --state "STATE"`。每条命令只运行一次 `wait`，时限不要短于 30 秒或超过会话前台命令的时限。退出状态 3 表示时限内没有通知。已有监听时，用 `pending` 查看待办，`wait` 会与监听争用同一个状态锁。

## 按 PR 派出审核者

适合按 PR 分配审核工作、需要为不同 PR 选择审核者的仓库。主管在同一个会话、同一个检出中，按[确认状态](#确认状态)和[启动与重启](#启动与重启)运行 `lead` 与 `reviewer` 两个监听。每个角色分别使用自己的 App 和状态库，核对各自的就绪通知和 PID。

主管会话收到审核通知后，核对待办的仓库、PR 编号和当前头提交，将这些信息及审核范围交给一个新会话或子 Agent。让它读[审核者流程](reviewer.md)，在独立工作树中检查，并通过审核者 App 对当前头提交提交结论。临时审核会话直接运行角色命令即可。主管按自身的审核结论待办继续处理放行或退回。

同一 PR 的小范围复核可交回原审核会话。交接时明确新头提交、要复核的提交区间或文件，审核者按本轮头提交给出结论。审核需求持续、由固定会话负责时，可把 `reviewer` 监听放到独立的常驻审核会话，与主管分别接收通知。

## 主管空闲提醒

单仓库默认启用，间隔为 1,800 秒。主管监听分别检查开放的 Issue 和 PR。存在待领取、实现中、待审、待修改或待合并的事项时，仍有工作在推进。只剩受阻或未派发的事项时可以开始空闲计时。观察到新的 Issue 或 PR 活动时重新计时。若更新时间只对应主管 App 自己的留言，继续原有计时。主管开放、退回等改变事项状态的操作，以及其他人的留言，仍算新活动。

每满一个间隔发一条提示，同一空闲期内轮完一遍就暂停。通知的 `step` 指向主管流程，`prompts` 指向 `idle-prompts.md` 中本次的二级标题。用二级标题和正文增删提示，重启监听加载改动。用 `idle.json` 的 `interval_seconds` 修改间隔，设为 `0` 可关闭。升级和重启继续使用原主管状态库，保留计时和已经发过的提示。

一个主管管理多个仓库时，在负责发送提醒的仓库填写完整范围，列表包含该仓库。其余仓库的 `idle.json` 只需设定 `"interval_seconds": 0`。各仓库仍分别运行各自的业务监听。

```json
{
  "interval_seconds": 1800,
  "repositories": ["my-org/main", "my-org/another"]
}
```

负责提醒的主管 App 须能读取范围内每个仓库的 Issue 和 PR。该监听每轮检查所有仓库，任何一个有工作都会暂停整个范围的空闲提醒。查询失败时暂停发空闲提示，持续 600 秒后给主管发一次 `lead.idle_unavailable`。用对应的 `task ID` 查看失败的仓库，具体诊断在负责提醒的监听的标准错误。查询恢复且活动没有变化时，沿用失败前的计时和轮换位置，已经发完的一轮继续保持安静。若发现新活动，开始新一轮计时。
