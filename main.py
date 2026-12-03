import os, re, html, sqlite3, hashlib, logging, sys, smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
import requests
from dotenv import load_dotenv
from dashboard import database_path, load_jobs, render_dashboard

load_dotenv()

logging.basicConfig(level=os.getenv("LOG_LEVEL","INFO"), format="%(asctime)s %(levelname)s: %(message)s")
log = logging.getLogger("job-alert")
DB = str(database_path())
DAYS_BACK = int(os.getenv("DAYS_BACK","7"))
MAX_EMAIL_JOBS = int(os.getenv("MAX_EMAIL_JOBS","100"))
IT_TERMS = ("software","developer","engineer","programmer","frontend","front-end","backend","back-end",
"full stack","full-stack","web","mobile","android","ios","react","python","java","javascript",
"typescript","node","php","golang","devops","cloud","aws","azure","kubernetes","security","cyber",
"data engineer","data analyst","data scientist","machine learning","artificial intelligence",
"qa","quality assurance","test automation","database","sql","network","systems administrator",
"it support","technical support","product manager","ui","ux","technical writer","embedded","firmware")

def clean(value):
    value = html.unescape(str(value or ""))
    return re.sub(r"\\s+", " ", re.sub(r"<[^>]+>", " ", value)).strip()

def date_value(value):
    try:
        if not value: return None
        if isinstance(value,(int,float)): return datetime.fromtimestamp(value,timezone.utc)
        d = datetime.fromisoformat(str(value).replace("Z","+00:00"))
        return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    except (ValueError,TypeError,OSError): return None

def get_json(url, params=None):
    r=requests.get(url,params=params,timeout=25,headers={"User-Agent":"WorldwideJobAlert/1.0"})
    r.raise_for_status()
    return r.json()

def fetch_jobs():
    jobs=[]
    try:
        data=get_json("https://remotive.com/api/remote-jobs")
        for x in data.get("jobs",[]):
            jobs.append(dict(source="Remotive",source_id=str(x.get("id") or x.get("url","")),
                title=clean(x.get("title")),company=clean(x.get("company_name")),
                location=clean(x.get("candidate_required_location") or "Remote / see listing"),
                workplace="Remote",salary=clean(x.get("salary") or "Not disclosed"),
                job_type=clean(x.get("job_type") or "Not specified"),category=clean(x.get("category")),
                description=clean(x.get("description")),url=x.get("url",""),
                posted=date_value(x.get("publication_date"))))
        log.info("Remotive: %d listings",len(data.get("jobs",[])))
    except Exception as e: log.warning("Remotive feed failed: %s",e)
    try:
        total=0
        for page in range(1,4):
            data=get_json("https://www.arbeitnow.com/api/job-board-api",{"page":page})
            rows=data.get("data",[]) if isinstance(data,dict) else []
            if not rows: break
            total+=len(rows)
            for x in rows:
                jobs.append(dict(source="Arbeitnow",source_id=str(x.get("slug") or x.get("url") or x.get("id","")),
                    title=clean(x.get("title")),company=clean(x.get("company_name") or x.get("company")),
                    location=clean(x.get("location") or "Not specified"),
                    workplace="Remote" if x.get("remote") else "On-site / Hybrid / see listing",
                    salary=clean(x.get("salary") or "Not disclosed"),
                    job_type=clean(x.get("job_type") or "Not specified"),
                    category=", ".join(x.get("tags",[])) if isinstance(x.get("tags"),list) else "",
                    description=clean(x.get("description")),url=x.get("url",""),
                    posted=date_value(x.get("created_at") or x.get("createdAt"))))
        log.info("Arbeitnow: %d listings (up to 3 pages)",total)
    except Exception as e: log.warning("Arbeitnow feed failed: %s",e)
    return jobs

def is_it(job):
    text=" ".join([job["title"],job["description"],job["category"]]).lower()
    return any(term in text for term in IT_TERMS)

