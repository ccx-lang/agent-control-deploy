# GitHub 协作

按 [README](../README.md#安装框架) 安装框架，在本仓库根目录运行。仓库已提交 GitHub 应用 2.2.2 的安装记录和[角色配置](../.agent-control/github/README.md)。[App 身份配置](../.agent-control/github/apps.json)由三个角色共用，各角色按 [GitHub App 配置](../.agent-control/github/app-setup.md)使用自己的私钥。

```sh
agent-control apps run github setup-check
agent-control apps run github test
```

本机还有其他使用 agent-control 的项目时，按[安装指定版本](../.agent-control/github/README.md#安装指定版本)为本仓库单独安装，安装目录名用 `agent-control-deploy`。文档中的 `agent-control` 都指这份安装，命令写它的完整路径。

单独部署一个角色时，按[配置检查](../.agent-control/github/app-setup.md#检查配置)指定本机角色。

| 角色 | 参数 | 流程 |
| --- | --- | --- |
| 主管 | `lead` | [主管](../.agent-control/github/lead.md) |
| 实现者 | `implementer` | [实现者](../.agent-control/github/implementer.md) |
| 审核者 | `reviewer` | [审核者](../.agent-control/github/reviewer.md) |

在已打开的目标会话里，按[启动与重启](../.agent-control/github/listener.md#启动与重启)使用对应的角色参数启动监听。接续已有监听时沿用该角色的状态库。收到通知后，按 `step` 找到流程步骤，再按[协作 Skill](../.agent-control/github/github-skills.md)用 `agent-control apps run github act` 执行操作。

框架升级、标签和新仓库接入见[上游 GitHub 协作指南](https://github.com/ccx-lang/agent-control/blob/a7b72cec7eccaa4ed97dcd87c04ef23dcf2ad14f/docs/github-collaboration.md)。
