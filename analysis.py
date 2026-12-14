"""ServiceNow incident SLA analysis (UCI dataset 498).

Business question: Is the service desk meeting SLA where it matters most —
on Critical and High priority incidents — and where does the process break?

Data: Incident management process enriched event log, UCI Machine Learning
Repository (CC BY 4.0). 141,712 events / 24,918 incidents from a real
(anonymized) ServiceNow instance. The raw CSV is not committed to this repo;
this script downloads it from UCI on first run.

Method: the source is an event log (one row per state change), so analysis
uses the FINAL event per incident. Dates arrive as d/m/Y H:M and are
converted to ISO during load; '?' missing-value markers become NULL.
All headline numbers are produced by the SQL in queries.sql.
"""
import csv
import io
import os
import sqlite3
import statistics
import urllib.request
import zipfile
from datetime import datetime

DATA_URL = ("https://archive.ics.uci.edu/static/public/498/"
            "incident+management+process+enriched+event+log.zip")
HERE = os.path.dirname(os.path.abspath(__file__))
COLUMNS = ["number","incident_state","active","reassignment_count","reopen_count",
 "sys_mod_count","made_sla","caller_id","opened_by","opened_at","sys_created_by",
 "sys_created_at","sys_updated_by","sys_updated_at","contact_type","location",
 "category","subcategory","u_symptom","cmdb_ci","impact","urgency","priority",
 "assignment_group","assigned_to","knowledge","u_priority_confirmation","notify",
 "problem_id","rfc","vendor","caused_by","closed_code","resolved_by",
 "resolved_at","closed_at"]
DATE_COLS = {"opened_at","sys_created_at","sys_updated_at","resolved_at","closed_at"}


def clean(col, value):
    if value in ("?", "", None):
        return None
    if col in DATE_COLS:
        try:
            return datetime.strptime(value.strip(), "%d/%m/%Y %H:%M").isoformat(sep=" ")
        except ValueError:
            return None
    return value


def download_csv(dest):
    print(f"Downloading dataset from UCI -> {dest}")
    with urllib.request.urlopen(DATA_URL) as resp:
        zf = zipfile.ZipFile(io.BytesIO(resp.read()))
    name = [n for n in zf.namelist() if n.endswith(".csv")][0]
    with zf.open(name) as src, open(dest, "wb") as out:
        out.write(src.read())
    return dest


def load_db(csv_path):
    conn = sqlite3.connect(":memory:")
    cols_sql = ", ".join(f'"{c}" TEXT' for c in COLUMNS)
    conn.execute(f"CREATE TABLE event_log ({cols_sql})")
    with open(csv_path, newline="", encoding="utf-8", errors="replace") as f:
        rows = [[clean(c, r.get(c)) for c in COLUMNS] for r in csv.DictReader(f)]
    conn.executemany(
        f"INSERT INTO event_log VALUES ({','.join('?' * len(COLUMNS))})", rows)
    # Final event per incident = the incident's end state.
    conn.execute("""
        CREATE VIEW final_incidents AS
        SELECT * FROM (
            SELECT *, ROW_NUMBER() OVER (
                PARTITION BY number ORDER BY sys_updated_at DESC,
                CAST(sys_mod_count AS INTEGER) DESC) AS rn
            FROM event_log
        ) WHERE rn = 1
    """)
    conn.commit()
    return conn


def q(conn, sql):
    return conn.execute(sql).fetchall()


def findings(conn):
    out = []
    total_events = q(conn, "SELECT COUNT(*) FROM event_log")[0][0]
    total_inc = q(conn, "SELECT COUNT(*) FROM final_incidents")[0][0]
    sla = q(conn, """SELECT ROUND(100.0*SUM(made_sla='true')/COUNT(*),1)
                     FROM final_incidents""")[0][0]
    out.append(f"Events: {total_events:,}  Incidents: {total_inc:,}  "
               f"Overall SLA met: {sla}%")
    out.append("\nSLA met by priority (final state):")
    for priority, n, pct in q(conn, """
            SELECT priority, COUNT(*),
                   ROUND(100.0*SUM(made_sla='true')/COUNT(*),1)
            FROM final_incidents GROUP BY priority ORDER BY priority"""):
        out.append(f"  {priority}: {n:,} incidents, {pct}% met SLA")
    out.append("\nMedian resolution hours by priority:")
    # Median computed in Python below (SQLite has no median function)
    by_priority = {}
    for priority, hours in q(conn, """
            SELECT priority, (julianday(resolved_at)-julianday(opened_at))*24
            FROM final_incidents WHERE resolved_at IS NOT NULL"""):
        by_priority.setdefault(priority, []).append(hours)
    for priority in sorted(by_priority):
        hs = by_priority[priority]
        out.append(f"  {priority}: median {statistics.median(hs):.1f}h "
                   f"(n={len(hs):,})")
    out.append("\nLargest categories by volume and SLA:")
    for cat, n, pct in q(conn, """
            SELECT category, COUNT(*),
                   ROUND(100.0*SUM(made_sla='true')/COUNT(*),1)
            FROM final_incidents GROUP BY category
            ORDER BY COUNT(*) DESC LIMIT 8"""):
        out.append(f"  {cat}: {n:,} incidents, {pct}% met SLA")
    out.append("\nData-quality checks:")
    checks = {
        "Closed incidents with no resolved_at":
            "SELECT COUNT(*) FROM final_incidents WHERE resolved_at IS NULL",
        "Incidents reopened at least once":
            "SELECT COUNT(*) FROM final_incidents WHERE CAST(reopen_count AS INTEGER) > 0",
        "Max reassignments on one incident":
            "SELECT MAX(CAST(reassignment_count AS INTEGER)) FROM final_incidents",
        "Events with missing assignment_group":
            "SELECT COUNT(*) FROM event_log WHERE assignment_group IS NULL",
        "Events with invalid incident_state (-100)":
            "SELECT COUNT(*) FROM event_log WHERE incident_state='-100'",
    }
    for label, sql in checks.items():
        out.append(f"  {label}: {q(conn, sql)[0][0]:,}")
    return "\n".join(out)


def charts(conn, outdir=HERE):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed; skipping charts")
        return []
    made = []
    rows = q(conn, """SELECT priority,
                      ROUND(100.0*SUM(made_sla='true')/COUNT(*),1)
                      FROM final_incidents GROUP BY priority ORDER BY priority""")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar([r[0] for r in rows], [r[1] for r in rows], color="#2a7fbe")
    ax.set_ylabel("% incidents meeting SLA")
    ax.set_title("SLA met by priority — Critical/High almost never meet SLA")
    for i, r in enumerate(rows):
        ax.text(i, r[1] + 1.5, f"{r[1]}%", ha="center")
    fig.tight_layout()
    p = os.path.join(outdir, "sla_by_priority.png")
    fig.savefig(p, dpi=150); plt.close(fig); made.append(p)
    return made


if __name__ == "__main__":
    import sys
    csv_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        HERE, "data", "incident_event_log.csv")
    if not os.path.exists(csv_path):
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        download_csv(csv_path)
    conn = load_db(csv_path)
    print(findings(conn))
    for path in charts(conn):
        print(f"Chart written: {path}")
