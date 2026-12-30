# 主管

收到通知后，按 `step` 引用定位本目录的流程步骤，再从该步骤的 `refs` 找到 Skill。流程步骤和 Skill 的当前版本已在上下文中时直接使用，缺少或已改动时重新读取。

用 `agent-control .github/agent-control/lead.py task ID --state STATE` 查询待办。`ID` 取通知的 `task`，`STATE` 沿用监听的状态文件。

## 处理审核结论
- id: receive-review
- needs: github
- refs: @github-skills.md#receive-review

核对审核者对这项 PR 的结论。

## 核对合并
- id: verify-release
- needs: github
- refs: @github-skills.md#verify-release

核对这项 PR 的合并条件。

## 处理阻塞
- id: resolve-block
- needs: github
- refs: @github-skills.md#resolve-block

处理这项受阻的 Issue 或 PR。
