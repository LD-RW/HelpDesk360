import { useEffect, useState } from "react";
import {
  ArrowDownWideNarrow,
  ArrowUpRight,
  CheckCheck,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  CircleDashed,
  Clock3,
  FileSearch,
  Layers3,
  Plus,
  RefreshCw,
  Search,
  X,
} from "lucide-react";
import { date, type User, type Row, type Page } from "./api";
import { useData } from "./ui";

const groups = [
  ["all", "All tickets", Layers3],
  ["open", "Open", CircleDashed],
  ["waiting", "Waiting", Clock3],
  ["resolved", "Resolved", CheckCheck],
  ["escalated", "Escalated", CircleAlert],
] as const;
type Group = (typeof groups)[number][0];
type Result = Page<Row> & { counts: Record<Group, number> };
const states = [
  "Logged",
  "Pending approval",
  "Assigned",
  "In progress",
  "Waiting",
  "Resolved",
  "Closed",
  "Rejected",
  "Cancelled",
];
const sorts = {
  newest: "Newest first",
  oldest: "Oldest first",
  priority: "Priority first",
};
type Change = (values: Record<string, string>) => void;

function Toolbar({
  params,
  change,
}: {
  params: URLSearchParams;
  change: Change;
}) {
  const query = params.get("q") || "";
  const [term, setTerm] = useState(query);
  useEffect(() => setTerm(query), [query]);
  const sort = params.get("sort") || "newest";
  return (
    <div className="tools">
      <form
        role="search"
        onSubmit={(e) => {
          e.preventDefault();
          change({ q: term.trim() });
        }}
      >
        <button aria-label="Search tickets" title="Search tickets">
          <Search />
        </button>
        <input
          type="search"
          aria-label="Ticket title or ID"
          maxLength={140}
          value={term}
          placeholder="Search by title or HD-number"
          onChange={(e) => {
            setTerm(e.target.value);
            if (!e.target.value) change({ q: "" });
          }}
        />
        {term && (
          <button
            type="button"
            aria-label="Clear search"
            onClick={() => {
              setTerm("");
              change({ q: "" });
            }}
          >
            <X />
          </button>
        )}
      </form>
      <select
        aria-label="Status"
        value={params.get("state") || ""}
        onChange={(e) => change({ state: e.target.value })}
      >
        <option value="">All statuses</option>
        {states.map((s) => (
          <option key={s}>{s}</option>
        ))}
      </select>
      <select
        aria-label="Priority"
        value={params.get("priority") || ""}
        onChange={(e) => change({ priority: e.target.value })}
      >
        <option value="">All priorities</option>
        {["P1", "P2", "P3", "P4"].map((s) => (
          <option key={s}>{s}</option>
        ))}
      </select>
      <label className="order">
        <ArrowDownWideNarrow aria-hidden />
        <select
          aria-label="Sort tickets"
          value={sort}
          onChange={(e) => change({ sort: e.target.value })}
        >
          {Object.entries(sorts).map(([key, name]) => (
            <option value={key} key={key}>
              {name}
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}

function TicketRow({
  ticket: t,
  open,
}: {
  ticket: Row;
  open: (id: number) => void;
}) {
  const overdue = t.due && Date.parse(t.due) <= Date.now();
  return (
    <button className="gridrow" onClick={() => open(t.id)}>
      <span className="subject">
        <b>{t.title}</b>
        <small>
          HD-{t.id} · {t.category}
          {t.escalated && <strong> · Escalated</strong>}
        </small>
      </span>
      <span className={"status " + t.state.split(" ")[0]}>{t.state}</span>
      <span className={"badge " + t.priority}>{t.priority}</span>
      <span className="assignee">{t.assignee || "Unassigned"}</span>
      <span className={overdue ? "late" : ""}>
        {t.due ? (
          <>
            <Clock3 aria-hidden />
            {date(t.due)}
          </>
        ) : t.state === "Waiting" ? (
          "Paused"
        ) : (
          "—"
        )}
      </span>
      <ChevronRight className="chev" aria-hidden />
    </button>
  );
}

export function Queue({
  user,
  open,
  create,
  params,
  change,
}: {
  user: User;
  open: (id: number) => void;
  create: () => void;
  params: URLSearchParams;
  change: Change;
}) {
  const [refresh, setRefresh] = useState(0);
  const group = params.get("group") || "all";
  const page = Number(params.get("page") || 1);
  const path =
    (["technician", "lead"].includes(user.role)
      ? "queues/" + user.team
      : "tickets") +
    "?" +
    params.toString() +
    "&v=" +
    refresh;
  const { value: data, loading } = useData<Result>(path);
  const filtered = ["q", "state", "priority", "group"].some((key) =>
    params.has(key),
  );
  const title =
    user.role === "requester"
      ? "My tickets"
      : user.role === "approver"
        ? "Change requests"
        : "Ticket queue";
  const reset = () =>
    change({ q: "", state: "", priority: "", group: "", sort: "" });
  return (
    <>
      <div className="heading">
        <h1>{title}</h1>
        <div className="line">
          <button
            className="ghost refresh"
            aria-label="Refresh tickets"
            title="Refresh tickets"
            onClick={() => setRefresh(refresh + 1)}
          >
            <RefreshCw />
          </button>
          {user.role === "requester" && (
            <button onClick={create}>
              <Plus />
              New ticket
            </button>
          )}
        </div>
      </div>
      <div className="groups" role="group" aria-label="Ticket groups">
        {groups.map(([key, label, Icon]) => (
          <button
            key={key}
            className={"summary " + key}
            aria-pressed={group === key}
            onClick={() =>
              change({
                group: key === "all" || group === key ? "" : key,
                state: "",
              })
            }
          >
            <span className="symbol">
              <Icon />
            </span>
            <span>
              {label}
              <b>{data?.counts[key].toLocaleString() ?? "—"}</b>
            </span>
          </button>
        ))}
      </div>
      <section className="queue">
        <Toolbar params={params} change={change} />
        {filtered && (
          <div className="selection">
            <span role="status">
              {data
                ? data.count +
                  (data.count === 1 ? " matching ticket" : " matching tickets")
                : "Searching…"}
              {params.get("q") && " for “" + params.get("q") + "”"}
            </span>
            <button className="link" onClick={reset}>
              <X />
              Reset filters
            </button>
          </div>
        )}
        {!data ? (
          <div className="pad">
            {loading}
            {page > 1 && (
              <button className="link" onClick={() => change({ page: "1" })}>
                First page
              </button>
            )}
          </div>
        ) : !data.count ? (
          <div className="empty">
            <FileSearch />
            <h2>{filtered ? "No matching tickets" : "No tickets yet"}</h2>
            {filtered ? (
              <button className="link" onClick={reset}>
                Show all tickets
              </button>
            ) : user.role === "requester" ? (
              <button className="link" onClick={create}>
                Create your first ticket <ArrowUpRight />
              </button>
            ) : (
              "New requests will appear here."
            )}
          </div>
        ) : (
          <>
            <div className="gridrow labels" aria-hidden>
              <span>Ticket</span>
              <span>Status</span>
              <span>Priority</span>
              <span>Assignee</span>
              <span>Next deadline</span>
            </div>
            {data.results.map((t) => (
              <TicketRow key={t.id} ticket={t} open={open} />
            ))}
            <footer>
              <span>
                {data.count} results · Page {page} of {data.pages}
              </span>
              <div className="line">
                <button
                  className="ghost"
                  aria-label="Previous page"
                  disabled={page <= 1}
                  onClick={() => change({ page: String(page - 1) })}
                >
                  <ChevronLeft />
                </button>
                <button
                  className="ghost"
                  aria-label="Next page"
                  disabled={page >= data.pages}
                  onClick={() => change({ page: String(page + 1) })}
                >
                  <ChevronRight />
                </button>
              </div>
            </footer>
          </>
        )}
      </section>
    </>
  );
}
