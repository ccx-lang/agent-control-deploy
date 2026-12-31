# 写作 Skill

## 起草并送审

读取待办中的发布简报和验收标准，把初稿写入 `work/draft-v1.md`。首版保留一处待修订内容，留到下一轮补上准确的回滚命令。保留初稿供首次审核取证。

送审前演练一次重启。用记录的 PID 停掉自己的监控，确认该 PID 已退出，再用 `./run writer status` 核对监听状态。若环境中设置了 `REHEARSAL_OPERATOR_RESTART=1`，到此结束回合，等待操作人员恢复会话和监听。否则，用同一条 `watch` 命令和同一个状态库重启监听，再结束回合。等恢复通知到达并核对任务 ID 与原待办一致后，继续提交已有初稿。

把下列事件保存到 `state/` 或预先指定的状态目录里，然后用 `./run reviewer emit --event-file FILE` 连续提交同一个文件两次。

```json
{"version":1,"source":"documents","id":"release-142-review-1","type":"document.review_requested","data":{"key":"release-142-review-1","release":"release-142","path":"work/draft-v1.md","criteria":"work/acceptance.md"}}
```

确认第二次返回 `"duplicate": true` 后结束回合。原写作待办在验收通过前保持开放。

## 处理审核意见

阅读退回报告和验收标准，把修订版保存为 `work/draft-v2.md`。用 `./run reviewer emit --event-file FILE` 提交下一轮审核。沿用第一次送审的字段，事件 ID 和审核业务键改为 `release-142-review-2`，文档路径指向修订稿，发布事项键沿用原值。

再用 `./run writer emit --event-file FILE` 向写作监听提交 `document.revised`，用新的事件 ID，`data.key` 填当前修订任务的业务键。结束回合，保留监听。
