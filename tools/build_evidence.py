#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_evidence.py
Builds GroupXX_CommandEvidence.txt from the REAL output you copied out of Packet Tracer.

How it works
  1. In Packet Tracer, open each device's CLI tab, paste the block from
     ../evidence_commands/<DEVICE>.txt, wait until it finishes.
  2. Click the "Copy" button at the bottom of the CLI window and paste the whole
     buffer into  tools/captures/<DEVICE>.txt   (e.g. captures/R-HQ1.txt).
  3. Run:   python3 build_evidence.py            (reads group number from config.json)

The script never invents output. A command that is missing from a capture is written as
"[NOT CAPTURED]" and reported on screen, so you know to capture it again.
"""
import json, os, re, sys
from netdata import EVIDENCE_ORDER, evidence_cmds

HERE = os.path.dirname(os.path.abspath(__file__))
CAP = os.path.join(HERE, "captures")


def load_group():
    try:
        with open(os.path.join(HERE, "config.json"), encoding="utf-8") as f:
            return str(json.load(f).get("group_number", "XX")).strip() or "XX"
    except Exception:
        return "XX"


def parse(dev, text):
    """Return {command: output} using the device prompt (e.g. 'R-HQ1#show ip route')."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # keep only what follows the LAST 'terminal length 0' (drops the configuration session)
    marks = [m.start() for m in re.finditer(r"^\S*#\s*terminal length 0\s*$", text, re.M)]
    if marks:
        text = text[marks[-1]:]
    prompt = re.compile(r"^" + re.escape(dev) + r"#(.*)$")
    results, cur, buf = {}, None, []
    for line in text.split("\n"):
        m = prompt.match(line.rstrip())
        if m:
            if cur is not None:
                results[cur] = "\n".join(buf).strip("\n")
            cmd = m.group(1).strip()
            cur, buf = (cmd if cmd.startswith("show") else None), []
        elif cur is not None:
            buf.append(line.rstrip())
    if cur is not None:
        results[cur] = "\n".join(buf).strip("\n")
    return results


def main():
    group = load_group()
    out_name = "Group%s_CommandEvidence.txt" % group
    out_path = os.path.join(HERE, "..", out_name)
    banner = "=" * 50
    parts, problems = [], []
    for dev in EVIDENCE_ORDER:
        path = os.path.join(CAP, dev + ".txt")
        cmds = evidence_cmds(dev)
        parts.append("%s\n%s\n%s\n" % (banner, dev, banner))
        if not os.path.exists(path):
            problems.append("%s: captures/%s.txt not found" % (dev, dev))
            for c in cmds:
                parts.append("%s\n[NOT CAPTURED]\n" % c)
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            got = parse(dev, f.read())
        for c in cmds:
            hit = None
            if c in got:
                hit = c
            else:  # accept abbreviated commands typed by hand, e.g. 'show run'
                for k in got:
                    if k.startswith(c[:12]) and c.split()[-1].startswith(k.split()[-1][:3]):
                        hit = k
                        break
            if hit is None:
                problems.append("%s: '%s' not found in capture" % (dev, c))
                parts.append("%s\n[NOT CAPTURED]\n" % c)
            else:
                parts.append("%s\n%s\n" % (c, got[hit]))
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(parts))
    print("Written:", os.path.normpath(out_path))
    if problems:
        print("\nATTENTION - not ready to submit yet:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("All commands captured for all 8 devices. Check the file quickly, then zip it.")


if __name__ == "__main__":
    main()
