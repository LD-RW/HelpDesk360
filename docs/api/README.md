# HTTP contract

All paths below are relative to https://localhost:8443. The gateway serves / and /id/ for the test provider. GET /health is public and responds with {"status":"ok"} when the schema is available. GET /auth/login initiates the authorization code redirect. /auth/callback validates the provider response. POST /auth/logout requires CSRF and flushes the local session. These browser operations redirect on success.

All /api resources require a live secure sessionid cookie. Call GET /api/me to get the csrftoken cookie. For unsafe requests send both cookies, the same-origin Origin and X-CSRFToken equal to the cookie value. Use JSON unless attaching files. Successful GETs and ticket actions return 200. Creation returns 201. Lists use page=1 by default, 20 rows, with count, pages and results. Invalid pages return 404. No raw export endpoints.

| Method and resource | Fields and behavior |
|---|---|
| GET /api/me | id, name, role, team, teams and eligible agents |
| GET /api/categories | Array of id, name and team_id |
| GET /api/tickets | Newest visible first. Optional exact state and priority |
| GET /api/queues/{team} | Same filters, authorized support team only |
| POST /api/tickets | category numeric ID, title ≤140, description ≤8000, impact and urgency High/Medium/Low, optional change boolean and repeated multipart attachments. Returns id |
| GET /api/tickets/{id} | Summary, version, change decision, resolution, filtered comments, files, clock cycles, score and cutoff |
| GET /api/attachments/{id} | Authorized download by file ID |
| POST /api/tickets/{id}/assign | version and technician ID, team support only |
| POST /api/tickets/{id}/transitions | version and action start, wait, resolve, cancel or reopen. Resolve requires code ≤80. Reopen is requester only |
| POST /api/tickets/{id}/comments | version, body ≤8000, optional internal boolean limited to support |
| POST /api/tickets/{id}/approval | version, decision approved or rejected. Designated approver only |
| POST /api/tickets/{id}/priority | version, impact and urgency. Owner lead only |
| POST /api/tickets/{id}/survey | version and integer score 1–5. Invited requester once |
| GET /api/inbox | Paginated captured recipient notifications ordered by handoff |
| GET /api/articles | Optional q, first 140 characters matched case-insensitively in title or body |
| POST /api/articles | Support publishes title ≤140 and body ≤12000 |
| GET /api/dashboard | Manager totals, open, age_hours, sla per-kind met/missed, satisfaction and ratings |
| GET /api/audit | Manager paginated actor, action, ticket, at and details |

Both manager endpoints accept optional team and category IDs and week as any date in the desired Monday-based week, for example week=2026-11-04. Filters intersect. Dates in the API use ISO 8601, with instants serialized in UTC. Action responses include id, state and new version. Re-read before retrying a conflict. Repeating a create generates a separate ticket. Mail replay is keyed independently.

## Executable example

Sign in as student and visit Tickets. In browser developer tools under Storage or Application → Cookies for localhost, locate sessionid and csrftoken. These are private credentials. In Bash at the root, read them without echo and run the example. The script discovers the Network ID and creates a P2 via multipart curl. Never save cookie values in Git, history or screenshots.

```bash
read -rs -p 'Session cookie ' SESSION; echo
read -rs -p 'CSRF cookie ' CSRF; echo
export SESSION CSRF
docs/api/intake.sh
unset SESSION CSRF
```

The local rehearsal returned `{"id":2207}`. Numbers vary. To exercise additional endpoints without copying credentials, run the following in the browser console on the signed-in local page. This posts a public comment to your newest visible request. Use a freshly created test ticket.

```js
const read = async path => (await fetch('/api/' + path)).json()
const row = (await read('tickets')).results[0]
const token = document.cookie.split('; ').find(v => v.startsWith('csrftoken=')).slice(10)
const result = await fetch('/api/tickets/' + row.id + '/comments', {
  method: 'POST',
  headers: {'Content-Type':'application/json','X-CSRFToken':token},
  body: JSON.stringify({version:row.version,body:'Hall B, second floor'})
})
console.log(result.status, await result.json())
```

Observed success on a separate example ticket was `200 {"id":2221,"version":2,"state":"Logged"}`. Validation returns 400 such as `{"error":{"code":"Resolution code required."}}`. Missing identity returns 401, wrong action or CSRF 403, concealed object 404, wrong method 405 and stale or impossible state 409, for example `{"error":{"detail":"Ticket changed or action unavailable. Refresh and try again."}}`. Read the current ticket before retrying. Gateway and Django framework failures, including 413 for oversized bodies, 429 for throttling and 5xx for infrastructure faults, may return HTML. Never assume a timed-out write failed. Check list or history first.

## Queue discovery

Both ticket list endpoints accept optional q (case-insensitive title substring or exact HD-number), group (open, waiting, resolved or escalated) and sort (newest, oldest or priority). The default is newest first. Group filters combine with state, priority and search. Open includes waiting but excludes resolved and terminal records. Escalated includes historical breaches. Each page includes counts for all, open, waiting, resolved and escalated across the actor's authorized queue before filters. Counts overlap. For example, GET /api/tickets?group=open&priority=P2&sort=oldest returns the oldest matching tickets first.
