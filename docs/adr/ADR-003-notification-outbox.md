# ADR-003: Dispatch notifications through a transactional outbox and a separate worker

| | |
| --- | --- |
| **Status** | Proposed |
| **Date** | 1 December 2026 |
| **Deciders** | Group 2 |
| **Milestone** | M2 |
| **Related** | NFR-03, NFR-06, D-06, US-04, US-05 |

## Context

NFR-06 states that when the SMS gateway is unavailable, **100% of queue operations must still succeed**, and undelivered messages must be retried at least three times within ten minutes. NFR-03 separately requires 95% of queue-position messages to reach the gateway within 30 seconds of the queue change.

These two pull in opposite directions if the gateway sits on the request path. Calling it synchronously during check-in means a gateway timeout either fails the check-in, which breaks NFR-06, or is swallowed, which loses the message.

There is also a correctness trap. If the queue change is committed and the message is sent afterwards, a crash between the two loses the notification silently. If the message is sent first and the commit then fails, the patient receives a position they do not hold.

The simulated gateway is explicitly assumed unreliable (SRS 2.5, A-05). It is the component most likely to fail in a demo.

## Decision

Notifications are dispatched through a **transactional outbox**.

1. When a queue change commits, the same database transaction appends a row to a `notification_outbox` table. Either both land or neither does.
2. A **separate worker process** polls the outbox for unsent rows, calls the gateway, and records the outcome.
3. On failure the worker records the attempt and retries with backoff: **up to three attempts within ten minutes**, after which the message is marked failed.
4. Attempts, errors and final state are written to a **notification log, not the audit log** (D-06).
5. The staff queue console reads an "awaiting retry" count from the outbox, so reception can see when messages are backing up and tell patients their number verbally.

The request path never calls the gateway.

## Consequences

**Positive**

- NFR-06 is satisfied structurally rather than by careful coding. A gateway outage cannot fail a check-in, because check-in does not know the gateway exists.
- No lost or phantom notifications: the outbox row and the queue change share a transaction.
- Retries, backoff and attempt counting live in one place instead of being scattered through handlers.
- The gateway drops out of the availability calculation for the booking path, which is why the series in the architecture document has three terms rather than four.
- The outbox table is the natural source for the "awaiting retry" figure already drawn on the staff console.

**Negative**

- A second process to run, deploy and monitor in M4 and M5.
- Polling adds latency between the queue change and the send. With a one-second poll interval this is comfortably inside NFR-03's 30-second budget, but it is not instant.
- The outbox table grows and needs pruning once messages are terminal.
- A worker that dies silently stops all notifications while the queue appears healthy. Monitoring must cover the worker separately, not just the web endpoint.

**Mitigations**

- The worker exposes its own health signal, and the oldest unsent outbox row's age is the metric to alarm on. "Messages are flowing" is the thing to monitor, not "the process is up".
- Rows claim with a lock so two worker instances cannot send the same message twice.
- Terminal rows older than the retention period are pruned on a schedule defined in M5.

## Alternatives considered

| Alternative | Why rejected |
| --- | --- |
| **Call the gateway synchronously during check-in** | Directly violates NFR-06. A gateway timeout would either fail the check-in or lose the message. |
| **Fire-and-forget background call after commit** | Simpler, but a crash between commit and send loses the notification with no record that it was owed. The outbox exists precisely to close that window. |
| **A dedicated message broker** | The right answer at larger scale, and it would give retries and dead-lettering for free. Rejected because it adds a third infrastructure component for a seven-person team with eight weeks left, when one table and a polling loop meet the requirement. ADR-001's reasoning applies here too. |
| **Let the gateway adapter retry in-process** | Keeps retries alive only as long as the request, so a restart loses them, and it still puts gateway latency on the request path. |
