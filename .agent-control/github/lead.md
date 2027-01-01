# 主管

进入目标检出后，按[运行监听](listener.md)选择 `ROLE=lead` 并检查状态。首次用 Codex 的 `codex-monitor` 或 Claude Code 的 Monitor 启动 `lead` 角色控制器。已运行就沿用，接续职责时按同一说明用原状态库重启。

收到通知后，按 `message.repo` 选定检出和该监听的状态库。进入该检出后，按 `step` 引用定位本目录的流程步骤，再从该步骤的 `refs` 找到 Skill。流程步骤和 Skill 的当前版本已在上下文中时直接使用，缺少或已改动时重新读取。

用 `agent-control apps run github role lead task ID --state STATE` 查询待办。`ID` 取通知的 `task`，`STATE` 沿用该仓库监听的状态文件。确认待办的 `data.repo` 与通知一致，再按 Skill 执行。

按 [派发待办](github-skills.md#create-issue) 逐项开放 Issue。受阻事项释放名额，恢复前先核对当前开放项。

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

启用草稿放行时，核对通知的 `message.release_check.state`。检查通过后再合并。收到 `unavailable` 时，用 `task ID` 读取 `data.release_check.error` 核对查询失败的原因。失败、必需检查未报告或草稿状态不一致时，查看待办详情并按流程退回或重试放行。[草稿放行](app-setup.md#草稿放行)

## 处理阻塞
- id: resolve-block
- needs: github
- refs: @github-skills.md#resolve-block

处理这项受阻的 Issue 或 PR。

## 查看新评论
- id: read-comment
- needs: github-comments
- condition: comment_candidates
- on: github.comment
- notify_only: true
- refs: @github-skills.md#read-comment

核对评论的位置和作者，按当前角色处理。继续原有工作。

## 跟进停滞事项
- id: work-stalled
- needs: github
- condition: stalled_candidates
- notify_only: true
- refs: @github-skills.md#follow-stalled-work

核对停滞的事项，确认下一步和负责角色。

## 空闲时
- id: lead-idle
- needs: github-idle
- condition: idle_candidates
- on: lead.idle, lead.idle_unavailable
- notify_only: true
- refs: @github-skills.md#handle-idle-prompt

按提示检查项目，或核对本轮空闲查询失败的仓库。
