# Reviewer skills

## Review a release draft

Read the file and acceptance criteria named in the task. Judge the document against each requirement. Save findings in `work/review-v1.md` or `work/review-v2.md`, matching the submitted revision.

Send events using `./run writer emit --event-file FILE` or `./run reviewer emit --event-file FILE` as appropriate. Put JSON files in the ignored state directory. Every envelope uses `"version": 1`, `"source": "documents"`, a unique `id`, a `type` and a `data` object with a `key`.

- To request changes, send the writer `document.changes_requested` with the new key `release-142-correction` and include `release`, `path`, `criteria` and `report` in `data`. Use a stable event ID such as `release-142-changes-1`.
- To accept a satisfactory draft, send the writer `document.accepted` with the original release as `data.key`, the accepted `path` and `report`. Use a new event ID such as `release-142-accepted`.
- For either result, mark the current reviewer task done by sending `document.reviewed` to the reviewer with `data.key` equal to the current review request's key and a new event ID. Leave the listener running for the next revision and end the turn.
