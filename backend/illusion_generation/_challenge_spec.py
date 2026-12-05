"""Client presentation and server rules for generated challenges."""

from itertools import combinations, permutations

import numpy as np


def _options(*pairs: tuple[str, str]) -> list[dict]:
    return [{"id": option, "label": label} for option, label in pairs]


def _slider(label: str, minimum: int, maximum: int, **extra) -> dict:
    return {"label": label, "min": minimum, "max": maximum, "step": 1, "default": 0, **extra}


def presentation(category: str, args: dict, rng: np.random.Generator) -> dict:
    config = {}
    shuffle_options = True
    if category == "Blackhole":
        prompt = "Look at the middle of each panel for about 2 seconds. Which panel's centre seems to open up or move the most?"
        input_type = "single_select"
        config["options"] = _options(*((f"panel_{n}", f"Panel {n}") for n in range(1, 4)),
                                     ("none", "None of them"))
        shuffle_options = False
    elif category == "CafeWall":
        prompt = "Look at the two tinted mortar lines. Where do they look closest together?"
        input_type = "single_select"
        config["options"] = _options(("left", "At the left end"), ("right", "At the right end"),
                                     ("same", "The same all along"))
        shuffle_options = False
    elif category == "Chromatic":
        prompt = "Watch the animation, then select the palette that best matches the colors you perceived."
        input_type = "swatch_selector"
        config["options"] = _options(*((letter, f"Palette {letter}") for letter in "ABCD"))
        shuffle_options = False
    elif category == "DakinPexc":
        prompt = "Select all panels where the two marked gray regions look like different shades."
        input_type = "multi_select_image_grid"
        config["options"] = _options(*((str(i + 1), f"Panel {i + 1}") for i in args["panel_positions"]))
        config["none_label"] = "None, they all look the same"
        config["submission_field"] = "selected_panels"
        shuffle_options = False
    elif category == "Dotill":
        prompt = "Look across the grid naturally. Select any numbered dots that seem to fade or vanish."
        input_type = "interactive_canvas_points"
        config["points"] = [{"id": str(zone["number"]), "x": zone["x"], "y": zone["y"]}
                            for zone in args["zone_positions"]]
        config["none_label"] = "I don't see any change"
        config["submission_field"] = "empty_clicks"
        config["selection_order"] = "ascending"
    elif category == "Enigma":
        prompt = "Rest your gaze near the centre of each panel for a few seconds. Select every panel where something seems to shimmer or turn."
        input_type = "multi_select"
        config["options"] = _options(*((f"panel_{n}", f"Panel {n}") for n in range(1, 4)), ("none", "None"))
        config["submission_field"] = "selections"
        config["exclusive_options"] = ["none"]
        shuffle_options = False
    elif category == "Footsteps":
        prompt = "Watch each loop for a few seconds. Which one makes the bars look like they're walking in stops and starts?"
        input_type = "single_select"
        config["options"] = _options(*((f"loop_{n}", f"Loop {n}") for n in range(1, 4)), ("none", "None"))
        shuffle_options = False
    elif category == "Grids2":
        prompt = "Stare at the + for 5 seconds. What happens to the small circles at the corners?"
        input_type = "radio_plus_count_estimate"
        config["options"] = _options(("some_disappear", "Some circles fade or disappear"),
                                     ("all_stay_visible", "All circles stay clearly visible"),
                                     ("circles_change_color", "The circles change color"))
        config["slider"] = _slider("Percentage that seemed to fade at once", 0, 100)
    elif category == "Whiteill":
        prompt = "Compare Bar A and Bar B. Which looks lighter, and by how much?"
        input_type = "comparative_slider"
        config["slider"] = _slider("Apparent brightness difference", -5, 5, step=0.1,
                                   left_label="Bar A looks lighter", right_label="Bar B looks lighter",
                                   center_label="They look identical")
    elif category == "CCOB":
        prompt = "Look at the overall brightness of the Left side versus the Right side. Drag the marker to show which side looks brighter overall."
        input_type = "comparative_slider"
        config["slider"] = _slider("Apparent brightness difference", -5, 5, step=0.1,
                                   left_label="Left side looks much brighter",
                                   right_label="Right side looks much brighter",
                                   center_label="Both sides look equally bright")
    elif category == "KineticCamouflage":
        prompt = ("Watch the stippled grid for 3 seconds (without pausing). Which real object do you perceive "
                  "moving across the scene, and how clear is the motion-defined shape?")
        input_type = "radio_plus_slider"
        objects = [(object_id, object_id.replace("_", " ").replace("-", " ").capitalize())
                   for object_id in args["object_ids"]]
        config["options"] = _options(*objects, ("none", "No hidden object / Niciun obiect"))
        config["slider"] = _slider("Clarity of the motion-camouflaged object", 0, 10,
                                   left_label="Completely hidden / indistinguishable",
                                   right_label="Immediately and clearly recognizable in motion")
    else:
        raise ValueError(category)

    if shuffle_options and "options" in config:
        rng.shuffle(config["options"])
    return {"prompt": prompt, "instruction_hint": "Answer based on your first visual impression.",
            "input_type": input_type, "input_config": config}


