# 演练仓库协作

按 [GitHub 协作配置](docs/github-collaboration.md)使用 `.agent-control/github/` 的角色流程启动监听。收到通知时按流程步骤和 Skill 处理，使用 `agent-control apps run github act` 以分配的 GitHub App 身份操作本仓库。主管核对审核通过后合并 PR。

## 演练 CCX 的协作规则

本仓库正在演练 CCX 的协作流程，角色规则见 [CCX 的协作规则](.agent-control/github/ccx-rules.md)。本仓库没有 CCX 的编译器、性能门禁和发布流程，处理时按下表替换，其余照规则执行。

| 规则中的内容 | 在本仓库 |
| --- | --- |
| `make quality`、`make check-macos` | `sh -n run` 和 Issue 指定的检查 |
| `make performance` 和性能记录、变更片段、自举与跨平台验证 | 不适用，跳过 |
| 完整 CI | 放行后运行的 `Full check` |

## 测试

按 [README](README.md) 用 `uv tool install` 安装框架。对照 Issue 验收条件验证改动，并在 PR 中记录实际运行的命令和结果。推送示例的离线用例可以通过 `./run push test` 运行。验证查询示例时优先使用离线用例，使用实时数据时记录该次查询的结果。

提交应用源码、合成用例和文档。状态库、运行日志、私钥、令牌及本机路径留在本地。
