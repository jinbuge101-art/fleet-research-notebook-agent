# Fleet Research Notebook Agent

An agent that keeps a research notebook on a shared [Archil](https://archil.com) disk.
State survives process restarts, sandbox restarts, and days — the disk is the memory.

Built for the Archil Holiday Hackathon (Dec 3–14, 2026).

## How it uses Archil

| Step | Archil surface | What happens |
|---|---|---|
| ingest | Disk object API (`put_object` / `get_object`) | Raw research notes append to `notebook/notes.jsonl` on the disk |
| clean | Serverless execution (`disk.exec`) | `clean_notes.py` runs against the disk: dedupe + normalize → `notebook/cleaned.jsonl` |
| report | Persistent sandbox (`create_sandbox`) | `make_report.py` runs in a Firecracker sandbox, writes `notebook/report.md` back to the disk |

Kill the agent, rerun it tomorrow: the notebook, the cleaned set, and the
report are all still on the disk. A second agent (or a human) opening the
same disk sees the same memory — that is the point.

## Run it

```bash
pip install archil
export ARCHIL_API_KEY=key-...        # from console.archil.com
export ARCHIL_REGION=aws-us-west-2
python3 agent.py demo
```

Offline logic test (no account needed):

```bash
python3 agent.py demo --mock
# [ingest] notebook now holds 4 raw notes
# [clean] exit=0
# # Research notebook report
# - notes: 3
# - top tags: archil×2, storage×2, compute×1, agents×1
```

## Files

- `agent.py` — the agent (ingest → clean → report), with an in-memory mock disk for offline tests
- `clean_notes.py` — runs on the disk via serverless exec
- `make_report.py` — runs inside the persistent sandbox

## Why

Agent fleets lose context between runs. A durable, shared, POSIX-shaped disk
that any agent can mount or call over HTTPS turns "memory" from a sync
pipeline into a filesystem. This demo is the smallest honest version of that:
notes in, cleaned knowledge out, report persisted — all on one disk.