def evaluation(category: str, args: dict) -> dict:
    if category in ("Blackhole", "CafeWall", "Footsteps"):
        correct = args["correct_option"]
        passed = {"option_eq": correct}
        failed = {"option_not_in": [correct]}
    elif category == "Chromatic":
        roles = args["answer_space"]["swatch_roles"]
        correct = [letter for letter, swatch in roles.items() if swatch["role"] == "adapted"]
        wrong = [letter for letter in roles if letter not in correct]
        passed = {"any": [{"option_in": correct},
                          {"option_not_in": wrong, "field_in": {"field": "swatch", "value": correct}}]}
        failed = {"any": [{"option_in": wrong}, {"field_in": {"field": "swatch", "value": wrong}}]}
    elif category == "DakinPexc":
        illusion = {str(panel) for panel in args["illusion_panels"]}
        control = {str(panel) for panel in args["control_panels"]}
        panels = sorted(illusion | control)
        accepted = [list(order) for size in range(2, len(panels) + 1)
                    for order in permutations(panels, size) if len(illusion.intersection(order)) >= 2]
        passed = {"option_not_in": ["none"],
                  "field_in": {"field": "selected_panels", "value": accepted}}
        failed = {"any": [{"option_in": ["none"]},
                          {"field_in": {"field": "selected_panels",
                                        "value": [[], *[[panel] for panel in sorted(control)]]}}]}
    elif category == "Dotill":
        points = sorted(str(zone["number"]) for zone in args["zone_positions"])
        accepted = [list(selection) for size in range(2, len(points) + 1)
                    for selection in combinations(points, size)]
        passed = {"option_not_in": ["none"], "field_in": {"field": "empty_clicks", "value": accepted}}
        failed = {"any": [{"option_in": ["none"]}, {"field_eq": {"field": "empty_clicks", "value": []}}]}
    elif category == "Enigma":
        correct = {"field": "selections", "value": [[args["correct_option"]]]}
        passed = {"field_in": correct, "option_not_in": ["none"], "none_selected": False}
        failed = {"any": [{"field_not_in": correct}, {"option_eq": "none"}, {"none_selected": True}]}
    elif category == "Grids2":
        passed = {"option_in": ["some_disappear"], "slider_gte": 10, "slider_lte": 100}
        failed = {"any": [{"option_in": ["all_stay_visible"]}, {"slider_eq": 0}]}
    elif category == "Whiteill":
        side = args["illusion_predicted_side"]
        passed = {"slider_side": side, "slider_abs_gte": 1, "slider_abs_lte": 5}
        opposite = "-" if side == "+" else "+"
        failed = {"any": [{"slider_eq": 0}, {"slider_side": opposite, "slider_abs_gte": 1}]}
    elif category == "CCOB":
        side = args["predicted_brighter_side"]
        passed = {"slider_side": side, "slider_abs_gte": 1, "slider_abs_lte": 5}
        failed = {"slider_eq": 0}
    elif category == "KineticCamouflage":
        correct = args["actual_object"]
        passed = {"option_eq": correct, "slider_gte": 2, "slider_lte": 10}
        failed = {"any": [{"option_not_in": [correct]}, {"slider_lte": 1}]}
    else:
        raise ValueError(category)

    return {"pass_rules": passed, "fail_rules": failed}
