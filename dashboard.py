import json
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from job_filter import is_it, job_category
from job_locations import all_country_names, country_for_job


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
                   job_type, category, posted, url
            FROM jobs
            ORDER BY CASE WHEN posted = '' THEN 1 ELSE 0 END, posted DESC
            """
        ).fetchall()
    jobs = []
    for row in rows:
        job = dict(row)
        if is_it(job):
            job["display_category"] = job_category(job)
            job["country"] = country_for_job(job)
            jobs.append(job)
    return jobs


def render_dashboard(jobs):
    data = json.dumps(jobs, ensure_ascii=True)
    data = data.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    countries = json.dumps(all_country_names(), ensure_ascii=True)
    countries = countries.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return PAGE.replace("__JOBS_DATA__", data).replace("__COUNTRY_NAMES__", countries)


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
    .site-nav { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 28px; margin: 16px 0 22px; padding: 0 0 12px; border-bottom: 1px solid var(--line); }
    .nav-item { position: relative; }
    .nav-item summary { cursor: pointer; list-style: none; padding: 7px 0; color: #354052; font-weight: 500; }
    .nav-item summary::-webkit-details-marker { display: none; }
    .nav-item summary::after { content: "⌄"; margin-left: 6px; color: var(--muted); }
    .nav-menu {
      position: absolute;
      z-index: 10;
      top: calc(100% + 4px);
      left: 0;
      width: max-content;
      min-width: 220px;
      max-width: min(320px, calc(100vw - 24px));
      max-height: min(65vh, 360px);
      overflow: auto;
      padding: 7px;
      border: 1px solid var(--line);
      border-radius: 10px;
      background: var(--surface);
      box-shadow: 0 10px 28px #1720331f;
    }
    .nav-menu button {
      display: block;
      width: 100%;
      padding: 9px 10px;
      border: 0;
      border-radius: 6px;
      background: transparent;
      color: var(--ink);
      font: inherit;
      text-align: left;
      cursor: pointer;
    }
    .nav-menu button:hover { background: #f0f4fb; }
    .nav-menu p { margin: 5px 8px; color: var(--muted); }
    .post-job summary { padding: 8px 13px; border-radius: 8px; background: #087c9b; color: white; font-weight: 600; }
    .post-job summary::after { color: white; }
    .nav-item:last-child { margin-left: auto; }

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
      .site-nav { gap: 4px 18px; margin-top: 12px; }
      .nav-item:nth-last-child(-n+2) .nav-menu { right: 0; left: auto; }
      .nav-item:last-child { margin-left: 0; }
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

    <nav class="site-nav" aria-label="Main navigation">
      <details class="nav-item">
        <summary>Popular</summary>
        <div class="nav-menu">
          <button type="button" data-popular="recent">Recently posted</button>
          <button type="button" data-popular="remote">Remote roles</button>
          <button type="button" data-popular="salary">Salary disclosed</button>
        </div>
      </details>
      <details class="nav-item">
        <summary>Countries</summary>
        <div class="nav-menu" id="countryMenu"></div>
      </details>
      <details class="nav-item">
        <summary>Categories</summary>
        <div class="nav-menu" id="categoryMenu"></div>
      </details>
      <details class="nav-item">
        <summary>Tools</summary>
        <div class="nav-menu">
          <button type="button" id="focusSearch">Search listings</button>
          <button type="button" id="clearFilters">Clear all filters</button>
        </div>
      </details>
      <details class="nav-item">
        <summary>Blog</summary>
        <div class="nav-menu"><p>Tip: choose a category or location, then verify every detail on the original job listing.</p></div>
      </details>
      <details class="nav-item">
        <summary>About</summary>
        <div class="nav-menu"><p>This dashboard combines public listings from Remotive and Arbeitnow. Coverage is not exhaustive.</p></div>
      </details>
      <details class="nav-item post-job">
        <summary>+ Post a Job</summary>
        <div class="nav-menu"><p>This dashboard aggregates public feeds and does not accept job submissions. Submit jobs through the original job board.</p></div>
      </details>
    </nav>

    <section class="stats" aria-label="Job listing summary">
      <article class="stat"><div class="stat-label">Relevant IT roles</div><div class="stat-value" id="total">-</div></article>
      <article class="stat"><div class="stat-label">Countries/regions</div><div class="stat-value" id="countryCount">-</div></article>
      <article class="stat"><div class="stat-label">Job sources</div><div class="stat-value" id="sources">-</div></article>
      <article class="stat"><div class="stat-label">Salary disclosed</div><div class="stat-value" id="salaryCount">-</div></article>
    </section>

    <p class="note">Listings are filtered by job title and source category to reduce unrelated matches. Confirm the role, work arrangement, eligibility, and salary on the original listing.</p>

    <section class="panel" aria-label="Job listings">
      <div class="toolbar">
        <input id="search" type="search" placeholder="Search title, company, location..." aria-label="Search jobs">
        <select id="country" aria-label="Filter by country"><option value="">All countries</option></select>
        <select id="category" aria-label="Filter by IT category"><option value="">All IT categories</option></select>
      </div>
      <p class="result-count" id="count" aria-live="polite"></p>
      <div class="job-grid" id="results"></div>
    </section>
  </main>

  <script>
    const jobs = __JOBS_DATA__;
    const allCountryNames = __COUNTRY_NAMES__;
    const byId = id => document.getElementById(id);
    const uniqueValues = key => [...new Set(jobs.map(job => job[key]).filter(Boolean))].sort();
    const countryCounts = new Map();
    for (const job of jobs) {
      countryCounts.set(job.country, (countryCounts.get(job.country) || 0) + 1);
    }
    const countryOptions = [
      "India",
      ...allCountryNames.filter(country => country !== "India"),
      ...uniqueValues("country").filter(country => !allCountryNames.includes(country))
    ];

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

    function workArrangement(job) {
      return job.workplace === "Remote" ? "Remote" : "Not specified (check listing)";
    }

    let activePopular = "";
    const activePopularLabels = {
      recent: "posted in the last 7 days",
      remote: "remote only",
      salary: "salary disclosed"
    };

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
        createDetail("Category", job.display_category),
        createDetail("Country", job.country),
        createDetail("Location", job.location),
        createDetail("Work mode", workArrangement(job)),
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
      const country = byId("country").value;
      const category = byId("category").value;
      const recentCutoff = Date.now() - 7 * 24 * 60 * 60 * 1000;
      const filtered = jobs.filter(job => {
        const searchable = Object.values(job).join(" ").toLowerCase();
        const postedAt = job.posted ? new Date(job.posted).getTime() : NaN;
        return (!country || job.country === country)
          && (!category || job.display_category === category)
          && (activePopular !== "recent" || (Number.isFinite(postedAt) && postedAt >= recentCutoff))
          && (activePopular !== "remote" || workArrangement(job) === "Remote")
          && (activePopular !== "salary" || (job.salary && job.salary !== "Not disclosed"))
          && (!query || searchable.includes(query));
      });

      const activeLabel = activePopular ? ` · ${activePopularLabels[activePopular]}` : "";
      byId("count").textContent = `Showing ${filtered.length.toLocaleString()} of ${jobs.length.toLocaleString()} relevant IT listings${activeLabel}`;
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

    function addMenuButton(menu, label, action) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.addEventListener("click", () => {
        action();
        menu.closest("details").open = false;
      });
      menu.append(button);
    }

    function populateCountryMenu() {
      const menu = byId("countryMenu");
      for (const country of countryOptions) {
        const count = countryCounts.get(country) || 0;
        addMenuButton(menu, `${country} (${count})`, () => {
          byId("country").value = country;
          render();
        });
      }
    }

    function populateCountrySelect() {
      const select = byId("country");
      for (const country of countryOptions) {
        const option = document.createElement("option");
        option.value = country;
        option.textContent = `${country} (${countryCounts.get(country) || 0})`;
        select.append(option);
      }
    }

    function populateCategoryMenu() {
      const menu = byId("categoryMenu");
      for (const category of uniqueValues("display_category")) {
        const count = jobs.filter(job => job.display_category === category).length;
        addMenuButton(menu, `${category} (${count})`, () => {
          byId("category").value = category;
          render();
        });
      }
    }

    populateCountrySelect();
    populateSelect("category", uniqueValues("display_category"));
    populateCountryMenu();
    populateCategoryMenu();
    byId("total").textContent = jobs.length.toLocaleString();
    byId("countryCount").textContent = uniqueValues("country").length.toLocaleString();
    byId("sources").textContent = uniqueValues("source").length.toLocaleString();
    byId("salaryCount").textContent = jobs.filter(job => job.salary && job.salary !== "Not disclosed").length.toLocaleString();
    byId("search").addEventListener("input", render);
    byId("country").addEventListener("change", render);
    byId("category").addEventListener("change", render);
    document.querySelectorAll("[data-popular]").forEach(button => {
      button.addEventListener("click", () => {
        const filter = button.dataset.popular;
        activePopular = activePopular === filter ? "" : filter;
        render();
        button.closest("details").open = false;
      });
    });
    byId("focusSearch").addEventListener("click", () => {
      byId("search").focus();
      byId("focusSearch").closest("details").open = false;
    });
    byId("clearFilters").addEventListener("click", () => {
      byId("search").value = "";
      byId("country").value = "";
      byId("category").value = "";
      activePopular = "";
      render();
      byId("clearFilters").closest("details").open = false;
    });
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
