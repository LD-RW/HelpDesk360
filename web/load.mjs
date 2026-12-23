// Local synthetic run only. The gateway and certificate are fixed to the pilot.
import { chromium } from "playwright";
import { readFileSync } from "node:fs";
import { request } from "node:https";
const password = readFileSync("../.env", "utf8").match(
  /^DEMO_PASSWORD=(.+)$/m,
)[1];
const ca = readFileSync("../.private/cert/local.crt");
const origin = "https://localhost:8443";
const browser = await chromium.launch();
async function session(name) {
  const context = await browser.newContext({ ignoreHTTPSErrors: true });
  const page = await context.newPage();
  await page.goto(origin + "/auth/login");
  await page.locator("#username").fill(name);
  await page.locator("#password").fill(password);
  await page.locator("#kc-login").click();
  await page.getByRole("navigation").waitFor();
  const cookies = await context.cookies(origin);
  const headers = {
    Cookie: cookies.map((c) => c.name + "=" + c.value).join("; "),
    "X-CSRFToken": cookies.find((c) => c.name === "csrftoken").value,
    Origin: origin,
  };
  const me = await (await context.request.get(origin + "/api/me")).json();
  const categories = await (
    await context.request.get(origin + "/api/categories")
  ).json();
  await context.close();
  return {
    headers,
    team: me.team,
    category: categories.find((c) => c.name === "Network").id,
  };
}
function hit(path, session, body) {
  const start = performance.now();
  return new Promise((resolve) => {
    const done = (ok) => resolve(ok ? performance.now() - start : Infinity);
    const req = request(
      origin + path,
      {
        ca,
        agent: false,
        method: body ? "POST" : "GET",
        headers: { ...session.headers, "Content-Type": "application/json" },
        timeout: 10000,
      },
      (res) => {
        res.on("end", () => done(res.statusCode === (body ? 201 : 200)));
        res.on("error", () => done(false));
        res.resume();
      },
    );
    req.on("error", () => done(false));
    req.on("timeout", () => req.destroy());
    req.end(body ? JSON.stringify(body) : undefined);
  });
}
async function burst(label, fn) {
  const times = (
    await Promise.all(Array.from({ length: 200 }, (_, i) => fn(i)))
  ).sort((a, b) => a - b);
  const successes = times.filter((t) => t < 2000).length;
  const errors = times.filter((t) => !Number.isFinite(t)).length;
  console.log(
    label,
    "under 2s",
    successes,
    "of 200, errors",
    errors,
    "p95 ms",
    Math.round(times[189]),
  );
  if (successes < 190 || errors) process.exitCode = 1;
}
try {
  const student = await session("student"),
    tech = await session("tech-1");
  await burst("create", (i) =>
    hit("/api/tickets", student, {
      title: "Synthetic intake " + i,
      description: "Campus link test",
      impact: "Low",
      urgency: "Low",
      category: student.category,
    }),
  );
  await burst("queue", () => hit("/api/queues/" + tech.team, tech));
} finally {
  await browser.close();
}
