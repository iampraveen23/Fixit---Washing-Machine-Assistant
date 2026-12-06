"""Runs tests.json and writes results.md: the evidence of how well FixIt works."""
import json
import os
import sys
import time
from fixit import answer, load_manual

RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 1
manual = load_manual()
tests = json.load(open("tests.json", encoding="utf-8"))
rows, passed, total = [], 0, 0

for t in tests:
    for run in range(RUNS):
        total += 1
        try:
            r = answer(t["q"], manual)
            if t.get("should_refuse"):
                ok = not r.get("found")
                note = "refused correctly" if ok else "guessed instead of refusing"
            else:
                blob = json.dumps(r, ensure_ascii=False).lower()
                ok = bool(r.get("found")) and r.get("verified") and t["expect"].lower() in blob
                note = "correct, source verified" if ok else "wrong or unverified"
        except Exception as e:
            ok, note = False, f"error: {e}"
        passed += ok
        time.sleep(float(os.getenv('FIXIT_DELAY', '4')))  # stay under free-tier rate limits
        rows.append(f"| {t['q']} | {'PASS' if ok else 'FAIL'} | {note} |")
        print(("PASS" if ok else "FAIL"), "-", t["q"])

score = f"{passed}/{total} ({100 * passed // total}%)"
with open("results.md", "w", encoding="utf-8") as f:
    f.write(f"# Test results\n\n**Score: {score}** ({RUNS} run(s) per test)\n\n")
    f.write("| Problem | Result | Note |\n|---|---|---|\n" + "\n".join(rows) + "\n")
print("\nScore:", score, "- saved to results.md")
