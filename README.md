# Worldwide IT Job Alert — Email

Daily email digest for new IT listings. Includes fresher and experienced opportunities where the source provides them.

## Sources and coverage
- Remotive public API: remote listings only. The provider requests attribution and links to each original Remotive job page. Its public feed can be delayed.
- Arbeitnow public API: general job listings, particularly useful for Germany/Europe.
- These feeds do NOT cover every employer or every country. This is a multi-source alert, not a guarantee of every job worldwide. Salary, seniority and eligibility may be missing; check each original listing.

## Setup (Windows)
1. Install Python 3.10 or newer.
2. Extract the ZIP.
3. Copy `.env.example` to a file named `.env`.
4. Edit `.env`: set sender email, recipient email and SMTP credentials.
5. Double-click `run_once.bat` to install dependencies and test a first run.

## Local dashboard
After running the job scanner, create or refresh the searchable dashboard:
`.\.venv\Scripts\python.exe dashboard.py`

Open `jobs_dashboard.html` in a browser. The dashboard adapts to mobile, tablet, and desktop screens; use its country and IT-category filters, navigation menus, and search to find listings. The country selector lists all ISO countries with India first and shows the number of matching jobs. Country comes from the listing location, known city, or source URL; unavailable locations are labeled rather than guessed. Jobs are matched using their title and source category rather than broad description keywords, reducing unrelated results. The generated HTML and local job database are not included in Git.

## Web app entrypoint
For WSGI-compatible Python hosts, use `main:app` as the application entrypoint. The dashboard is served at `/`; `/health` is available for health checks. If no local job database exists, the first dashboard request fetches listings and initializes it. On Vercel, SQLite uses `/tmp` because the deployment filesystem is read-only; that temporary database is not durable across instance restarts.

## Gmail SMTP
Use a Google App Password, not your normal Gmail password. Google requires 2-Step Verification before creating an App Password. If you use another provider, update SMTP_HOST, SMTP_PORT, SMTP_USER and SMTP_PASSWORD to its SMTP settings. Never share or upload `.env`.

## Run daily on Windows
Open Task Scheduler > Create Basic Task:
- Name: Worldwide IT Job Alert
- Trigger: Daily (choose your preferred time)
- Action: Start a program
- Program/script: full path to `python.exe` (or `py`)
- Add arguments: `main.py`
- Start in: full path to the extracted `worldwide_job_alert` folder
Save, then run the task once manually to test. The computer must be on and connected to the internet at the scheduled time.

## Run daily on macOS/Linux
Install dependencies with `pip install -r requirements.txt`, edit `.env`, then add a cron entry (adjust path and Python executable):
`0 8 * * * cd /FULL/PATH/worldwide_job_alert && /usr/bin/python3 main.py >> job_alert.log 2>&1`

## Duplicate prevention
SQLite stores previously emailed job IDs in `jobs.sqlite3`. The first run can send listings posted within the last 7 days (DAYS_BACK); later runs only send newly discovered listings. Keep the database file between runs. If no new matches are found, a short no-new-jobs email is sent.
