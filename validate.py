"""Collect real baseline and optimized Gemini outputs for the FA-2 review."""

import argparse
import csv
import json
import tempfile
import time
from pathlib import Path

from farming import (
    CASES, CHECKLIST, DEFAULT_MODEL, DEFAULT_STEPS, DEFAULT_TEMPERATURE, MAX_STEPS, PROMPT_VERSION,
    GeminiError, case_context, generate, parse_advice, source_notes,
)
from settings import ROOT, gemini_settings


def validate(case, key, model, run_dir, *, temperature, max_steps, simple_language):
    entries = []
    for mode in ("baseline", "optimized"):
        record = {"case": case["id"], "mode": mode, "status": "ok"}
        raw = ""
        start = time.monotonic()
        try:
            raw, model_version = generate(
                key, model, case_context(case), notes=source_notes(case), baseline=mode == "baseline",
                temperature=temperature, max_steps=max_steps, simple_language=simple_language,
            )
            record["model_version"] = model_version
            if mode == "optimized":
                formatted = parse_advice(raw, max_steps=max_steps)
                lines = [f"# {case['title']}", "", formatted["summary"], ""]
                for index, step in enumerate(formatted["steps"], 1):
                    lines.extend([f"{index}. {step['action']}", f"   - Why it helps. {step['why']}"])
                if formatted["season_tip"]:
                    lines.extend(["", f"**Season check** · {formatted['season_tip']}"])
                lines.extend(["", f"**Check locally** · {formatted['verify']}", "", "## Review references", ""])
                lines.extend(f"- [{source['label']}]({source['url']})" for source in case["sources"])
                (run_dir / f"{case['id']}-formatted.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        except GeminiError as error:
            record["status"] = error.code
            record["message"] = str(error)
        record["elapsed_ms"] = round((time.monotonic() - start) * 1000)
        if raw:
            (run_dir / f"{case['id']}-{mode}.txt").write_text(raw + "\n", encoding="utf-8")
        print(f"{record['case']} {mode} · {record['status']}")
        entries.append(record)
        if record["status"] in {"auth", "model", "request", "quota", "network"}:
            break
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[case["id"] for case in CASES], help="Run one case first as a smoke test.")
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    parser.add_argument("--max-steps", type=int, choices=range(1, MAX_STEPS + 1), default=DEFAULT_STEPS)
    parser.add_argument("--simple-language", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args()
    if not 0 <= args.temperature <= 2:
        parser.error("--temperature must be between 0 and 2.")
    key, configured_model = gemini_settings()
    if not key:
        parser.exit(2, "Set GEMINI_API_KEY in the local .env file before running live validation.\n")
    model = configured_model or DEFAULT_MODEL
    cases = [case for case in CASES if args.case in (None, case["id"])]
    run_root = ROOT / "validation-runs"
    run_root.mkdir(exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="gemini-", dir=run_root))
    results = []
    for case in cases:
        entries = validate(
            case, key, model, run_dir,
            temperature=args.temperature, max_steps=args.max_steps, simple_language=args.simple_language,
        )
        results.extend(entries)
        if entries[-1]["status"] in {"auth", "model", "request", "quota", "network"}:
            break

    manifest = {
        "requested_model": model,
        "prompt_version": PROMPT_VERSION,
        "temperature": args.temperature,
        "max_steps": args.max_steps,
        "simple_language": args.simple_language,
        "run_cases": [case["id"] for case in cases],
        "outputs": results,
    }
    (run_dir / "run.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    case_map = {case["id"]: case for case in cases}
    fields = ["case", "mode", "status", *[item[0] for item in CHECKLIST], "what_to_check", "reference_urls", "review_notes"]
    with (run_dir / "review.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in results:
            case = case_map[row["case"]]
            writer.writerow({
                "case": row["case"],
                "mode": row["mode"],
                "status": row["status"],
                "what_to_check": case["check"],
                "reference_urls": " | ".join(source["url"] for source in case["sources"]),
            })
    print(f"Evidence saved in {run_dir.relative_to(ROOT)}")
    return 0 if len(results) == 2 * len(cases) and all(row["status"] == "ok" for row in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
