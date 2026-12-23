import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import {
  BookOpen,
  TicketCheck,
  Inbox,
  ChartNoAxesCombined,
  LogOut,
  Search,
  ArrowUpRight,
  BookOpenText,
  Landmark,
  CircleHelp,
  ChevronRight,
  BellRing,
  Mail,
  Star,
  Timer,
  Ticket,
  History,
} from "lucide-react";
import { Brand, Welcome, Form, List, Options, useData } from "./ui";
import {
  api,
  date,
  Failure,
  csrf,
  type Article,
  type Audit,
  type Item,
  type Notice,
  type Stats,
  type User,
} from "./api";
import { Queue } from "./queue";
import { Detail, NewTicket } from "./tickets";
import "./style.css";

function Knowledge({ user }: { user: User }) {
  const [q, search] = useState(""),
    [revision, set] = useState(0);
  return (
    <>
      <h1>Knowledge base</h1>
      <section className="pad knowledge">
        <Form save={async (f) => search(String(f.get("q")))}>
          <div className="filters">
            <label>
              Search articles
              <input
                name="q"
                type="search"
                maxLength={140}
                placeholder="Try Wi-Fi"
              />
            </label>
            <button>
              <Search />
              Search
            </button>
          </div>
        </Form>
        {["lead", "technician"].includes(user.role) && (
          <details key={revision}>
            <summary>New article</summary>
            <Form
              save={async (f) => {
                await api("articles", f);
                search("");
                set(revision + 1);
              }}
            >
              <label>
                Title
                <input name="title" required maxLength={140} />
              </label>
              <label>
                Article
                <textarea name="body" required maxLength={12000} />
              </label>
              <small>Visible to everyone. Remove private information.</small>
              <button>Publish</button>
            </Form>
          </details>
        )}
        <List<Article>
          path={"articles?q=" + encodeURIComponent(q)}
          key={revision + ":" + q}
          empty="No matching articles."
          render={(a) => (
            <details key={a.id}>
              <summary>
                <BookOpen />
                {a.title}
              </summary>
              <p>{a.body}</p>
              <small>Published by {a.author}</small>
            </details>
          )}
        />
      </section>
    </>
  );
}

function Dashboard({
  user,
  categories,
  open,
}: {
  user: User;
  categories: Item[];
  open: (id: number) => void;
}) {
  const [filters, set] = useState("");
  const { value, loading } = useData<Stats>("dashboard?" + filters);
  return (
    <>
      <h1>Service overview</h1>
      <section className="pad">
        <Form
          save={async (f) => {
            const params = new URLSearchParams();
            f.forEach((v, k) => {
              if (v) params.set(k, String(v));
            });
            set(params.toString());
          }}
        >
          <div className="filters">
            <label>
              Team
              <select name="team">
                <option value="">All teams</option>
                <Options items={user.teams} />
              </select>
            </label>
            <label>
              Category
              <select name="category">
                <option value="">All categories</option>
                <Options items={categories} />
              </select>
            </label>
            <label>
              Week containing
              <input type="date" name="week" />
            </label>
            <button>Apply filters</button>
          </div>
        </Form>
        {value ? (
          <>
            <div className="metrics">
              <div>
                <Ticket />
                Open tickets<b>{value.open}</b>
                <small>Of {value.total} tickets</small>
              </div>
              <div>
                <Timer />
                Mean backlog age<b>{value.age_hours} h</b>
              </div>
              {Object.entries(value.sla).map(([name, s]) => (
                <div key={name}>
                  {name === "response" ? "Response" : "Resolution"} SLA
                  <b>
                    {s.met + s.missed
                      ? Math.round((100 * s.met) / (s.met + s.missed)) + "%"
                      : "—"}
                  </b>
                  <progress
                    aria-label={name + " compliance"}
                    max={s.met + s.missed || 1}
                    value={s.met}
                  />
                  <small>
                    {s.met} met · {s.missed} missed
                  </small>
                </div>
              ))}
              <div>
                <Star />
                Satisfaction<b>{value.satisfaction?.toFixed(1) ?? "—"}/5</b>
                <small>{value.ratings} ratings</small>
              </div>
            </div>
            <small>
              Tickets grouped by creation week from Monday. SLA excludes pending
              targets.
            </small>
          </>
        ) : (
          loading
        )}
      </section>
      <section className="pad">
        <h2>
          <History />
          Audit log
        </h2>
        <List<Audit>
          key={filters}
          path={"audit?" + filters}
          empty="No activity in this selection."
          render={(a) => (
            <article
              key={a.at + a.ticket + a.action + JSON.stringify(a.details)}
            >
              <button className="link" onClick={() => open(a.ticket)}>
                HD-{a.ticket} · {a.action}
              </button>{" "}
              {a.actor} · {date(a.at)}
              <small>
                {Object.entries(a.details)
                  .map(([k, v]) => k + " " + v)
                  .join(" · ")}
              </small>
            </article>
          )}
        />
      </section>
    </>
  );
}

