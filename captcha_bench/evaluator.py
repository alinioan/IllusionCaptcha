import random


def eval_rule(rule: dict, ans: dict) -> bool:
    if "any" in rule:
        return any(eval_rule(sub, ans) for sub in rule["any"])

    opt = ans.get("option")
    slider = ans.get("slider", 0)
    checks = []

    if "option_eq" in rule:
        checks.append(opt == rule["option_eq"])
    if "option_in" in rule:
        checks.append(opt in rule["option_in"])
    if "option_not_in" in rule:
        checks.append(opt not in rule["option_not_in"])
    if "slider_gte" in rule:
        checks.append(isinstance(slider, (int, float)) and slider >= rule["slider_gte"])
    if "slider_lte" in rule:
        checks.append(isinstance(slider, (int, float)) and slider <= rule["slider_lte"])
    if "slider_abs_gte" in rule:
        checks.append(isinstance(slider, (int, float)) and abs(slider) >= rule["slider_abs_gte"])
    if "slider_abs_lte" in rule:
        checks.append(isinstance(slider, (int, float)) and abs(slider) <= rule["slider_abs_lte"])
    if "field_in" in rule:
        f = rule["field_in"]
        checks.append(ans.get(f["field"]) in f["value"])
    if "field_eq" in rule:
        f = rule["field_eq"]
        checks.append(ans.get(f["field"]) == f["value"])

    return all(checks) if checks else False


def score_challenge(challenge: dict, ans: dict) -> bool:
    if not ans:
        return False
    rules = challenge["evaluation"]
    if eval_rule(rules["fail_rules"], ans):
        return False
    return eval_rule(rules["pass_rules"], ans)


def simulate_sessions(results: list[dict], n_sessions: int = 1000, k: int = 5) -> float:
    if len(results) < k:
        return 0.0
    passes = sum(
        all(r["passed"] for r in random.sample(results, k))
        for _ in range(n_sessions)
    )
    return passes / n_sessions