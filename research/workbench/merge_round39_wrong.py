import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "experiments" / "eigenskill_real_skills" / "outputs"
for stem in ("qwen3_06", "qwen25_15", "qwen35_08"):
    main = ROOT / f"round39_{stem}.jsonl"
    wrong = ROOT / f"round39_{stem}_wrongtrue.jsonl"
    rows = [json.loads(x) for x in main.read_text(encoding="utf-8").splitlines() if x.strip()]
    rep = [json.loads(x) for x in wrong.read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if r["condition"] != "wrong"] + rep
    assert len(rows) == 1056 and sum(r["condition"] == "wrong" for r in rows) == 132
    rows.sort(key=lambda r: (r["task_id"], r["condition"]))
    main.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(stem, len(rows))
