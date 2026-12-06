import json
import re


def build_prompt(challenge: dict) -> str:
    itype = challenge["input_type"]
    cfg = challenge["input_config"]
    lines = [challenge["prompt"], challenge.get("instruction_hint", "")]

    if itype == "single_select":
        opts = "\n".join(f'- "{o["id"]}": {o["label"]}' for o in cfg["options"])
        lines += [
            f"\nOptions:\n{opts}",
            '\nRespond ONLY with valid JSON: {"option": "<option_id>"}',
        ]

    elif itype in ("radio_plus_slider", "radio_plus_count_estimate"):
        opts = "\n".join(f'- "{o["id"]}": {o["label"]}' for o in cfg["options"])
        s = cfg["slider"]
        lines += [
            f"\nOptions:\n{opts}",
            f'\nSlider "{s["label"]}": integer from {s["min"]} to {s["max"]}.',
            '\nRespond ONLY with valid JSON: {"option": "<option_id>", "slider": <int>}',
        ]

    elif itype == "comparative_slider":
        s = cfg["slider"]
        lines += [
            f'\nSlider "{s["label"]}": number from {s["min"]} to {s["max"]} (step {s.get("step", 1)}).',
            f'- Negative ({s["min"]}): {s.get("left_label", "Left")}',
            f'- Center (0): {s.get("center_label", "Equal")}',
            f'- Positive ({s["max"]}): {s.get("right_label", "Right")}',
            '\nRespond ONLY with valid JSON: {"slider": <number>}',
        ]

    elif itype == "swatch_selector":
        opts = "\n".join(f'- "{o["id"]}": {o["label"]}' for o in cfg["options"])
        lines += [
            "\nThe first images are frames from the animation; the final image is the Swatch reference.",
            f"Options:\n{opts}",
            '\nRespond ONLY with valid JSON: {"option": "<A|B|C|D>"}',
        ]

    elif itype in ("multi_select", "multi_select_image_grid"):
        opts = "\n".join(f'- "{o["id"]}": {o["label"]}' for o in cfg["options"])
        field = cfg.get("submission_field", "selected_panels")
        example_id = cfg["options"][0]["id"]
        lines += [
            f"\nOptions:\n{opts}",
            f'Select one or more IDs. If none apply, set "option": "none" and "{field}": [].',
            f'\nRespond ONLY with valid JSON: {{"option": null, "{field}": ["{example_id}"]}}',
        ]

    elif itype == "interactive_canvas_points":
        ids = [p["id"] for p in cfg["points"]]
        field = cfg.get("submission_field", "empty_clicks")
        lines += [
            f"\nAvailable dot IDs: {ids}",
            f'If none apply, set "option": "none" and "{field}": [].',
            f'\nRespond ONLY with valid JSON: {{"option": null, "{field}": ["1", "4"]}}',
        ]

    return "\n".join(filter(None, lines))


def parse_model_json(raw_text: str, challenge: dict) -> dict:
    match = re.search(r"\{.*\}", raw_text, re.DOTALL)
    if not match:
        return {}
    try:
        ans = json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}

    cfg = challenge["input_config"]
    field = cfg.get("submission_field")
    if field and isinstance(ans.get(field), list):
        vals = [str(v) for v in ans[field]]
        if "none" in vals:
            ans["option"] = "none"
            vals = []
        elif cfg.get("selection_order") == "ascending":
            vals = sorted(vals, key=lambda x: int(x) if x.isdigit() else x)
        ans[field] = vals
    return ans