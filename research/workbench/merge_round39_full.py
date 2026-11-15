from pathlib import Path

ROOT = Path(__file__).resolve().parent / "experiments" / "eigenskill_real_skills" / "outputs"
for stem in ("qwen3_06", "qwen25_15", "qwen35_08"):
    main = ROOT / f"round39_{stem}.jsonl"
    full = ROOT / f"round39_{stem}_fulltrue.jsonl"
    base = [line for line in main.read_text(encoding="utf-8").splitlines() if line.strip()]
    replacement = [line for line in full.read_text(encoding="utf-8").splitlines() if line.strip()]
    keep = [line for line in base if '"condition": "full"' not in line]
    assert len(keep) == 924, (stem, len(keep))
    assert len(replacement) == 132, (stem, len(replacement))
    merged = keep + replacement
    # restore deterministic task/condition ordering for easy audits
    merged.sort(key=lambda line: ( __import__("json").loads(line)["task_id"], __import__("json").loads(line)["condition"] ))
    main.write_text("\n".join(merged) + "\n", encoding="utf-8")
    print(stem, len(merged))
