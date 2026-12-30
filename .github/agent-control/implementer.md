# 实现者

收到通知后，按 `step` 引用定位本目录的流程步骤，再从该步骤的 `refs` 找到 Skill。流程步骤和 Skill 的当前版本已在上下文中时直接使用，缺少或已改动时重新读取。

用 `agent-control .github/agent-control/implementer.py task ID --state STATE` 查询待办。`ID` 取通知的 `task`，`STATE` 沿用监听的状态文件。

## 实现 Issue
- id: implement-issue
- needs: github
- refs: @github-skills.md#implement-issue

领取并实现这项 Issue。

## 修改 PR
- id: revise-pr
- needs: github
- refs: @github-skills.md#revise-pr

修正这项被退回的 PR。

## 停止工作
- id: stop-work
- needs: github
- refs: @github-skills.md#stop-work

停止这项已撤回的工作并确认。
