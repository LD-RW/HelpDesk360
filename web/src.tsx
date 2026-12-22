import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import {
  BookOpen,
  TicketCheck,
  Inbox,
  ChartNoAxesCombined,
  LogOut,
  Search,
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
import { Detail, Queue, NewTicket } from "./tickets";
import "./style.css";

function Knowledge({ user }: { user: User }) {
  const [q, search] = useState(""),
    [revision, set] = useState(0);
  return (
    <>
      <h1>Knowledge base</h1>
      <section className="pad">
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
              <summary>{a.title}</summary>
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
                Open tickets<b>{value.open}</b>
                <small>Of {value.total} tickets</small>
              </div>
              <div>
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
                  <small>
                    {s.met} met · {s.missed} missed
                  </small>
                </div>
              ))}
              <div>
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
        <h2>Audit log</h2>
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
  const [view, set] = useState(
    user.role === "manager" ? "Overview" : "Tickets",
  );
  const [id, select] = useState(0);
  const [submitted, created] = useState(false);
  const nav = (page: string) => {
    set(page);
    created(false);
    window.scrollTo(0, 0);
  };
  const open = (id: number) => {
    select(id);
    nav("Detail");
  };
  const items = [
    { name: "Tickets", Icon: TicketCheck },
    { name: "Knowledge base", Icon: BookOpen },
    { name: "Inbox", Icon: Inbox },
  ];
  if (user.role === "manager")
    items.unshift({ name: "Overview", Icon: ChartNoAxesCombined });
  return (
    <>
      <header>
        <div className="bar">
          <Brand />
          <nav>
            {items.map(({ name, Icon }) => (
              <button
                key={name}
                aria-current={
                  name === view ||
                  (name === "Tickets" && ["Detail", "New"].includes(view))
                    ? "page"
                    : undefined
                }
                onClick={() => nav(name)}
              >
                <Icon />
                {name}
              </button>
            ))}
          </nav>
          <div className="line">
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
      <main className="desk">
        <div className="eyebrow">
          University IT ·{" "}
          {user.teams.find((t) => t.id === user.team)?.name || "Service desk"}
        </div>
        {!categories ? (
          loading
        ) : view === "New" ? (
          <NewTicket
            categories={categories}
            back={() => nav("Tickets")}
            open={(i) => {
              open(i);
              created(true);
            }}
          />
        ) : view === "Detail" ? (
          <Detail
            user={user}
            id={id}
            back={() => nav("Tickets")}
            submitted={submitted}
          />
        ) : view === "Knowledge base" ? (
          <Knowledge user={user} />
        ) : view === "Overview" ? (
          <Dashboard user={user} categories={categories} open={open} />
        ) : view === "Inbox" ? (
          <>
            <h1>Inbox</h1>
            <section className="pad">
              <List<Notice>
                path="inbox"
                empty="No notifications yet."
                render={(m) => (
                  <article key={m.ticket + m.reason}>
                    <button className="link" onClick={() => open(m.ticket)}>
                      HD-{m.ticket} · {m.reason}
                    </button>
                    <small>{date(m.sent)}</small>
                  </article>
                )}
              />
            </section>
          </>
        ) : (
          <Queue user={user} open={open} create={() => nav("New")} />
        )}
        <small>All times shown in Amman · Fictional pilot data only</small>
      </main>
    </>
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
