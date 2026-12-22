# HelpDesk360 from installation to a live demonstration

A student reports a broken classroom network. The desk assigns one team immediately. A technician takes responsibility, asks for details and records the fix. If nobody responds in time, the team lead and service manager receive an escalation. Everyone works from the same record. A manager can see where requests accumulate, and technicians can publish solutions that other students can find.

Use this pilot to rehearse with **fictional information only**. A React interface runs in the browser. NGINX serves it over local HTTPS, Keycloak simulates university sign-in, Django checks roles and workflow rules, PostgreSQL saves tickets and files, and a background worker checks deadlines and delivers messages to an in-app test inbox. The computer must stay running for timely escalation.

## 1. Start from a clean computer

The commands use a POSIX shell on Linux or macOS. Windows users can run them inside WSL2 with Docker Desktop integration. The tested host was Linux. Allow several GB of free storage and a few minutes for image downloads. You need internet access for initial installation and free local TCP port 8443. No external API key, campus login or SMTP account is required.

1. Install Git, Python 3.10 or later, curl, OpenSSL 1.1.1 or later, and Docker Engine with Compose v2 or newer. Docker Desktop also supplies the engine and Compose. On an Ubuntu machine with the official Docker apt repository already configured, use the package commands below. On other platforms use the vendor installers, start Docker and run the version checks. The host account must be allowed to use Docker.
2. Run the following in a terminal. Each version command should print an installed version. Docker version must include a server section. A socket error means the engine is stopped or your account lacks access.

```sh
# Ubuntu only, with the Docker package source configured
sudo apt-get update
sudo apt-get install git python3 curl openssl docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

```sh
git --version
python3 --version
openssl version
curl --version
docker version
docker compose version
```

3. Obtain the implementation checkout. If you already have this working copy, open a terminal at the directory containing compose.yaml and skip cloning. To copy the delivered local branch into a sibling directory, run from that checkout.

```sh
git clone --branch codex/helpdesk360 . ../HelpDesk360
cd ../HelpDesk360
```

For a published copy, use `git clone https://github.com/LD-RW/HelpDesk360.git` and `cd HelpDesk360` from its parent **only after the implementation is published there**. The course report lists another repository. This delivery follows the existing local Git remote. Confirm `git log -1 --oneline` shows an implementation commit and `ls ops/up` finds the launcher.

4. From the project root, start the stack.

```sh
ops/up
docker compose ps
curl --cacert .private/cert/local.crt https://localhost:8443/health
docker compose exec -T worker python manage.py worker --check
```

The launcher generates private random values in .env and local TLS and realm files under .private, installs pinned dependencies inside images, compiles the UI, initializes PostgreSQL, runs migrations, provisions four teams, 20 technicians and 30 categories, then waits for service checks. Do not copy the empty .env.example over generated values. Expect six running services, status ok from curl and healthy True from the worker. If startup fails, run `docker compose logs --tail 40 api identity worker`. Resolve port conflicts or missing dependencies before retrying ops/up. See [troubleshooting](troubleshooting.md).

5. Optional, **before the first ticket only**, load sample history.

```sh
docker compose exec -T api python manage.py sample
```

Expect 2,000 fictional tickets and a Wi-Fi article. On this initial dataset a security manager sees 200 open tickets and 2,000 total. An ordinary manager sees 1,600 total. Later actions change these counts. Existing tickets cause the command to refuse, protecting your records. Skip it when using the already populated workspace.

6. On your private terminal, verify the certificate and retrieve the generated password.

```sh
openssl x509 -in .private/cert/local.crt -noout -fingerprint -sha256
grep '^DEMO_PASSWORD=' .env
```

Open https://localhost:8443 on this computer. A browser may warn because the 90-day certificate was generated locally. Inspect its SHA-256 fingerprint and compare it to the terminal output. Trust only the matching local certificate for this test in an isolated browser profile. Stop if it differs. Choose **University sign in**, enter the username and the text after the equals sign, then **Sign In**. Never use a real password. All test identities share this generated value. Use the exit icon labelled **Sign out** before switching accounts. Sign in again after 30 minutes or earlier token expiry. A provider outage during logout still ends local access. If prompted to re-authenticate a different person, restart the login in a fresh private browser window.

| Username | What you can demonstrate |
|---|---|
| student, staff | File, view and reply to your own ordinary tickets, reopen and rate service |
| tech-1 through tech-5, lead-1 | Networks queue, ownership and work. Lead also changes priority |
| tech-6 through tech-10, lead-2 | Applications queue |
| tech-11 through tech-15, lead-3 | Service Desk queue |
| tech-16 through tech-20, lead-4 | Security queue only |
| approver, security-approver | Designated ordinary or restricted live changes |
| manager, security-manager | Reports, audit and ordinary records. Only security-manager also sees restricted records |

## 2. Follow a classroom outage through the system

### Find help first

