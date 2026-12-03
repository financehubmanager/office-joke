#!/usr/bin/env python3
"""Round-robin duel kandidat office-joke via sim-judge (DeepSeek).
Usage: python3 rr-office-joke.py
Membaca kandidat dari CANDIDATES.md, duel semua pasangan finalis,
menulis hasil ke rr-results.jsonl + ringkasan ke rr-summary.txt.
Satu provider (deepseek) untuk semua pasangan agar konsisten.
"""
import json, re, subprocess, sys, os

SLUG = "u-pucuys-one-line-office-joke-laugh-off-6a6d93c1"
FINALISTS = ["A2", "A3", "A4", "A5", "A6", "A7"]
CAND_PATH = os.path.expanduser("~/workspace/makefun/office-joke/CANDIDATES.md")
OUT = os.path.expanduser("~/workspace/makefun/office-joke/rr-results.jsonl")

def load():
    txt = open(CAND_PATH).read()
    d = {}
    for m in re.finditer(r"^(A\d+)\s.*\n    (.*)$", txt, re.M):
        d[m.group(1)] = m.group(2).strip()
    return d

def duel(a_text, b_text):
    cmd = ["python3", "sim-judge.py", "--provider", "deepseek", "duel",
           "--slug", SLUG, "--text-a", a_text, "--text-b", b_text]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600,
                       cwd=os.path.expanduser("~/workspace/makefun/sim-judge"))
    return r.stdout + r.stderr

def parse(out, a_label, b_label):
    # format ringkasan: "duel A vs B: call1 B +2 (k2), call2 B +2 (k2) -> B (avg margin -2.0)"
    res = {"raw_tail": out[-3000:]}
    calls = re.findall(r"call[12]\s+([AB])\s+\+([0-9.]+)\s+\((k\d+)\)", out)
    res["calls"] = [{"winner": w, "margin": float(m), "criterion": k} for (w, m, k) in calls]
    m = re.search(r"->\s+([AB])\s+\(avg margin ([+-]?[0-9.]+)\)", out)
    res["overall"] = {"winner": m.group(1), "avg_margin": float(m.group(2))} if m else None
    return res

def main():
    cands = load()
    missing = [f for f in FINALISTS if f not in cands]
    if missing:
        print("KANDIDAT HILANG:", missing); sys.exit(1)
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            try:
                j = json.loads(line)
                done.add((j["a"], j["b"]))
            except Exception:
                pass
    pairs = [(FINALISTS[i], FINALISTS[j])
             for i in range(len(FINALISTS)) for j in range(i + 1, len(FINALISTS))]
    for (a, b) in pairs:
        if (a, b) in done:
            print(f"SKIP {a} vs {b} (sudah ada)"); continue
        print(f"DUEL {a} vs {b} ...", flush=True)
        out = duel(cands[a], cands[b])
        parsed = parse(out, a, b)
        rec = {"a": a, "b": b, "text_a": cands[a], "text_b": cands[b],
               "calls": parsed["calls"], "overall": parsed["overall"],
               "raw_tail": parsed["raw_tail"]}
        with open(OUT, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"  -> calls={parsed['calls']} overall={parsed['overall']}", flush=True)
    print("SELESAI. Hasil di", OUT)

if __name__ == "__main__":
    main()
