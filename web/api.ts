export type Item = { id: number; name: string };
export type User = Item & {
  role: string;
  team: number | null;
  teams: Item[];
  agents: Item[];
};
export type Row = {
  id: number;
  title: string;
  team: string;
  category: string;
  priority: string;
  state: string;
  created: string;
  assignee: string | null;
  version: number;
  escalated: boolean;
  due: string | null;
};
export type Ticket = Row & {
  description: string;
  impact: string;
  urgency: string;
  decision: string;
  change: boolean;
  code: string;
  cutoff: string | null;
  score: number | null;
  targets: {
    kind: string;
    cycle: number;
    due: string;
    completed: string | null;
    breached: string | null;
    paused: string | null;
  }[];
  files: Item[];
  comments: {
    author: string;
    created: string;
    body: string;
    internal: boolean;
  }[];
};
export type Page<T> = { count: number; pages: number; results: T[] };
export type Stats = {
  total: number;
  open: number;
  age_hours: number;
  satisfaction: number | null;
  ratings: number;
  sla: Record<string, { met: number; missed: number }>;
};
export type Audit = {
  actor: string;
  action: string;
  ticket: number;
  at: string;
  details: Record<string, string | number>;
};
export type Article = {
  id: number;
  title: string;
  body: string;
  author: string;
};
export type Notice = { ticket: number; reason: string; sent: string };

export function csrf() {
  return (
    document.cookie
      .split("; ")
      .find((c) => c.startsWith("csrftoken="))
      ?.slice(10) ?? ""
  );
}
export function date(value: string | null) {
  return value
    ? new Date(value).toLocaleString("en-GB", {
        timeZone: "Asia/Amman",
        day: "numeric",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "—";
}
export class Failure extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}
function explain(value: unknown): string {
  if (Array.isArray(value)) return value.map(explain).join(" ");
  if (value && typeof value === "object")
    return Object.entries(value)
      .map(
        ([k, v]) =>
          (["detail", "non_field_errors"].includes(k) ? "" : k + " · ") +
          explain(v),
      )
      .join(" ");
  return String(value);
}
export async function api<T>(
  path: string,
  data?: FormData | object,
): Promise<T> {
  const init: RequestInit = {};
  if (data) {
    const form = data instanceof FormData;
    init.method = "POST";
    init.headers = {
      "X-CSRFToken": csrf(),
      ...(!form ? { "Content-Type": "application/json" } : {}),
    };
    init.body = form ? data : JSON.stringify(data);
  }
  const res = await fetch("/api/" + path, {
    ...init,
    signal: AbortSignal.timeout(20000),
  });
  if (!res.ok) {
    const error = await res.json().catch(() => null);
    throw new Failure(
      res.status,
      error?.error
        ? explain(error.error)
        : res.status === 413
          ? "Files exceed the upload limit."
          : "Service unavailable. Please try again.",
    );
  }
  return res.json();
}
