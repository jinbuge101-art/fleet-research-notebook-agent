#!/usr/bin/env python3
"""Fleet Research Notebook Agent — Archil Holiday Hackathon entry.

An agent that keeps a research notebook on a shared Archil disk:
  1. ingest   — append raw research notes to the disk (object API)
  2. clean    — serverless exec on the disk: dedupe + normalize the notes
  3. report   — persistent sandbox runs an analysis job and writes a report
                back to the same disk, so state survives across runs

All state lives on the Archil disk. Kill the process, rerun tomorrow,
the notebook is still there.

Usage:
  ARCHIL_API_KEY=key-... ARCHIL_REGION=aws-us-west-2 python3 agent.py demo
  python3 agent.py demo --mock        # offline logic test, no account needed
"""
import argparse
import json
import sys
import time

NOTEBOOK = "notebook/notes.jsonl"
CLEANED = "notebook/cleaned.jsonl"
REPORT = "notebook/report.md"


class MockDisk:
    """In-memory stand-in with the same surface the agent uses."""

    def __init__(self):
        self.files = {}

    def put_object(self, path, data):
        if isinstance(data, str):
            data = data.encode()
        self.files[path] = data

    def get_object(self, path):
        return self.files[path]

    def exec(self, command, stream=False):
        # Only the two commands this agent issues are emulated.
        if "clean_notes.py" in command:
            raw = self.files[NOTEBOOK].decode()
            seen, out = set(), []
            for line in raw.splitlines():
                if not line.strip():
                    continue
                note = json.loads(line)
                key = note["text"].strip().lower()
                if key in seen:
                    continue
                seen.add(key)
                note["text"] = note["text"].strip()
                out.append(json.dumps(note, ensure_ascii=False))
            self.files[CLEANED] = ("\n".join(out) + "\n").encode()
            return _Proc(f"cleaned {len(out)} notes\n", 0)
        if "make_report.py" in command:
            rows = [json.loads(l) for l in self.files[CLEANED].decode().splitlines() if l.strip()]
            tags = {}
            for r in rows:
                for t in r.get("tags", []):
                    tags[t] = tags.get(t, 0) + 1
            top = sorted(tags.items(), key=lambda kv: -kv[1])
            body = "# Research notebook report\n\n"
            body += f"- notes: {len(rows)}\n"
            body += "- top tags: " + ", ".join(f"{t}×{n}" for t, n in top[:5]) + "\n"
            self.files[REPORT] = body.encode()
            return _Proc("report written\n", 0)
        return _Proc("", 1)


class _Proc:
    def __init__(self, stdout, exit_code):
        self.stdout = stdout
        self.exit_code = exit_code

    def wait(self):
        return self


def get_disk(mock: bool):
    if mock:
        return MockDisk()
    import archil  # pip install archil

    # Reuse the notebook disk across runs; create it on first run.
    for d in archil.list_disks():
        if getattr(d, "name", None) == "fleet-notebook":
            return d
    return archil.create_disk(name="fleet-notebook").disk


def ingest(disk, notes):
    try:
        existing = disk.get_object(NOTEBOOK).decode()
    except Exception:
        existing = ""
    lines = existing.splitlines()
    for n in notes:
        lines.append(json.dumps(n, ensure_ascii=False))
    disk.put_object(NOTEBOOK, "\n".join(lines) + "\n")
    print(f"[ingest] notebook now holds {len(lines)} raw notes")


def clean(disk):
    # Ship the script onto the disk first: serverless exec runs against
    # the disk contents, not this machine's filesystem.
    disk.put_object("clean_notes.py", open("clean_notes.py", "rb").read())
    proc = disk.exec("python3 clean_notes.py notebook/notes.jsonl notebook/cleaned.jsonl")
    res = proc.wait() if hasattr(proc, "wait") else proc
    print(f"[clean] exit={res.exit_code}")


def report(disk, mock: bool):
    if mock:
        proc = disk.exec("python3 make_report.py notebook/cleaned.jsonl notebook/report.md")
        proc.wait()
    else:
        import archil

        disk.put_object("make_report.py", open("make_report.py", "rb").read())
        sandbox = archil.create_sandbox(
            name="notebook-report",
            mounts=[archil.SandboxMountSpec(disk=disk.id, path="/mnt/archil")],
        )
        try:
            out = sandbox.exec("python3 /mnt/archil/make_report.py /mnt/archil/notebook/cleaned.jsonl /mnt/archil/notebook/report.md")
            print(f"[report] sandbox exit={out.exit_code}")
        finally:
            sandbox.delete()
    print(disk.get_object(REPORT).decode())


def demo(mock: bool):
    disk = get_disk(mock)
    now = int(time.time())
    ingest(disk, [
        {"ts": now, "text": "Archil disks survive sandbox restarts", "tags": ["archil", "storage"]},
        {"ts": now, "text": "  Archil disks survive sandbox restarts  ", "tags": ["archil"]},
        {"ts": now, "text": "Serverless exec bills per call, not per hour", "tags": ["archil", "compute"]},
        {"ts": now, "text": "Shared disk = shared memory for a fleet of agents", "tags": ["agents", "storage"]},
    ])
    clean(disk)
    report(disk, mock)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["demo"])
    ap.add_argument("--mock", action="store_true", help="offline logic test")
    args = ap.parse_args()
    if args.cmd == "demo":
        demo(args.mock)
