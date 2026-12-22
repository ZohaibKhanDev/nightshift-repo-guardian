# 🌙 NightShift Repo Guardian

Built for the **WeMakeDevs Night Shift** hackathon. While you sleep, a small
crew of agents watches your Android GitHub repos, audits their health, and
leaves a **morning report** — picking up exactly where it left off if the
machine restarts.

## Agents
- **Scout** — fetches public repo metadata from the GitHub API
- **Auditor** — scores health (description, topics, license, open issues, staleness)
- **Reporter** — writes `reports/morning-report.md` after every cycle

State is saved to `state.json` after every cycle, so killing and restarting
the process resumes cycle numbering and history (pull-the-plug safe).
Every event lands in the timestamped `logs/run.log`.

## Run it
```bash
python3 src/guardian.py            # 15-minute cycles by default
GUARDIAN_INTERVAL_SECONDS=60 python3 src/guardian.py   # faster cycles
GUARDIAN_OWNER=YourGitHubName python3 src/guardian.py   # watch another account
```
No dependencies beyond Python 3.10+ standard library.

## Tests
```bash
python3 -m pytest tests/ -q   # or: python3 -m unittest discover tests
```

## License
MIT — see [LICENSE](LICENSE).
