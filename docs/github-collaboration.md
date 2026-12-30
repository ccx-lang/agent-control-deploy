# GitHub 协作配置

主管、实现者和审核者各用一个 GitHub App 操作仓库。状态标签决定轮到谁，App 的登录名证明是谁开的 PR、给的结论。各角色在自己的会话里运行监听，只通过 GitHub 交接。

| 部分 | 文件 | 负责 |
| --- | --- | --- |
| 角色配置 | [apps.json](../.github/agent-control/apps.json) | 声明三个角色的 GitHub App |
| 查询适配器 | [control.py](../.github/agent-control/control.py) | 把 GitHub 标签、审核和撤回状态转换为事件名 |
| 事件表 | [events.json](../.github/agent-control/events.json) | 把事件名映射到三个角色的流程步骤 |
| 流程 | [lead.md](../.github/agent-control/lead.md)、[implementer.md](../.github/agent-control/implementer.md)、[reviewer.md](../.github/agent-control/reviewer.md) | 写明依赖、行动目标和 Skill 引用 |
| Skill | [github-skills.md](../.github/agent-control/github-skills.md) | 说明处理步骤和对应命令 |
| 操作脚本 | [act.py](../.github/agent-control/act.py) | 用角色的身份核对并执行，拒绝不符合流程的操作 |

App 的创建、权限和私钥见 [GitHub App 配置](github-app-setup.md)。`python3 .github/agent-control/act.py --help` 列出全部操作。

## 选择目标仓库

