#!/usr/bin/env python3
"""Runs ON the Archil disk via serverless exec: dedupe + normalize notes."""
import json
import sys

src, dst = sys.argv[1], sys.argv[2]
seen, out = set(), []
with open(src, encoding="utf-8") as f:
    for line in f:
        if not line.strip():
            continue
        note = json.loads(line)
        key = note["text"].strip().lower()
        if key in seen:
            continue
        seen.add(key)
        note["text"] = note["text"].strip()
        out.append(json.dumps(note, ensure_ascii=False))
with open(dst, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
print(f"cleaned {len(out)} notes")
