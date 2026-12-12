#!/usr/bin/env python3
"""Runs in an Archil persistent sandbox: summarize the cleaned notebook."""
import json
import sys

src, dst = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
tags = {}
for r in rows:
    for t in r.get("tags", []):
        tags[t] = tags.get(t, 0) + 1
top = sorted(tags.items(), key=lambda kv: -kv[1])
body = "# Research notebook report\n\n"
body += f"- notes: {len(rows)}\n"
body += "- top tags: " + ", ".join(f"{t}×{n}" for t, n in top[:5]) + "\n"
with open(dst, "w", encoding="utf-8") as f:
    f.write(body)
print("report written")
