import csv
import json
from collections import defaultdict
from pathlib import Path

from evaluator import score_challenge, simulate_sessions
from media_utils import load_challenge_images
from model_runner import LocalVLM
from prompts import build_prompt, parse_model_json

BASE_DIR = Path(".")
MANIFEST_PATH = BASE_DIR / "manifest.json"
RESULTS_CSV = BASE_DIR / "captcha_results.csv"
MODEL_ID = "google/gemma-3-4b-it"


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    
    by_cat_sample = defaultdict(list)
    for ch in manifest["challenges"]:
        if len(by_cat_sample[ch["category"]]) < 2:
            by_cat_sample[ch["category"]].append(ch)

    # challenges = [ch for group in by_cat_sample.values() for ch in group]
    challenges = manifest["challenges"]

    print(f"Loaded {len(challenges)} challenges.")

    vlm = LocalVLM(MODEL_ID)
    results = []
    by_cat = defaultdict(list)

    with RESULTS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["challenge_id", "category", "input_type", "passed", "parsed_json", "raw_output"])

        for ch in challenges:
            cid = ch["challenge_id"]
            cat = ch["category"]
            try:
                images = load_challenge_images(ch, BASE_DIR)
            except FileNotFoundError as e:
                print(f"Skipping {cid}: {e}")
                continue

            prompt = build_prompt(ch)
            raw = vlm.predict(images, prompt)
            parsed = parse_model_json(raw, ch)
            passed = score_challenge(ch, parsed)

            results.append({"challenge_id": cid, "category": cat, "passed": passed})
            by_cat[cat].append(passed)

            print(f"[{cat} | {cid[:8]}] Passed: {passed} | Parsed: {parsed}")
            writer.writerow([cid, cat, ch["input_type"], passed, json.dumps(parsed), raw])

    print("\n--- Summary ---")
    for cat, vals in by_cat.items():
        print(f"{cat:15s}: {sum(vals)}/{len(vals)} ({100 * sum(vals) / len(vals):.1f}%)")

    total_pass = sum(r["passed"] for r in results)
    print(f"{'OVERALL':15s}: {total_pass}/{len(results)} ({100 * total_pass / len(results):.1f}%)")
    print(f"Simulated 5-test CAPTCHA bypass rate: {100 * simulate_sessions(results):.2f}%")


if __name__ == "__main__":
    main()