# 审核者

收到通知后，按 `step` 引用定位本目录的流程步骤，再从该步骤的 `refs` 找到 Skill。流程步骤和 Skill 的当前版本已在上下文中时直接使用，缺少或已改动时重新读取。

用 `agent-control .github/agent-control/reviewer.py task ID --state STATE` 查询待办。`ID` 取通知的 `task`，`STATE` 沿用监听的状态文件。

## 审核 PR
- id: review-pr
- needs: github
- refs: @github-skills.md#review-pr

审核这项 PR 的当前版本。
