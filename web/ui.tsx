import { useState, useEffect, type ReactNode } from "react";
import { api, Failure, type Item, type Page } from "./api";
import { ArrowRight, Headset, ChevronRight, ChevronLeft } from "lucide-react";

export function Brand() {
  return (
    <strong className="brand">
      <span>
        <Headset aria-hidden />
      </span>
      HelpDesk<b>360</b>
    </strong>
  );
}
export function Welcome() {
  return (
    <main className="welcome">
      <section>
        <Brand />
        <div>
          <div className="eyebrow">University IT services</div>
          <h1>
            How can we
            <br /> help you?
          </h1>
          <p>
            Report a problem, track a request or find a solution in the
            knowledge base.
          </p>
          <a className="button" href="/auth/login">
            University sign in <ArrowRight aria-hidden />
          </a>
        </div>
        <a className="guide" href="/docs/">
          Documentation <ArrowRight />
        </a>
      </section>
      <div className="art" aria-hidden>
        <svg viewBox="0 0 600 710" preserveAspectRatio="xMidYMax slice">
          <circle cx="365" cy="291" r="187" fill="#ffb67b" />
          <path fill="#f68c56" d="M191 360h348a187 187 0 0 1-348 0" />
          <path
            fill="none"
            stroke="#276961"
            strokeWidth="3"
            d="M176 160q18 0 25 16q10-16 26-16m-6-23q14 0 20 12q8-12 20-12"
          />
          <path fill="#6ab5a2" d="M0 395Q100 320 240 385T600 330V710H0Z" />
          <path fill="#398679" d="M0 349Q160 340 340 449T600 380V710H0Z" />
          <path fill="#164746" d="M0 485h600v225H0z" />
          {[35, 80, 485, 555].map((x, i) => (
            <g key={x} fill="#124d47">
              <ellipse cx={x} cy={423} rx={23 + i * 3} ry={85 + i * 20} />
              <path
                stroke="#95cdb4"
                strokeWidth="3"
                d={`M${x} 530v-125m0 57l-14-21m14-9l12-24`}
              />
            </g>
          ))}
          <path
            fill="#f9e8bf"
            d="M139 520V351h285v169zM119 334l162-85 162 85z"
          />
          <path
            fill="#194e4a"
            d="M110 333h343v12H110zm16 19h311v9H126zm44-31 111-57 109 57z"
          />
          <circle fill="#ffbc82" cx="281" cy="299" r="13" />
          {[157, 209, 261, 313, 365].map((x) => (
            <path
              key={x}
              fill="#23665d"
              d={`M${x} 514v-106a20 20 0 0 1 40 0v106Z`}
            />
          ))}
          <path
            stroke="#f9e8bf"
            strokeWidth="8"
            d="M125 518h312m-327 17h342m-357 17h387"
          />
          <path fill="#387f70" d="M0 590Q140 520 400 610L600 520v190H0z" />
          <path fill="#ffcc95" d="M257 563h65L197 710H35z" />
          <path
            fill="#103e3e"
            d="M0 549Q110 552 151 612L0 708zM155 710Q395 572 600 604v106z"
          />
        </svg>
      </div>
    </main>
  );
}

export function useData<T>(path: string) {
  const [result, set] = useState<{ path: string; value?: T; error?: string }>();
  useEffect(() => {
    let active = true;
    api<T>(path)
      .then((value) => {
        if (active) set({ path, value });
      })
      .catch((e) => {
        if (active) {
          if (e instanceof Failure && e.status === 401) location.reload();
          else set({ path, error: e.message });
        }
      });
    return () => {
      active = false;
    };
  }, [path]);
  const current = result?.path === path ? result : null;
  return {
    value: current?.value,
    loading: current?.error ? (
      <p role="alert">{current.error}</p>
    ) : (
      <p role="status">Loading…</p>
    ),
  };
}

export function Form({
  save,
  children,
}: {
  save: (f: FormData) => Promise<void>;
  children: ReactNode;
}) {
  const [error, set] = useState(""),
    [busy, setBusy] = useState(false);
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        const data = new FormData(e.currentTarget);
        set("");
        setBusy(true);
        try {
          await save(data);
        } catch (e) {
          if (e instanceof Failure && e.status === 401) location.reload();
          set(e instanceof Error ? e.message : "Please try again.");
        } finally {
          setBusy(false);
        }
      }}
    >
      <fieldset disabled={busy}>{children}</fieldset>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}

export function Options({ items }: { items: Item[] }) {
  return items.map((i) => (
    <option key={i.id} value={i.id}>
      {i.name}
    </option>
  ));
}
export function Pair({
  impact = "Medium",
  urgency = "Medium",
}: {
  impact?: string;
  urgency?: string;
}) {
  return (
    <div className="pair">
      {["Impact", "Urgency"].map((name, i) => (
        <label key={name}>
          {name}
          <select name={name.toLowerCase()} defaultValue={i ? urgency : impact}>
            {["High", "Medium", "Low"].map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        </label>
      ))}
    </div>
  );
}

export function List<T>({
  path,
  render,
  empty,
}: {
  path: string;
  render: (value: T) => ReactNode;
  empty: string;
}) {
  const [page, set] = useState(1);
  const { value, loading } = useData<Page<T>>(
    path + (path.includes("?") ? "&" : "?") + "page=" + page,
  );
  return !value ? (
    loading
  ) : !value.count ? (
    <div className="empty">{empty}</div>
  ) : (
    <>
      <div>{value.results.map(render)}</div>
      <footer>
        <span>
          {value.count} results · Page {page} of {value.pages}
        </span>
        <div className="line">
          <button
            className="ghost"
            aria-label="Previous page"
            disabled={page <= 1}
            onClick={() => set(page - 1)}
          >
            <ChevronLeft />
          </button>
          <button
            className="ghost"
            aria-label="Next page"
            disabled={page >= value.pages}
            onClick={() => set(page + 1)}
          >
            <ChevronRight />
          </button>
        </div>
      </footer>
    </>
  );
}
