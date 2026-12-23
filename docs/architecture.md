# System boundaries

```mermaid
flowchart TD
  Browser -->|HTTPS| Gateway[NGINX + React]
  Gateway -->|/docs/| Handbook[Static MkDocs handbook]
  Gateway -->|login| Keycloak
  Gateway -->|JSON and multipart| API[Django REST]
  API -->|code and keys| Keycloak
  Operator -->|eml and authenticated envelope| Mailbox
  Mailbox --> Domain
  API --> Domain[desk services]
  Worker --> Domain
  Domain --> DB[(PostgreSQL)]
  DB --> Backup[Daily custom archive]
```

Only the gateway publishes a loopback port. Trust forwarded protocol information only behind this gateway. The operator is the trust boundary for simulated mail. Delivery ends in the authorized database inbox. The worker shares business code with the API. See [decisions](adr/README.md).

## State machine

```mermaid
stateDiagram-v2
  [*] --> Logged
  [*] --> Pending: live change
  Pending --> Logged: approve
  Pending --> Rejected: reject
  Logged --> Assigned
  Assigned --> Cancelled
  Assigned --> InProgress: start
  InProgress --> Waiting
  Waiting --> InProgress: requester reply
  InProgress --> Resolved: public resolution code
  Resolved --> InProgress: reopen before 120h
  Resolved --> Closed: worker at or after 120h
```

Reassigning active work preserves its state. Escalation is an independent target event. A resolution posts a public support comment with its code. Cancelled or rejected tickets leave active clocks and enter retention without a survey. Restricted reports with an uncleared requester cannot enter Waiting because there is no authorized requester reply path.
