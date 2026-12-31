# Writer skills

## Draft and request a review

Read the task's brief and acceptance criteria. For the first iteration, write a usable early draft in `work/draft-v1.md`, leaving the exact rollback command for the next iteration. Keep this file as the first review's evidence.

Before handing off the first draft, rehearse a listener restart with the task still open. Stop your own monitor using the saved PID and confirm `./run writer status` reports stopped. If `REHEARSAL_OPERATOR_RESTART=1` is set in your session environment, end the turn here and wait for the operator to restore the session and listener. Otherwise start the same watch command with the same state. Use plain `watch` to receive recovery. In both cases, wait for the recovery notification before handing off the draft. If the draft already exists and the notice is a recovery for this task, compare its task ID to the startup notice and go directly to handoff.

Use `./run reviewer emit --event-file FILE` to submit a JSON event. The envelope is `{"version":1,"source":"documents","id":"release-142-review-1","type":"document.review_requested","data":{"key":"release-142-review-1","release":"release-142","path":"work/draft-v1.md","criteria":"work/acceptance.md"}}`. Save it in the ignored state directory and submit the **same file** twice. Check the second result says `"duplicate": true`. The initial writer task stays open until acceptance. End the turn after handing off.

## Address review findings

Read the returned report and the acceptance criteria. Save the corrected document in `work/draft-v2.md`. Use `./run reviewer emit --event-file FILE` to request review with the same field names, a distinct event ID and review key `release-142-review-2`, the same release, and the path of the revised draft. Then send `document.revised` to the writer listener with a new event ID and the correction task's own `data.key`. End the turn and leave the monitor available.