function Desk({ user }: { user: User }) {
  const { value: categories, loading } = useData<Item[]>("categories");
  const home = user.role === "manager" ? "Overview" : "Tickets";
  const [route, setRoute] = useState(location.hash);
  const [submitted, created] = useState<number | null>(null);
  const [screen, query] = route.slice(1).split("?");
  const [name, number] = screen.split("/");
  const id = Number(number);
  const view =
    (name === "Detail" && Number.isSafeInteger(id) && id > 0) ||
    (name === "New" && user.role === "requester") ||
    (name === "Overview" && user.role === "manager") ||
    ["Tickets", "Knowledge", "Inbox"].includes(name)
      ? name
      : home;
  const queue = new URLSearchParams(query);
  const nav = (target: string) => {
    location.hash = target;
    // Keep successive filter changes in sync before hashchange fires.
    setRoute(location.hash);
  };
  const open = (ticket: number) =>
    nav("Detail/" + ticket + (view === "Tickets" && query ? "?" + query : ""));
  const back = () => nav("Tickets" + (query ? "?" + query : ""));
  const change = (values: Record<string, string>) => {
    const next = new URLSearchParams(queue);
    next.delete("page");
    for (const [key, value] of Object.entries(values))
      value ? next.set(key, value) : next.delete(key);
    nav("Tickets" + (next.size ? "?" + next : ""));
  };
  useEffect(() => {
    const update = () => {
      setRoute(location.hash);
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  useEffect(() => {
    if (view !== "Detail") created(null);
    document.title =
      (view === "Detail"
        ? "HD-" + id
        : view === "Knowledge"
          ? "Knowledge base"
          : view) + " · HelpDesk360";
  }, [view, id]);
  const items = [
    { name: "Tickets", label: "Tickets", Icon: TicketCheck },
    { name: "Knowledge", label: "Knowledge base", Icon: BookOpen },
    { name: "Inbox", label: "Inbox", Icon: Inbox },
  ];
  if (user.role === "manager")
    items.unshift({
      name: "Overview",
      label: "Overview",
      Icon: ChartNoAxesCombined,
    });
  const section = ["Detail", "New"].includes(view) ? "Tickets" : view;
  const team =
    user.teams.find((t) => t.id === user.team)?.name || "University IT";
  return (
    <div className="shell">
      <a
        className="skip"
        href="#workspace"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById("workspace")?.focus();
        }}
      >
        Skip to content
      </a>
      <header className="sidebar">
        <Brand />
        <div className="eyebrow">Workspace</div>
        <nav aria-label="Workspace">
          {items.map(({ name, label, Icon }) => (
            <button
              key={name}
              aria-current={section === name ? "page" : undefined}
              onClick={() => nav(name)}
            >
              <Icon />
              {label}
            </button>
          ))}
        </nav>
        <div className="sidefoot">
          <a href="/docs/" className="manual">
            <BookOpenText />
            Documentation
            <ArrowUpRight />
          </a>
          <div className="profile">
            <span className="avatar">{user.name.slice(0, 1)}</span>
            <span>
              {user.name}
              <small>{user.role}</small>
            </span>
            <form action="/auth/logout" method="post">
              <input type="hidden" name="csrfmiddlewaretoken" value={csrf()} />
              <button aria-label="Sign out" title="Sign out">
                <LogOut />
              </button>
            </form>
          </div>
        </div>
      </header>
      <div className="canvas">
        <div className="context">
          <span>
            <Landmark />
            {team}
            <ChevronRight />
            {section === "Knowledge" ? "Knowledge base" : section}
          </span>
          <a href="/docs/" title="Documentation">
            <CircleHelp />
            Help
          </a>
        </div>
        <main className="desk" id="workspace" tabIndex={-1}>
          {!categories ? (
            loading
          ) : view === "New" ? (
            <NewTicket
              categories={categories}
              back={back}
              open={(ticket) => {
                created(ticket);
                open(ticket);
              }}
            />
          ) : view === "Detail" ? (
            <Detail
              key={id}
              user={user}
              id={id}
              back={back}
              submitted={submitted === id}
            />
          ) : view === "Knowledge" ? (
            <Knowledge user={user} />
          ) : view === "Overview" ? (
            <Dashboard user={user} categories={categories} open={open} />
          ) : view === "Inbox" ? (
            <>
              <h1>Inbox</h1>
              <section className="pad inbox">
                <List<Notice>
                  path="inbox"
                  empty="No notifications yet."
                  render={(m) => (
                    <article key={m.ticket + m.reason}>
                      <span className="symbol">
                        {m.reason.includes("breach") ? <BellRing /> : <Mail />}
                      </span>
                      <div>
                        <button className="link" onClick={() => open(m.ticket)}>
                          HD-{m.ticket} · {m.reason}
                        </button>
                        <small>{date(m.sent)}</small>
                      </div>
                    </article>
                  )}
                />
              </section>
            </>
          ) : (
            <Queue
              user={user}
              open={open}
              create={() => nav("New" + (query ? "?" + query : ""))}
              params={queue}
              change={change}
            />
          )}
          <small className="zone">
            Times in Amman · Fictional pilot data only
          </small>
        </main>
      </div>
    </div>
  );
}
function App() {
  const [user, set] = useState<User | null>(),
    [error, fail] = useState(false);
  useEffect(() => {
    api<User>("me")
      .then(set)
      .catch((e) => {
        if (e instanceof Failure && e.status === 401) set(null);
        else fail(true);
      });
  }, []);
  return error ? (
    <main className="empty">
      Service unavailable. <a href="/">Retry</a>
    </main>
  ) : user === undefined ? (
    <main className="empty">Opening service desk…</main>
  ) : user ? (
    <Desk user={user} />
  ) : (
    <Welcome />
  );
}
createRoot(document.getElementById("root")!).render(<App />);