As student, choose **Knowledge base**, type Wi-Fi and select **Search**. Expand a title to read its text and author. Search checks title and body without regard to case. Clear the field and search again to browse all articles. A fresh unpopulated pilot has none. A technician can add one in step 7 below. There are no automatic suggestions or draft articles.

### 1. Report the outage

In **Tickets → New ticket**, set Category to Network, title to Hall B offline and description to All laptops lost Wi-Fi after the router update. Choose High impact and Medium urgency. Add an optional UTF-8 .txt, .png, .jpg or .jpeg file. Select up to four files, 10 MiB combined and 16 megapixels per image. Files are downloaded from the ticket and inherit its permissions. Never attach credentials.

Tick the live-system change box for this scenario. Choose **Submit ticket**. The detail shows a new HD number, Networks, P2 and Pending approval. Keep the number. For ordinary support leave the box clear. The first state is then Logged and approval is skipped. A missing field, invalid file or missing active rule rejects the entire submission. Correct the error and submit again. If the connection drops, check My tickets before repeating a submission.

The category supplies one owner. The server looks up impact (breadth of disruption) and urgency (time pressure) in the active policy. It stores the rule, team and both deadlines together. The following values are proposed for sponsor review.

| Impact down, urgency across | High | Medium | Low |
|---|---|---|---|
| High | P1 | P2 | P3 |
| Medium | P2 | P3 | P4 |
| Low | P3 | P4 | P4 |

| Priority | First public response | Resolution |
|---|---|---|
| P1 | 15 minutes | 2 hours |
| P2 | 1 hour | 8 hours |
| P3 | 4 hours | 24 hours |
| P4 | 8 hours | 48 hours |

Deadlines use elapsed UTC time around the clock. The interface displays Amman time. A security category such as Phishing sends the record to Security. An ordinary reporter receives its ID and loses access, even to attachments and updates. This is expected. Do not send sensitive details to an ordinary queue to work around it.

### 2. Authorize live work

Sign out and sign in as approver. Under **Tickets**, filter Status to Pending approval and open Hall B offline. Review the change and choose **Approve**. The decision appears in the ticket and the state becomes Logged. The requester and support team receive captured inbox notices on the next worker pass. **Reject** ends a separate change as Rejected. Decisions cannot be overwritten. A requester cannot approve their own request. Ordinary support cannot assign or start a pending change.

### 3. Take ownership and set priority

Sign in as tech-1. Choose **Tickets**, Status Logged and Priority P2. Each row shows number, summary, category, assignee, state and next running deadline. Results are newest first in pages of 20. Clear both filters if you cannot find a ticket. Select Hall B offline. Choose Tech 1 under **Technician**, then **Assign**. Expect Assigned, then choose **Start work**. The state becomes In progress. **Reassign** transfers responsibility within the same team without restarting clocks. **Cancel ticket** ends an assigned ticket before work starts. Use a separate throwaway ticket for cancellation.

If two people act on the same version, the second receives a conflict. Choose **Refresh**, review the committed change and only then decide whether to act. The database serializes writes and checks each version. A stale form never silently overwrites the winner.

To demonstrate a changed assessment, sign in as lead-1. Open the same active ticket, expand **Change priority**, choose High and High and select **Apply priority**. P1 uses the original clock start and eligible pauses. Previously completed or breached targets remain recorded. Shortening a target can immediately cause a breach. Priority editing is unavailable while waiting or after resolution. Keep the original P2 for the timing example.

### 4. Reply, pause and resume

As tech-1, enter Checking the access point in **Reply** and click **Post reply**. The first public support response completes that clock. Post a second message with **Internal note** checked. Only authorized support sees it. Internal notes and automatic notices never satisfy the first response.

Ask for a room number publicly and select **Wait for requester**. Unexpired outstanding clocks pause. Sign in as student, open the ticket and confirm that the private note is absent. Reply Hall B, second floor. The reply resumes In progress, adding the pause duration to each eligible deadline. Waiting is unavailable for a restricted report whose requester cannot read it.

For example, a P2 opened at 09:00 has deadlines of 10:00 and 17:00. Reply at 09:20, wait from 10:30 to 11:15 and the resolution deadline becomes 17:45. Both clocks can breach independently. Completing work exactly at an outstanding deadline is late. An Escalated indicator stays visible alongside the work state. Choose **Refresh** to see worker updates.

### 5. Resolve and reopen

Return as tech-1. Enter WIFI-RESET in **Public resolution code** and choose **Resolve**. A blank code is rejected. The code appears as a public support comment, the resolution target completes and the ticket displays Resolved. The requester sees the precise cutoff. Sign in as student and choose **Reopen ticket** before 120 hours elapse. A new resolution cycle starts with the pinned duration and original assignment. Prior response and breach history remain. Resolve again as tech-1. At exactly 120 hours the server denies reopening even if a background job is delayed.

### 6. Experience escalation, closure and feedback without waiting five days

From the root of the running local pilot, run

```sh
docker compose exec -T api python manage.py drill
```