克隆要协作的 GitHub 仓库，从该检出运行角色命令。脚本从本地 `origin` 得到仓库，读取和推送地址须指向同一个 GitHub `OWNER/REPO`，组织名和仓库名按不区分大小写的方式比较。关联工作树共用同一个 `origin`。脚本在联系 GitHub 前检验地址，并将实际目标写到标准错误。查询远端地址和运行角色命令时，脚本忽略继承的 `GIT_*` 环境变量，包括 Git 钩子设置的 `GIT_DIR`。[Git 远端配置](https://git-scm.com/docs/git-remote)

如果没有可用的 `origin`，先克隆目标仓库，或在正确的本地仓库中设置它的 GitHub 远端地址。支持 `https://github.com/OWNER/REPO.git`、`git@github.com:OWNER/REPO.git` 和 `ssh://git@github.com/OWNER/REPO.git`。使用 `git@github.com-work:` 之类 SSH 主机别名的检出，可改用上述任一地址。旧环境里的 `AGENT_CONTROL_REPO` 可以去掉。如果仍然设置，它须与 `origin` 一致。项目的 `.github/agent-control/apps.json` 保存三个角色各自的 `client_id` 和 `slug`。私钥按 [GitHub App 配置](github-app-setup.md#保存私钥)存放在仓库外。

## 角色

| 角色 | 登录名 | 职责 |
| --- | --- | --- |
| 主管 `lead` | `ccx-agent-lead[bot]` | 写 Issue、放行或退回、处理阻塞、合并 |
| 实现者 `implementer` | `ccx-agent-implementer[bot]` | 领取 Issue、推送分支、开 PR、处理退回 |
| 审核者 `reviewer` | `ccx-agent-reviewer[bot]` | 审核 PR，用 Approve 或 Request changes 给结论 |

GitHub 不能把 Issue 指派给 App，发给 App 的 Review Request 会被忽略，所以分派只看标签。每个角色同时只运行一个会话。

监听只认审核者 App 在本轮 `status:review` 之后、针对当前头提交给出的结论。其他账号的审核不会触发放行，实现者也只收到自己 App 所开 PR 的退回。

## 控制标签

每个 Issue 或 PR 同时最多带一个 `status:` 标签，由 `act.py` 更换。

| 标签 | 对象 | 设置人 | 收到通知的角色 |
| --- | --- | --- | --- |
| `status:ready` | Issue | 主管 | 实现者，可以领取 |
| `status:in-progress` | Issue | 实现者 | 实现者，重启后接着做同一个待办 |
| `status:review` | PR | 实现者 | 审核者；给出结论后通知主管 |
| `status:changes` | PR | 主管 | 实现者 |
| `status:approved` | PR | 主管 | 主管，核对合并条件 |
| `status:blocked` | Issue、PR | 主管或实现者 | 主管 |

标签用错对象或同时带多个时，监听不派发，在 GitHub 改正后恢复。推送新提交或重新加 `status:review` 会开始新一轮审核。

## 撤回工作

主管用 `python3 .github/agent-control/act.py lead cancel N --body-file FILE` 记录原因并关闭 Issue 或 PR。Issue 以 Not planned 关闭。已领取的 Issue 和已退回的 PR 保留 `status:in-progress` 或 `status:changes`，由实现者按 [停止工作](../.github/agent-control/github-skills.md#stop-work) 处理后用 `act.py implementer stop N` 清除状态标签。待领取或已阻塞的事项也可以撤回，脚本会清除它们的状态标签。

在 GitHub 手动以 Not planned 关闭已领取的 Issue，或关闭由实现者 App 创建且带 `status:changes` 的未合并 PR，也会产生同样的待办。实现者确认前，主管可用 `lead cancel` 补写撤回原因。中途上线的实现者可以从保留的标签恢复这条待办。正常完成的 Issue 和已合并的 PR 不产生撤回待办。重新打开 Issue 后可以按流程派发新的工作。

通知送达取决于监控工具。会话忙时，要等当前回合结束才收到撤回通知。在此期间，`act.py implementer open` 和 `act.py implementer submit` 会拒绝处理已关闭的事项。

## 运行监听

监听在已打开的会话中启动，见[在会话中使用角色](github-app-setup.md#在会话中使用角色)。按[本地部署](https://github.com/ccx-lang/agent-control/blob/23208a2/docs/deployment.md#在-codex-会话接收通知)安装框架和通知工具，再运行自己角色的入口 `lead.py`、`implementer.py` 或 `reviewer.py`。

```sh
role=implementer   # lead、implementer 或 reviewer
control=.github/agent-control/$role.py
repo=$(python3 -B - <<'PY'
import sys
sys.path.insert(0, ".github/agent-control")
from github_app import REPO
print(REPO)
PY
)
state="$HOME/.local/state/agent-control/$repo/$role.sqlite3"

agent-control "$control" check --probe --state "$state"

codex-monitor --watch --name "GitHub 协作 $role" -- \
  agent-control "$control" --state "$state"
```

Claude Code 用 Monitor 运行最后一行的 `agent-control` 命令。没有后台监控时，反复运行 `agent-control "$control" wait --timeout 120 --state "$state"`，退出状态 3 表示到时限仍没有通知。一次采集需要数秒，时限不要短于 30 秒，也不要超过会话前台命令的时限，每条命令只运行一次 `wait`。

监听只读 GitHub。会话开始时用 `pending` 查看未完成的待办。收到通知后，从 `step` 定位 `.github/agent-control/` 中的流程步骤，再使用该步骤 `refs` 里的 Skill。用 `agent-control "$control" task ID --state "$state"` 核对任务，`ID` 取通知的 `task`，`message` 的 `issue` 或 `pull` 是 GitHub 事项号。换机器后，新的状态库会从 GitHub 当前状态重建待办。

已有监听升级后继续使用原来的 `--state` 路径。GitHub 仓库名以小写参与任务键和信号路径。

## Webhook 与定时查询

每个角色监听启动时立即查询 GitHub，随后每 60 秒查询一次。需要推送时，按 [可选的 Webhook 配置](github-app-setup.md#可选的-webhook-唤醒) 在本机额外运行 `webhook.py` 和 HTTPS 隧道。接收器验证签名和目标仓库，只更新 `~/.local/state/agent-control/OWNER/REPO/github-webhook.signal`。同一用户的角色监听共用这个文件。

收到信号后，监听短暂等待以合并一批投递，再提前查询。查询开始后到达的信号会唤醒下一次查询。任务始终由查询结果决定，丢失或重复投递由后续查询覆盖。没有本地接收器的机器仍使用定时查询。

## 复用到其他仓库

三个角色的离线用例使用固定的合成仓库和 App 身份，可以原样复用。验证命令见[应用层测试指南](https://github.com/ccx-lang/agent-control/blob/23208a2/docs/application-testing.md#跑通起始项目)。

1. 复制 [.github/labels.json](../.github/labels.json)、[.github/agent-control](../.github/agent-control/) 和本页。
2. 将三个 App 安装到目标仓库，换用其他 App 时修改 `apps.json` 的角色项。确认 `origin` 指向目标仓库，再用[检查配置](github-app-setup.md#检查配置)确认安装和私钥有效。
3. 用主管 App 创建标签。以下命令从当前检出的 `origin` 读取并显示目标，使用主管 App 的安装令牌创建标签。该 App 需要 Issues 写权限。

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(".github/agent-control").resolve()))
from github_app import REPO, environment, verify_checkout

verify_checkout(Path.cwd())
print(f"GitHub repository: {REPO} (lead)", file=sys.stderr, flush=True)
app_environment = environment("lead")
for label in json.loads(Path(".github/labels.json").read_text(encoding="utf-8")):
    subprocess.run(["gh", "label", "create", label["name"], "--repo", REPO, "--force",
                    "--color", label["color"], "--description", label["description"]],
                   env=app_environment, timeout=30, check=True)
PY
```
