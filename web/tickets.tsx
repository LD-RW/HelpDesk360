import { useState } from "react";
import {
  ArrowLeft,
  Paperclip,
  RefreshCw,
  Send,
  Timer,
  MessagesSquare,
  UsersRound,
  CircleCheck,
} from "lucide-react";
import { api, date, type User, type Ticket, type Item } from "./api";
import { Form, Pair, Options, useData } from "./ui";

type Open = (id: number) => void;
const supported = (user: User) => ["technician", "lead"].includes(user.role);
export function NewTicket({
  categories,
  open,
  back,
}: {
  categories: Item[];
  open: Open;
  back: () => void;
}) {
  return (
    <>
      <button className="link" onClick={back}>
        <ArrowLeft />
        My tickets
      </button>
      <h1>New ticket</h1>
      <div className="columns intake">
        <section className="pad narrow">
          <Form
            save={async (f) => {
              if (!(f.get("attachments") as File)?.size)
                f.delete("attachments");
              const created = await api<{ id: number }>("tickets", f);
              open(created.id);
            }}
          >
            <label>
              Category
              <select name="category" required defaultValue="">
                <option value="" disabled>
                  Choose a service
                </option>
                <Options items={categories} />
              </select>
            </label>
            <label>
              Title
              <input
                required
                name="title"
                maxLength={140}
                placeholder="Briefly describe the issue"
              />
            </label>
            <label>
              Description
              <textarea
                required
                name="description"
                rows={5}
                maxLength={8000}
                placeholder="Where did it happen? What have you tried?"
              />
            </label>
            <Pair />
            <small>
              Impact is how many people are affected. Urgency is how soon help
              is needed.
            </small>
            <label>
              Attachments (optional)
              <input
                name="attachments"
                type="file"
                accept=".txt,.jpg,.jpeg,.png"
                multiple
              />{" "}
              <small>Up to four TXT, PNG or JPEG files · 10 MiB total</small>
            </label>
            <label className="check">
              <input type="checkbox" name="change" value="true" />
              This change affects a live system and needs approval
            </label>
            <small>
              Use fictional data only. Security reports are visible only to
              Security members after submission.
            </small>
            <button>
              <Send />
              Submit ticket
            </button>
          </Form>
        </section>
        <aside>
          <section className="pad tips">
            <h2>Before you submit</h2>
            <p>
              Include the room, affected service and any error message. Leave
              out passwords and personal information.
            </p>
            <h3>What happens next?</h3>
            <p>
              Your category selects the support team. Impact and urgency
              determine the response and resolution deadlines.
            </p>
            <a href="/docs/user-guide/" target="_blank" rel="noreferrer">
              Read the ticket guide ↗
            </a>
          </section>
        </aside>
      </div>
    </>
  );
}

