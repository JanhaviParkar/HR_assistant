"""python tests/run_eval.py  -> accuracy on tests/my_questions.json (write 20+ questions there)."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from assistant import answer  # noqa: E402

items = json.loads((ROOT / "tests" / "my_questions.json").read_text(encoding="utf-8"))
fact = sect = refuse_ok = refuse_n = wrong_refuse = covered_n = 0
for it in items:
    got = answer(it["question"])
    simple = re.sub(r"(?<=\d),(?=\d)", "", got["answer"].lower().replace("₹", " "))
    if it["section"] is None:
        refuse_n += 1
        refuse_ok += got["section"] is None
        continue
    covered_n += 1
    num = re.search(r"\b([A-Z]\.\d+|\d+\.\d+)\b", got["section"] or "")
    ok_sec = bool(num) and num.group(1) == it["section"]
    ok_fact = all(re.search(rf"\b{re.escape(f.lower())}\b", simple) for f in it["must_include"])
    sect += ok_sec
    fact += ok_fact
    wrong_refuse += got["section"] is None
    if not (ok_sec and ok_fact):
        print("WRONG:", it["question"], "->", got)
print(f"Right fact {fact}/{covered_n} | right section {sect}/{covered_n} | "
      f"ask-HR correct {refuse_ok}/{refuse_n} | wrongly refused {wrong_refuse}/{covered_n}")