This adds three fictional tickets with historical start times. Write down the three IDs. The live worker should log five handoffs within 60 seconds. The command prints the longest delay and exits successfully, or exits nonzero if timing or counts fail. It leaves the records available for demonstration. Existing service targets are unchanged.

Sign in as lead-1 and open **Inbox**. Check the first two IDs for the separate response and resolution notices. Repeat as manager. Open the third notice as student, or filter My tickets to Closed and find Timing drill · survey. Select a score from 1 to 5 and click **Send rating**. Your rating appears once. Only still-resolved records close automatically. Each invited owner can submit once. Security restrictions also apply to notifications. This pilot captures handoffs in the database and sends no real email.

### 7. Publish a reusable solution

As tech-1 select **Knowledge base → New article**. Enter Reconnect after a router reset and steps such as Forget the saved network, reconnect and sign in. Include the room number if it fails. Choose **Publish**. Search for router reset as student and expand the result. All signed-in people can read published content. Do not copy private incident details. Publishing is immediate. Editing, removal and moderation are outside this pilot.

### 8. Review service quality and decisions

As manager, **Overview** opens by default. Choose Networks and Network and pick any date in the ticket's creation week. Click **Apply filters**. The week starts Monday in Amman. Clear filters and apply again for all authorized tickets. Open count excludes resolved and terminal records. Mean backlog age averages elapsed hours since creation for open records. Response and resolution percentages divide met targets by met plus missed, including reopened cycles. Pending targets are excluded. A dash means there is no denominator. Satisfaction averages submitted scores only.

The **Audit log** below uses the same ticket selection. Open a numbered event to inspect the ticket. Check assignment, decision, reprioritization and escalation entries for actor, timestamp and details. Try security-manager to see the restricted totals. Server-side filtering happens before aggregation. Selecting another team's category and an incompatible team produces an empty result.

## 3. Simulate email intake

A trusted operator supplies the verified sender separately from a plain-text test message. Use the root terminal. Never derive the sender argument from the untrusted From header in a real integration. The examples use fixed message IDs. Change both IDs together for another run.

```sh
printf 'From: student@campus.test\nSubject: Hall B Wi-Fi\nMessage-ID: <demo1@campus.test>\n\nHall B needs help.\n' |
  docker compose exec -T api python manage.py mailbox --sender student@campus.test --category Network
printf 'From: student@campus.test\nSubject: Re: Hall B Wi-Fi\nMessage-ID: <demo2@campus.test>\nIn-Reply-To: <demo1@campus.test>\n\nHall B, second floor.\n' |
  docker compose exec -T api python manage.py mailbox --sender student@campus.test
docker compose exec -T api python manage.py mailbox --held
```

Expect created then reply, or replay if the ID already exists. Open Hall B Wi-Fi as student and inspect Activity. New mail defaults to Other unless a valid category is supplied. Medium/Medium gives P3. Replies require a single exact In-Reply-To referencing an accepted message on the sender's own visible ticket. Unknown senders, mismatches, unrecognized threads, multipart mail and unauthorized replies return held. The last command lists held identifiers for manual review against the protected original. It prints nothing if empty. Review before re-import with a new ID. Missing or malformed IDs and input above 128 KiB fail with a nonzero exit. There is no polling of an external mailbox.

## 4. Demonstration checklist

Use a separate browser profile per role or sign out between steps. Keep a private terminal ready. Check health, note seed totals, then present the classroom story in steps 1–8. Show a blocked pending change, ownership, an internal note hidden from the student, a shifted deadline, reopened history and the drill inboxes. Finish with the visible report denominator and the article that could prevent a repeat request. If a queue is empty clear filters, confirm the role and refresh. For a missed notification inspect worker health before rerunning the drill. Every rerun adds records. The sample and measured pilot figures must be identified separately.

## 5. Verify, stop and restart

For browser automation install Node 24 with npm on the host. In a terminal at the repository root, with the pilot running, run

```sh
cd web
npm ci
npx playwright install --with-deps chromium firefox webkit
npm run check
npm run build
npm test
cd ..
```

The first two commands inside web install locked packages and browser runtimes. The latter may need OS package privileges. The next commands verify formatting and types, produce dist and execute two role journeys per engine, including the live Docker timing drill. Expect six passes and additional synthetic tickets. For isolated backend checks use the separate [development](development.md) and [testing](testing.md) environments. The [API guide](api/README.md) gives executable authenticated requests.

```sh
docker compose stop
ops/up
```

Stopping preserves data. Restarting rebuilds changed images and resumes overdue jobs. To rehearse a clean database without deleting the original, stop the first stack and run `COMPOSE_PROJECT_NAME=desk-fresh ops/up` using an unused project name. Use that same variable on all commands for the new project, including `COMPOSE_PROJECT_NAME=desk-fresh docker compose down` before restarting the original. Named volumes persist. Never delete .env or volumes casually. They contain access material and ticket history. Back up first and see [operations](deployment.md) for recovery.
