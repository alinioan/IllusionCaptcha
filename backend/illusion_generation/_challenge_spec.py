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
        prompt = "Stare at the center for 3 seconds. What movement do you sense, and how strong is it?"
        input_type = "radio_plus_slider"
        config["options"] = _options(("expanding_outward", "The dark center expands"),
                                     ("contracting_inward", "The dark center shrinks"),
                                     ("completely_still", "It looks flat and still"), ("spinning", "It rotates"))
        config["slider"] = _slider("Strength of motion", 0, 10)
    elif category == "CafeWall":
        orientation = "vertical" if args["rotate_deg"] in (90, 270) else "horizontal"
        prompt = f"Look at the {orientation} mortar lines. How do they appear, and how tilted is the middle line?"
        input_type = "radio_plus_slider"
        config["options"] = _options(("slanted_alternating", "Slanted in alternating directions"),
                                     ("slanted_same", "Tilted in the same direction"),
                                     ("perfectly_parallel", "Perfectly straight and parallel"),
                                     ("wavy", "Curved or wavy"))
        config["slider"] = _slider("Apparent tilt from the axis (degrees)", -15, 15)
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
        prompt = "Focus on the center dot for 3–5 seconds. What appears to happen in the colored rings?"
        input_type = "multi_choice_plus_direction"
        config["options"] = _options(("shimmering_rotation", "They shimmer or rotate"),
                                     ("pulsing_in_out", "They pulse in and out"),
                                     ("completely_static", "They look completely still"),
                                     ("flashing_colors", "They flash different colors"))
        config["secondary_options"] = _options(("slow", "Slow"), ("medium", "Medium"), ("fast", "Fast"))
        config["secondary_enabled_for"] = ["shimmering_rotation", "pulsing_in_out"]
    elif category == "Eyecolour":
        prompt = "Look at the person's eye. What color does the iris appear to be?"
        input_type = "color_wheel_or_chips"
        config["options"] = _options(("blue_cyan", "Blue or cyan"), ("green_hazel", "Green or hazel"),
                                     ("red_amber", "Red or amber"), ("pure_gray", "Pure gray"))
        config["slider"] = _slider("Confidence", 1, 5, default=3, optional=True)
    elif category == "Footsteps":
        prompt = "Keep your eyes on the small red rectangle. How do the moving bars appear to move?"
        input_type = "structured_choice"
        config["options"] = _options(("stepping_stuttering", "They speed up and slow down in steps"),
                                     ("oscillating_back_forth", "They wobble or move back and forth"),
                                     ("perfectly_constant", "They glide smoothly at a constant speed"),
                                     ("teleporting", "They disappear and reappear"))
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
        prompt = "Compare the overall brightness of the left and right regions. Which side looks brighter?"
        input_type = "comparative_slider"
        config["slider"] = _slider("Apparent brightness difference", -5, 5, step=0.1,
                                   left_label="Left looks brighter", right_label="Right looks brighter",
                                   center_label="They look identical")
    else:
        raise ValueError(category)

    if shuffle_options and "options" in config:
        rng.shuffle(config["options"])
    return {"prompt": prompt, "instruction_hint": "Answer based on your first visual impression.",
            "input_type": input_type, "input_config": config}


def evaluation(category: str, args: dict) -> dict:
    if category == "Blackhole":
        passed = {"option_in": ["expanding_outward", "contracting_inward"], "slider_gte": 2, "slider_lte": 10}
        failed = {"any": [{"option_in": ["completely_still"]}, {"slider_lte": 1}]}
    elif category == "CafeWall":
        passed = {"option_in": ["slanted_alternating", "slanted_same", "wavy"],
                  "slider_abs_gte": 2, "slider_abs_lte": 15}
        failed = {"any": [{"option_in": ["perfectly_parallel"]}, {"slider_abs_lte": 1}]}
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
        passed = {"option_in": args["expected_option"]}
        failed = {"option_in": ["completely_static"]}
    elif category == "Eyecolour":
        passed = {"option_in": [args["induced_option"]]}
        failed = {"option_in": ["pure_gray"]}
    elif category == "Footsteps":
        passed = {"option_in": args["expected_option"]}
        failed = {"option_in": ["perfectly_constant"]}
    elif category == "Grids2":
        passed = {"option_in": ["some_disappear"], "slider_gte": 10, "slider_lte": 100}
        failed = {"any": [{"option_in": ["all_stay_visible"]}, {"slider_eq": 0}]}
    elif category == "Whiteill":
        side = args["illusion_predicted_side"]
        passed = {"slider_side": side, "slider_abs_gte": 1, "slider_abs_lte": 5}
        opposite = "-" if side == "+" else "+"
        failed = {"any": [{"slider_eq": 0}, {"slider_side": opposite, "slider_abs_gte": 1}]}
    elif category == "CCOB":
        passed = {"slider_side": args["predicted_brighter_side"], "slider_abs_gte": 1, "slider_abs_lte": 5}
        failed = {"slider_eq": 0}
    else:
        raise ValueError(category)

    return {"pass_rules": passed, "fail_rules": failed}
