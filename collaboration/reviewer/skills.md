# 审核 Skill

## 核对发布说明

阅读待办所指的文件和验收标准，逐项核对。初稿的意见写到 `work/review-v1.md`，修订稿的意见写到 `work/review-v2.md`。

将结果事件 JSON 保存到 `state/` 或指定的状态目录。每个事件都采用 `"version": 1`、`"source": "documents"`、唯一的 `id`、`type` 和含 `key` 的 `data` 对象。

- 要求修订时，用 `./run writer emit --event-file FILE` 发送 `document.changes_requested`。新业务键用 `release-142-correction`，在 `data` 中带上 `release`、`path`、`criteria` 和 `report`。事件 ID 用稳定的值，例如 `release-142-changes-1`。
- 符合全部标准时，用同一个写作入口发送 `document.accepted`，`data.key` 用原发布事项键，同时带上通过的 `path` 和 `report`。事件 ID 用新值，例如 `release-142-accepted`。
- 发出任一结果后，用 `./run reviewer emit --event-file FILE` 向审核监听发送 `document.reviewed`。使用新的事件 ID，并将当前审核请求的业务键填入 `data.key`。留下监听，结束当前回合。