export function Detail({
  id,
  user,
  back,
  submitted,
}: {
  id: number;
  user: User;
  back: () => void;
  submitted: boolean;
}) {
  const [refresh, set] = useState(0);
  const { value: t, loading } = useData<Ticket>(
    "tickets/" + id + "?v=" + refresh,
  );
  const reload = () => set((v) => v + 1);
  const header = (
    <div className="heading">
      <button className="link" onClick={back}>
        <ArrowLeft />
        Tickets
      </button>
      <button className="ghost" onClick={reload}>
        <RefreshCw />
        Refresh
      </button>
    </div>
  );
  if (!t)
    return (
      <>
        {header}
        {submitted && (
          <p role="status">
            Ticket HD-{id} submitted. Restricted reports are visible only to
            Security.
          </p>
        )}
        {loading}
      </>
    );
  const staff = supported(user),
    requester = user.role === "requester",
    active = !["Closed", "Cancelled", "Rejected"].includes(t.state);
  const send =
    (operation: string, extra: object = {}) =>
    async (f: FormData) => {
      await api("tickets/" + id + "/" + operation, {
        version: t.version,
        ...Object.fromEntries(f),
        ...extra,
      });
      reload();
    };
  const step = (action: string, label: string) => (
    <Form save={send("transitions", { action })}>
      <button>{label}</button>
    </Form>
  );
  return (
    <>
      {header}
      {submitted && (
        <p role="status" className="success">
          <CircleCheck />
          Ticket HD-{id} submitted
        </p>
      )}
      <div className="line">
        <span className={"badge " + t.priority}>{t.priority}</span> HD-{id} ·{" "}
        {t.state}
        {t.escalated && <strong>Escalated</strong>}
      </div>
      <h1>{t.title}</h1>
      <div className="columns" key={refresh}>
        <div>
          <section className="pad">
            <div className="eyebrow">
              {t.category} · {date(t.created)}
            </div>
            <p>{t.description}</p>
            {t.files.map((file) => (
              <a
                className="line"
                key={file.id}
                href={"/api/attachments/" + file.id}
              >
                <Paperclip />
                {file.name}
              </a>
            ))}
            {t.change && <p>Change approval · {t.decision || "Pending"}</p>}
            {t.code && <p>Resolution · {t.code}</p>}
            {t.state === "Resolved" && requester && (
              <>
                <p>Reopen before {date(t.cutoff)}.</p>
                {Date.parse(t.cutoff!) > Date.now() &&
                  step("reopen", "Reopen ticket")}
              </>
            )}
            {t.state === "Closed" &&
              requester &&
              (t.score ? (
                <p>Your rating · {t.score}/5</p>
              ) : (
                <Form save={send("survey")}>
                  <label>
                    How satisfied were you?
                    <select name="score">
                      {[5, 4, 3, 2, 1].map((n) => (
                        <option key={n} value={n}>
                          {n} / 5
                        </option>
                      ))}
                    </select>
                  </label>
                  <button>Send rating</button>
                </Form>
              ))}
            {user.role === "approver" && t.state === "Pending approval" && (
              <div className="line">
                {["approved", "rejected"].map((d) => (
                  <Form key={d} save={send("approval", { decision: d })}>
                    <button className={d === "rejected" ? "ghost" : ""}>
                      {d === "approved" ? "Approve" : "Reject"}
                    </button>
                  </Form>
                ))}
              </div>
            )}
          </section>
          <section className="pad">
            <h2>
              <MessagesSquare />
              Activity
            </h2>
            {t.comments.map((c, i) => (
              <article key={i} className={c.internal ? "private" : ""}>
                <b>{c.author}</b>
                <small>
                  {date(c.created)} ·{" "}
                  {c.internal ? "Internal note" : "Public reply"}
                </small>
                <p>{c.body}</p>
              </article>
            ))}
            {active && (staff || requester) && (
              <Form save={send("comments")}>
                <label>
                  Reply
                  <textarea name="body" required maxLength={8000} />
                </label>
                {staff && (
                  <label className="check">
                    <input type="checkbox" name="internal" value="true" />
                    Internal note
                  </label>
                )}
                <button>Post reply</button>
              </Form>
            )}
          </section>
        </div>
        <aside>
          <section className="pad">
            <h2>
              <UsersRound />
              {t.team}
            </h2>
            <p>
              {t.assignee || "Unassigned"} · {t.impact} impact · {t.urgency}{" "}
              urgency
            </p>
            {staff && active && t.state !== "Resolved" && (
              <>
                {t.state !== "Pending approval" && (
                  <Form save={send("assign")}>
                    <label>
                      Technician
                      <select name="technician" defaultValue={user.id}>
                        <Options items={user.agents} />
                      </select>
                    </label>
                    <button>{t.assignee ? "Reassign" : "Assign"}</button>
                  </Form>
                )}
                {t.state === "Assigned" && (
                  <div className="line">
                    {step("start", "Start work")}
                    {step("cancel", "Cancel ticket")}
                  </div>
                )}
                {t.state === "In progress" && (
                  <>
                    {t.team !== "Security" &&
                      step("wait", "Wait for requester")}
                    <Form save={send("transitions", { action: "resolve" })}>
                      <label>
                        Public resolution code
                        <input name="code" required maxLength={80} />
                      </label>
                      <button>Resolve</button>
                    </Form>
                  </>
                )}
                {user.role === "lead" && t.state !== "Waiting" && (
                  <details>
                    <summary>Change priority</summary>
                    <Form save={send("priority")}>
                      <Pair impact={t.impact} urgency={t.urgency} />
                      <button>Apply priority</button>
                    </Form>
                  </details>
                )}
              </>
            )}
          </section>
          <section className="pad">
            <h2>
              <Timer />
              Service targets
            </h2>
            {t.targets.map((x) => (
              <article key={x.kind + x.cycle}>
                <b>
                  {x.kind === "response"
                    ? "First response"
                    : "Resolution · " + x.cycle}
                </b>
                <small>Due {date(x.due)}</small>
                {x.breached ? (
                  <strong>Breached</strong>
                ) : x.completed ? (
                  "Met"
                ) : x.paused ? (
                  "Paused"
                ) : active ? (
                  "Pending"
                ) : (
                  "Ended"
                )}
                {x.completed && <small>Completed {date(x.completed)}</small>}
              </article>
            ))}
          </section>
        </aside>
      </div>
    </>
  );
}