def store_new(jobs):
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    con=sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS jobs(
    fingerprint TEXT PRIMARY KEY, source TEXT, source_id TEXT, title TEXT, company TEXT,
    location TEXT, workplace TEXT, salary TEXT, job_type TEXT, category TEXT,
    description TEXT, url TEXT, posted TEXT, first_seen TEXT)""")
    cutoff=datetime.now(timezone.utc)-timedelta(days=DAYS_BACK)
    fresh=[]
    for j in jobs:
        if not j["title"] or not j["url"] or not is_it(j): continue
        if j["posted"] and j["posted"]<cutoff: continue
        fp=hashlib.sha256((j["source"]+"|"+j["source_id"]+"|"+j["url"]).lower().encode()).hexdigest()
        cur=con.execute("INSERT OR IGNORE INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (fp,j["source"],j["source_id"],j["title"],j["company"],j["location"],j["workplace"],
             j["salary"],j["job_type"],j["category"],j["description"][:4000],j["url"],
             j["posted"].isoformat() if j["posted"] else "",datetime.now(timezone.utc).isoformat()))
        if cur.rowcount: fresh.append(j)
    con.commit(); con.close()
    return fresh

def send_email(jobs):
    keys=("EMAIL_FROM","EMAIL_TO","SMTP_HOST","SMTP_PORT","SMTP_USER","SMTP_PASSWORD")
    missing=[k for k in keys if not os.getenv(k)]
    if missing: raise RuntimeError("Fill these settings in .env: "+", ".join(missing))
    today=datetime.now().strftime("%d %b %Y")
    msg=EmailMessage()
    msg["From"]=os.environ["EMAIL_FROM"]; msg["To"]=os.environ["EMAIL_TO"]
    msg["Subject"]=f"Worldwide IT Job Alerts — {len(jobs)} new jobs — {today}"
    if not jobs:
        msg.set_content(f"No new matching IT jobs found today ({today}). Your alert system is still running.")
        msg.add_alternative(f"<p>No new matching IT jobs found today ({today}). Your alert system is still running.</p>",subtype="html")
    else:
        plain=[f"Worldwide IT Job Digest — {today}",f"New jobs: {len(jobs)}",""]
        cards=[]
        for i,j in enumerate(jobs[:MAX_EMAIL_JOBS],1):
            posted=j["posted"].strftime("%Y-%m-%d") if j["posted"] else "Not provided"
            plain += [f"{i}. {j['title']}",f"Company: {j['company'] or 'Not specified'}",
                f"Location: {j['location']} ({j['workplace']})",f"Salary: {j['salary']} | Type: {j['job_type']}",
                f"Source: {j['source']} | Posted: {posted}",f"Apply: {j['url']}",""]
            cards.append(f"""<article style="padding:14px;margin:12px 0;border:1px solid #ddd;border-radius:9px">
            <h3>{i}. {html.escape(j['title'])}</h3><b>{html.escape(j['company'] or 'Company not specified')}</b>
            <p>{html.escape(j['location'])} · {html.escape(j['workplace'])}</p>
            <p>Salary: {html.escape(j['salary'])} · Type: {html.escape(j['job_type'])}</p>
            <small>{html.escape(j['source'])} · Posted: {posted}</small><br>
            <a href="{html.escape(j['url'],quote=True)}">View job / Apply</a></article>""")
        msg.set_content("\\n".join(plain))
        msg.add_alternative("<html><body style='font-family:Arial;max-width:720px;margin:auto'>"
            "<h2>🌍 Worldwide IT Job Alerts</h2>"
            f"<p>{len(jobs)} new matching listings. Fresher and experienced roles are included when listed.</p>"
            + "".join(cards) + "<p>Please verify eligibility, salary and closing date on the original listing.</p>"
            "</body></html>",subtype="html")
    with smtplib.SMTP(os.environ["SMTP_HOST"],int(os.environ["SMTP_PORT"]),timeout=30) as s:
        s.ehlo(); s.starttls(); s.ehlo()
        s.login(os.environ["SMTP_USER"],os.environ["SMTP_PASSWORD"])
        s.send_message(msg)
    log.info("Digest sent to %s",os.environ["EMAIL_TO"])

def main():
    log.info("Starting job scan")
    fresh=store_new(fetch_jobs())
    log.info("%d new IT jobs",len(fresh))
    send_email(fresh)

def app(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET").upper()
    path = environ.get("PATH_INFO", "/")

    if path == "/health" and method in ("GET", "HEAD"):
        status = "200 OK"
        content_type = "text/plain; charset=utf-8"
        body = b"ok"
    elif method not in ("GET", "HEAD"):
        status = "405 Method Not Allowed"
        content_type = "text/plain; charset=utf-8"
        body = b"Method not allowed"
    elif path in ("/", "/index.html", "/dashboard.html"):
        if not Path(DB).is_file():
            store_new(fetch_jobs())
        status = "200 OK"
        content_type = "text/html; charset=utf-8"
        body = render_dashboard(load_jobs()).encode("utf-8")
    else:
        status = "404 Not Found"
        content_type = "text/plain; charset=utf-8"
        body = b"Not found"

    response_length = len(body)
    if method == "HEAD":
        body = b""
    start_response(
        status,
        [
            ("Content-Type", content_type),
            ("Content-Length", str(response_length)),
            ("Cache-Control", "no-store"),
        ],
    )
    return [body]

if __name__=="__main__":
    try: main()
    except Exception:
        log.exception("Job alert failed"); sys.exit(1)
