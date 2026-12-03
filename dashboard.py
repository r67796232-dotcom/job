import json
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def database_path():
    configured = Path(os.getenv("DB_PATH", "jobs.sqlite3"))
    if os.getenv("VERCEL") and not configured.is_absolute():
        return Path(tempfile.gettempdir()) / configured.name
    return configured


OUTPUT = Path(__file__).with_name("jobs_dashboard.html")


def load_jobs():
    database = database_path()
    if not database.is_file():
        raise FileNotFoundError(
            f"Job database not found: {database}. Run main.py first."
        )

    with closing(sqlite3.connect(database)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT source, title, company, location, workplace, salary,
                   job_type, posted, url
            FROM jobs
            ORDER BY CASE WHEN posted = '' THEN 1 ELSE 0 END, posted DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def render_dashboard(jobs):
    data = json.dumps(jobs, ensure_ascii=True)
    data = data.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return PAGE.replace("__JOBS_DATA__", data)


PAGE = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Worldwide IT Job Alerts - Dashboard</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #172033;
      --muted: #667085;
      --line: #e4e8ef;
      --blue: #2457d6;
      --background: #f4f6fb;
      --surface: #fff;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      background: var(--background);
      color: var(--ink);
      font: 15px/1.5 "Segoe UI", Arial, sans-serif;
    }

    main {
      width: min(100% - 32px, 1240px);
      margin: 0 auto;
      padding: 28px 0 48px;
    }

    .top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 20px;
    }

    h1 { margin: 0 0 4px; font-size: clamp(24px, 4vw, 32px); line-height: 1.2; }
    .subtitle { margin: 0; color: var(--muted); }
    .badge { flex: 0 0 auto; padding: 7px 12px; border-radius: 999px; background: #e8efff; color: #2148a8; font-weight: 600; }

    .stats {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 180px), 1fr));
      gap: 12px;
      margin: 18px 0;
    }

    .stat, .panel, .job-card {
      border: 1px solid var(--line);
      border-radius: 12px;
      background: var(--surface);
      box-shadow: 0 2px 8px #17203308;
    }

    .stat { padding: 16px; }
    .stat-label { color: var(--muted); font-size: 13px; }
    .stat-value { margin-top: 2px; font-size: 26px; font-weight: 700; }

    .note {
      margin: 0 0 16px;
      padding: 12px 14px;
      border: 1px solid #f5df9a;
      border-radius: 9px;
      background: #fff8e6;
      color: #664d03;
    }

    .panel { padding: 16px; }
    .toolbar {
      display: grid;
      grid-template-columns: minmax(0, 1fr) repeat(2, minmax(150px, 210px));
      gap: 10px;
      margin-bottom: 12px;
    }

    input, select {
      width: 100%;
      min-width: 0;
      min-height: 42px;
      padding: 9px 11px;
      border: 1px solid #d5dae3;
      border-radius: 8px;
      background: var(--surface);
      color: var(--ink);
      font: inherit;
    }

    input:focus, select:focus, a:focus-visible {
      outline: 3px solid #9bb8ff;
      outline-offset: 2px;
    }

    .result-count { margin: 0 0 12px; color: var(--muted); font-size: 13px; }
    .job-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 22px; }
    .job-card {
      min-width: 0;
      padding: 18px;
      border-color: #cbd5e1;
      box-shadow: 0 5px 16px #17203314;
    }
    .job-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
    .job-title { min-width: 0; margin: 0; overflow-wrap: anywhere; font-size: 17px; line-height: 1.35; }
    .source-badge { flex: 0 0 auto; padding: 3px 8px; border-radius: 999px; background: #f0f2f6; color: #465166; font-size: 12px; }
    .company { margin: 5px 0 12px; color: var(--muted); overflow-wrap: anywhere; }
    .details { display: grid; gap: 7px; margin: 0; }
    .detail { display: grid; grid-template-columns: 90px minmax(0, 1fr); gap: 8px; }
    .detail dt { color: var(--muted); }
    .detail dd { min-width: 0; margin: 0; overflow-wrap: anywhere; }
    .job-link { display: inline-block; margin-top: 14px; color: var(--blue); font-weight: 600; text-decoration: none; }
    .job-link:hover { text-decoration: underline; }
    .empty { grid-column: 1 / -1; padding: 26px; border: 1px dashed var(--line); border-radius: 10px; color: var(--muted); text-align: center; }

    @media (max-width: 700px) {
      main { width: min(100% - 24px, 1240px); padding-top: 20px; }
      .top { align-items: flex-start; flex-direction: column; }
      .toolbar { grid-template-columns: minmax(0, 1fr); }
      .panel { padding: 12px; }
      .job-grid { grid-template-columns: minmax(0, 1fr); gap: 14px; }
    }

    @media (max-width: 360px) {
      main { width: min(100% - 16px, 1240px); }
      .job-card { padding: 13px; }
      .detail { grid-template-columns: 76px minmax(0, 1fr); gap: 6px; }
    }
  </style>
</head>
<body>
  <main>
    <header class="top">
      <div>
        <h1>Worldwide IT Job Alerts</h1>
        <p class="subtitle">Saved listings from Remotive and Arbeitnow job feeds</p>
      </div>
      <span class="badge">Local dashboard · no email required</span>
    </header>

    <section class="stats" aria-label="Job listing summary">
      <article class="stat"><div class="stat-label">Saved listings</div><div class="stat-value" id="total">-</div></article>
      <article class="stat"><div class="stat-label">Job sources</div><div class="stat-value" id="sources">-</div></article>
      <article class="stat"><div class="stat-label">Salary disclosed</div><div class="stat-value" id="salaryCount">-</div></article>
    </section>

    <p class="note">The app's IT keyword filter is broad, so some saved listings may not be IT roles. Check the original listing for current details, eligibility, and salary.</p>

    <section class="panel" aria-label="Job listings">
      <div class="toolbar">
        <input id="search" type="search" placeholder="Search title, company, location..." aria-label="Search jobs">
        <select id="source" aria-label="Filter by source"><option value="">All sources</option></select>
        <select id="workplace" aria-label="Filter by work mode"><option value="">All work modes</option></select>
      </div>
      <p class="result-count" id="count" aria-live="polite"></p>
      <div class="job-grid" id="results"></div>
    </section>
  </main>

  <script>
    const jobs = __JOBS_DATA__;
    const byId = id => document.getElementById(id);
    const uniqueValues = key => [...new Set(jobs.map(job => job[key]).filter(Boolean))].sort();

    function populateSelect(id, values) {
      const select = byId(id);
      for (const value of values) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = value;
        select.append(option);
      }
    }

    function formatDate(value) {
      if (!value) return "Not provided";
      const date = new Date(value);
      return Number.isNaN(date.getTime()) ? "Not provided" : date.toLocaleDateString();
    }

    function createDetail(label, value) {
      const wrapper = document.createElement("div");
      wrapper.className = "detail";
      const term = document.createElement("dt");
      term.textContent = label;
      const description = document.createElement("dd");
      description.textContent = value || "Not specified";
      wrapper.append(term, description);
      return wrapper;
    }

    function createCard(job) {
      const card = document.createElement("article");
      card.className = "job-card";

      const heading = document.createElement("div");
      heading.className = "job-heading";
      const title = document.createElement("h2");
      title.className = "job-title";
      title.textContent = job.title || "Untitled role";
      const source = document.createElement("span");
      source.className = "source-badge";
      source.textContent = job.source || "Unknown source";
      heading.append(title, source);

      const company = document.createElement("p");
      company.className = "company";
      company.textContent = job.company || "Company not specified";

      const details = document.createElement("dl");
      details.className = "details";
      details.append(
        createDetail("Location", job.location),
        createDetail("Work mode", job.workplace),
        createDetail("Salary", job.salary),
        createDetail("Job type", job.job_type),
        createDetail("Posted", formatDate(job.posted))
      );

      card.append(heading, company, details);
      if (/^https?:\/\//i.test(job.url || "")) {
        const link = document.createElement("a");
        link.className = "job-link";
        link.href = job.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "View original listing";
        card.append(link);
      }
      return card;
    }

    function render() {
      const query = byId("search").value.trim().toLowerCase();
      const source = byId("source").value;
      const workplace = byId("workplace").value;
      const filtered = jobs.filter(job => {
        const searchable = Object.values(job).join(" ").toLowerCase();
        return (!source || job.source === source)
          && (!workplace || job.workplace === workplace)
          && (!query || searchable.includes(query));
      });

      byId("count").textContent = `Showing ${filtered.length.toLocaleString()} of ${jobs.length.toLocaleString()} listings`;
      const results = byId("results");
      const cards = document.createDocumentFragment();
      if (filtered.length === 0) {
        const empty = document.createElement("p");
        empty.className = "empty";
        empty.textContent = "No matching jobs. Try changing your search or filters.";
        cards.append(empty);
      } else {
        for (const job of filtered) cards.append(createCard(job));
      }
      results.replaceChildren(cards);
    }

    populateSelect("source", uniqueValues("source"));
    populateSelect("workplace", uniqueValues("workplace"));
    byId("total").textContent = jobs.length.toLocaleString();
    byId("sources").textContent = uniqueValues("source").length.toLocaleString();
    byId("salaryCount").textContent = jobs.filter(job => job.salary && job.salary !== "Not disclosed").length.toLocaleString();
    byId("search").addEventListener("input", render);
    byId("source").addEventListener("change", render);
    byId("workplace").addEventListener("change", render);
    render();
  </script>
</body>
</html>
"""


def main():
    jobs = load_jobs()
    OUTPUT.write_text(render_dashboard(jobs), encoding="utf-8")
    print(f"Dashboard created: {OUTPUT} ({len(jobs)} listings)")


if __name__ == "__main__":
    main()
