# 演练仓库协作

按 [GitHub 协作配置](docs/github-collaboration.md)使用 `.agent-control/github/` 的角色流程启动监听。收到通知时按流程步骤和 Skill 处理，使用 `agent-control apps run github act` 以分配的 GitHub App 身份操作本仓库。主管核对审核通过后合并 PR。

## 合作模式

维护者确定方向并裁决分歧。主管安排任务、派审核者、放行和合并，自己只改 Markdown 文档。实现者完成任务并提交 PR，不放行，不合并。审核者只给出审核结论，不改代码。

以下条件全部满足时，主管直接合并，不等维护者确认：审核者对当前头提交的结论为通过，放行后的 `Full check` 通过，评论线程全部解决，没有等待维护者裁决的分歧。改动协作规则和不兼容的 PR 也一样，合并后向维护者说明改了什么。扩大主管权限的改动，须先取得维护者同意。

## 推送与 PR

标题用 `type(scope): Summary`，英文，不超过 72 个字符。正文写出完整的验证命令，审核者可以直接重跑。角色配置的离线用例用 `agent-control apps run github --preview test`。CI 失败时，用 `gh run view RUN_ID --log-failed` 查看失败步骤，在原分支增加提交修正，再重新送审。

## 演练 CCX 的协作规则

本仓库正在演练 CCX 的协作流程，角色规则见 [CCX 的协作规则](.agent-control/github/ccx-rules.md)。本仓库没有 CCX 的编译器、性能门禁和发布流程，处理时按下表替换，其余照规则执行。

| 规则中的内容 | 在本仓库 |
| --- | --- |
| `make quality`、`make check-macos`、`tools/local_quality.py`、`tools/check_markdown.py` | `sh -n run` 和 Issue 指定的检查 |
| `make performance` 和性能记录、变更片段、自举、变异检查和跨平台验证 | 不适用，跳过 |
| Change record | `Light check` |
| 完整 CI | 放行后运行的 `Full check` |
| `.github/ISSUE_TEMPLATE/task.md` | 正文依次写问题、交付和验收 |
| `type:`、`scope:` 标签 | 不适用，不加 |
| `https://github.com/ccx-lang/ccx/blob/main/` | `https://github.com/ccx-lang/agent-control-deploy/blob/main/` |
| `docs/plans/` 和 `docs/design/` 中的文档 | 不适用，任务由主管按演练计划安排 |

## 测试

按 [README](README.md) 用 `uv tool install` 安装框架。对照 Issue 验收条件验证改动，并在 PR 中记录实际运行的命令和结果。推送示例的离线用例可以通过 `./run push test` 运行。验证查询示例时优先使用离线用例，使用实时数据时记录该次查询的结果。

提交应用源码、合成用例和文档。状态库、运行日志、私钥、令牌及本机路径留在本地。
