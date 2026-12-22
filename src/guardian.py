"""NightShift Repo Guardian — unattended agents that watch Android repos overnight.

Three cooperating agents run in a loop:
  ScoutAgent   - fetches public repo metadata from the GitHub API
  AuditorAgent - checks README/description/topics/issues/staleness, scores health
  ReporterAgent- writes the morning report from accumulated state

State is persisted to state.json after every cycle, so if the process is
killed (pull-the-plug) and restarted, it resumes cycle numbering and history
instead of starting over. Every event is appended to a timestamped run log.
"""
import json
import os
import time
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_PATH = os.path.join(ROOT, "state.json")
LOG_PATH = os.path.join(ROOT, "logs", "run.log")
REPORT_PATH = os.path.join(ROOT, "reports", "morning-report.md")
OWNER = os.environ.get("GUARDIAN_OWNER", "ZohaibKhanDev")
INTERVAL = int(os.environ.get("GUARDIAN_INTERVAL_SECONDS", "900"))  # 15 min
REPOS = ["Internet-Speed-Tester", "Vpn", "Bg-Remover", "Gemini", "Weather_App"]


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def log(agent, message):
    line = f"[{now_iso()}] [{agent}] {message}"
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    print(line, flush=True)


def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, encoding="utf-8") as fh:
            state = json.load(fh)
        log("guardian", f"resumed from state.json: cycle={state['cycle']} "
                        f"started={state['started_at']} (restart pickup OK)")
        return state
    state = {"started_at": now_iso(), "cycle": 0, "history": [], "restarts": 0}
    log("guardian", "fresh start, no previous state")
    return state


def save_state(state):
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2)
    os.replace(tmp, STATE_PATH)


def fetch_repo(owner, name):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{owner}/{name}",
        headers={"User-Agent": "nightshift-repo-guardian", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def audit(repo):
    """Score a repo 0-100 and list concrete improvement findings."""
    score, findings = 100, []
    if not repo.get("description"):
        score -= 25; findings.append("missing description")
    if not repo.get("topics"):
        score -= 15; findings.append("no topics set")
    if not repo.get("license"):
        score -= 20; findings.append("no open-source license")
    if repo.get("open_issues_count", 0) > 5:
        score -= 10; findings.append(f"{repo['open_issues_count']} open issues")
    pushed = repo.get("pushed_at", "")
    if pushed:
        age_days = (datetime.now(timezone.utc) -
                    datetime.fromisoformat(pushed.replace("Z", "+00:00"))).days
        if age_days > 180:
            score -= 15; findings.append(f"stale: no push in {age_days} days")
    if repo.get("stargazers_count", 0) == 0:
        findings.append("0 stars yet (visibility opportunity)")
    return max(score, 0), findings


def write_report(state):
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    lines = ["# 🌅 Morning Report — NightShift Repo Guardian", "",
             f"- Run started: {state['started_at']}",
             f"- Cycles completed: {state['cycle']}",
             f"- Restarts survived: {state.get('restarts', 0)}",
             f"- Report generated: {now_iso()}", ""]
    if state["history"]:
        latest = state["history"][-1]["repos"]
        lines += ["| Repo | Health | Stars | Findings |", "|---|---|---|---|"]
        for r in latest:
            lines.append(f"| {r['name']} | {r['score']}/100 | {r['stars']} | "
                         f"{'; '.join(r['findings']) or 'none'} |")
    lines += ["", "Agents worked unattended; state persisted every cycle, "
              "so a restart resumes instead of restarting."]
    with open(REPORT_PATH, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def run_cycle(state):
    state["cycle"] += 1
    log("scout", f"cycle {state['cycle']}: fetching {len(REPOS)} repos for {OWNER}")
    results = []
    for name in REPOS:
        try:
            repo = fetch_repo(OWNER, name)
            score, findings = audit(repo)
            results.append({"name": name, "score": score,
                            "stars": repo.get("stargazers_count", 0),
                            "findings": findings})
            log("auditor", f"{name}: health={score}/100 stars={repo.get('stargazers_count',0)} "
                           f"findings={findings or 'none'}")
        except Exception as exc:  # keep the night run alive on API hiccups
            log("scout", f"{name}: fetch failed ({exc}); will retry next cycle")
    state["history"].append({"cycle": state["cycle"], "at": now_iso(), "repos": results})
    save_state(state)
    write_report(state)
    log("reporter", f"cycle {state['cycle']} done; state + morning report updated")


def main():
    state = load_state()
    if state["cycle"] > 0:
        state["restarts"] = state.get("restarts", 0) + 1
        log("guardian", f"restart #{state['restarts']} detected; picking up at cycle {state['cycle']}")
    log("guardian", f"agents on duty; interval={INTERVAL}s; log={LOG_PATH}")
    while True:
        run_cycle(state)
        log("guardian", f"sleeping {INTERVAL}s until next cycle")
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
