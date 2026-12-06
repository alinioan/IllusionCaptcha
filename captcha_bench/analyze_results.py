"""
Data Analysis & Slide-Ready Visualization Script for Illusion CAPTCHA VLM Benchmark.

Reads `captcha_results.csv` (and optionally `manifest.json` for chance baselines
and media types), computes summary statistics + Monte Carlo session bypass rates,
and exports high-resolution (300 DPI) presentation-ready charts to `plots/`.

Usage:
    python analyze_results.py
    python analyze_results.py --csv captcha_results.csv --manifest manifest.json --model-name "Gemma 3 4B"
    python analyze_results.py --dark   # Generate dark-background charts for dark slide decks
"""

import argparse
import json
import math
import random
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Styling & Theme Configuration
# ---------------------------------------------------------------------------
def configure_theme(dark: bool = False) -> dict:
    if dark:
        palette = {
            "bg": "#0F172A",
            "card": "#1E293B",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "grid": "#334155",
            "pass": "#34D399",
            "fail": "#F87171",
            "parse_err": "#FBBF24",
            "accent": "#38BDF8",
            "accent2": "#A78BFA",
            "baseline": "#CBD5E1",
        }
    else:
        palette = {
            "bg": "#FFFFFF",
            "card": "#F8FAFC",
            "text": "#0F172A",
            "muted": "#64748B",
            "grid": "#E2E8F0",
            "pass": "#0D9488",
            "fail": "#E11D48",
            "parse_err": "#D97706",
            "accent": "#2563EB",
            "accent2": "#7C3AED",
            "baseline": "#475569",
        }

    plt.rcParams.update({
        "figure.facecolor": palette["bg"],
        "axes.facecolor": palette["bg"],
        "savefig.facecolor": palette["bg"],
        "text.color": palette["text"],
        "axes.labelcolor": palette["text"],
        "xtick.color": palette["muted"],
        "ytick.color": palette["text"],
        "axes.edgecolor": palette["grid"],
        "grid.color": palette["grid"],
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
    })
    return palette


# ---------------------------------------------------------------------------
# Statistics Helpers
# ---------------------------------------------------------------------------
def wilson_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Return (lower_err, upper_err) for a 95% Wilson score interval (in 0..100)."""
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + z**2 / (4 * n)) / n)) / denom
    low = max(0.0, center - half) * 100
    high = min(1.0, center + half) * 100
    return (max(0.0, p * 100 - low), max(0.0, high - p * 100))


def simulate_bypass_rates(
    df: pd.DataFrame,
    k_values: range = range(1, 11),
    n_sessions: int = 10_000,
    seed: int = 42,
) -> pd.DataFrame:
    """Monte Carlo bypass rate for uniform random vs. stratified-by-category sampling."""
    rng = random.Random(seed)
    outcomes = df["passed"].tolist()
    by_cat = {cat: grp["passed"].tolist() for cat, grp in df.groupby("category")}
    categories = list(by_cat.keys())
    n_total = len(outcomes)

    rows = []
    for k in k_values:
        # Uniform random sampling without replacement
        if n_total >= k:
            uni_passes = sum(all(rng.sample(outcomes, k)) for _ in range(n_sessions))
            uni_rate = 100.0 * uni_passes / n_sessions
        else:
            uni_rate = np.nan

        # Stratified sampling: sample k distinct categories, then 1 challenge from each
        if len(categories) >= k:
            strat_passes = sum(
                all(rng.choice(by_cat[c]) for c in rng.sample(categories, k))
                for _ in range(n_sessions)
            )
            strat_rate = 100.0 * strat_passes / n_sessions
        else:
            strat_rate = np.nan

        rows.append({"k": k, "uniform_pct": uni_rate, "stratified_pct": strat_rate})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Data Loading & Enrichment
# ---------------------------------------------------------------------------
def load_data(csv_path: Path, manifest_path: Path | None) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["passed"] = df["passed"].astype(str).str.strip().str.lower() == "true"

    def is_valid_json(val) -> bool:
        if pd.isna(val):
            return False
        s = str(val).strip()
        if s in ("", "{}", "null", "None"):
            return False
        try:
            parsed = json.loads(s)
            return isinstance(parsed, dict) and len(parsed) > 0
        except Exception:
            return False

    df["valid_json"] = df["parsed_json"].apply(is_valid_json)
    df["outcome"] = np.where(
        df["passed"],
        "Passed",
        np.where(df["valid_json"], "Incorrect (Valid JSON)", "Parse Error"),
    )

    # Optionally enrich with manifest metadata (chance_baseline, media_type)
    df["media_type"] = "unknown"
    df["chance_baseline"] = np.nan
    if manifest_path and manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        meta = {}
        for ch in manifest.get("challenges", []):
            cid = ch["challenge_id"]
            ans_space = ch.get("generation", {}).get("answer_space", {})
            baseline = ans_space.get("chance_baseline")
            if baseline is None and ch.get("input_type") == "swatch_selector":
                opts = ch.get("input_config", {}).get("options", [])
                baseline = 1.0 / len(opts) if opts else np.nan
            meta[cid] = {
                "media_type": ch.get("media_type", "unknown"),
                "chance_baseline": baseline if baseline is not None else np.nan,
            }
        df["media_type"] = df["challenge_id"].map(lambda x: meta.get(x, {}).get("media_type", "unknown"))
        df["chance_baseline"] = df["challenge_id"].map(lambda x: meta.get(x, {}).get("chance_baseline", np.nan))

    return df


def build_category_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for cat, grp in df.groupby("category"):
        n = len(grp)
        passed = int(grp["passed"].sum())
        parse_err = int((~grp["valid_json"]).sum())
        wrong = n - passed - parse_err
        rate = 100.0 * passed / n
        ci_low, ci_high = wilson_ci(passed, n)
        baseline = grp["chance_baseline"].dropna().mean() * 100 if grp["chance_baseline"].notna().any() else np.nan
        rows.append({
            "category": cat,
            "total": n,
            "passed": passed,
            "wrong_valid_json": wrong,
            "parse_errors": parse_err,
            "pass_rate_pct": rate,
            "ci_low": ci_low,
            "ci_high": ci_high,
            "parse_success_pct": 100.0 * (n - parse_err) / n,
            "chance_baseline_pct": baseline,
        })
    return pd.DataFrame(rows).sort_values("pass_rate_pct", ascending=True).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Plot Generators (300 DPI, Slide-Ready)
# ---------------------------------------------------------------------------
def plot_category_pass_rates(
    cat_df: pd.DataFrame,
    overall_rate: float,
    model_name: str,
    pal: dict,
    out_path: Path,
):
    fig, ax = plt.subplots(figsize=(10, max(5.2, 0.55 * len(cat_df) + 1.8)))
    y = np.arange(len(cat_df))

    ax.barh(
        y,
        cat_df["pass_rate_pct"],
        height=0.62,
        color=pal["accent"],
        alpha=0.9,
        zorder=3,
    )
    ax.errorbar(
        cat_df["pass_rate_pct"],
        y,
        xerr=[cat_df["ci_low"], cat_df["ci_high"]],
        fmt="none",
        ecolor=pal["muted"],
        elinewidth=1.4,
        capsize=3,
        zorder=4,
    )

    # Chance baseline diamond markers where available
    has_base = cat_df["chance_baseline_pct"].notna()
    if has_base.any():
        ax.scatter(
            cat_df.loc[has_base, "chance_baseline_pct"],
            y[has_base],
            marker="D",
            s=42,
            color=pal["parse_err"],
            edgecolors=pal["bg"],
            linewidths=0.8,
            zorder=5,
            label="Random-Guess Baseline",
        )

    ax.axvline(
        overall_rate,
        color=pal["fail"],
        linestyle="--",
        linewidth=1.6,
        zorder=2,
        label=f"Overall Mean ({overall_rate:.1f}%)",
    )

    for idx, row in cat_df.iterrows():
        label_x = min(row["pass_rate_pct"] + row["ci_high"] + 1.8, 102)
        ax.text(
            label_x,
            idx,
            f'{row["pass_rate_pct"]:.1f}%  ({row["passed"]}/{row["total"]})',
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color=pal["text"],
        )

    ax.set_yticks(y)
    ax.set_yticklabels(cat_df["category"], fontweight="bold")
    ax.set_xlim(0, 118)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax.grid(axis="x", linestyle=":", alpha=0.7, zorder=0)
    ax.spines[["top", "right"]].set_visible(False)

    ax.set_xlabel("Pass Rate (with 95% Wilson CI)")
    ax.set_title(f"{model_name} — Pass Rate by Optical Illusion Category", pad=14, loc="left")
    ax.legend(frameon=False, loc="lower right")

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_outcome_breakdown(cat_df: pd.DataFrame, model_name: str, pal: dict, out_path: Path):
    fig, ax = plt.subplots(figsize=(10, max(5.2, 0.55 * len(cat_df) + 1.8)))
    y = np.arange(len(cat_df))

    p_pct = 100.0 * cat_df["passed"] / cat_df["total"]
    w_pct = 100.0 * cat_df["wrong_valid_json"] / cat_df["total"]
    e_pct = 100.0 * cat_df["parse_errors"] / cat_df["total"]

    ax.barh(y, p_pct, height=0.62, color=pal["pass"], label="Passed", zorder=3)
    ax.barh(y, w_pct, left=p_pct, height=0.62, color=pal["fail"], label="Incorrect (Valid JSON)", zorder=3)
    ax.barh(y, e_pct, left=p_pct + w_pct, height=0.62, color=pal["parse_err"], label="Parse Error ({})", zorder=3)

    for idx in range(len(cat_df)):
        if p_pct.iloc[idx] >= 12:
            ax.text(p_pct.iloc[idx] / 2, idx, f"{p_pct.iloc[idx]:.0f}%", va="center", ha="center", color="#FFFFFF", fontweight="bold", fontsize=9)
        if w_pct.iloc[idx] >= 12:
            ax.text(p_pct.iloc[idx] + w_pct.iloc[idx] / 2, idx, f"{w_pct.iloc[idx]:.0f}%", va="center", ha="center", color="#FFFFFF", fontweight="bold", fontsize=9)
        if e_pct.iloc[idx] >= 12:
            ax.text(p_pct.iloc[idx] + w_pct.iloc[idx] + e_pct.iloc[idx] / 2, idx, f"{e_pct.iloc[idx]:.0f}%", va="center", ha="center", color="#FFFFFF", fontweight="bold", fontsize=9)

    ax.set_yticks(y)
    ax.set_yticklabels(cat_df["category"], fontweight="bold")
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlabel("Share of Challenges")
    ax.set_title(f"{model_name} — Perceptual Failure vs. Formatting Failure", pad=14, loc="left")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.10), ncol=3)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_input_type_performance(df: pd.DataFrame, model_name: str, pal: dict, out_path: Path):
    grp = (
        df.groupby("input_type")
        .agg(total=("passed", "size"), passed=("passed", "sum"))
        .assign(pass_rate_pct=lambda d: 100.0 * d["passed"] / d["total"])
        .sort_values("pass_rate_pct", ascending=True)
        .reset_index()
    )

    fig, ax = plt.subplots(figsize=(9.5, max(4.2, 0.6 * len(grp) + 1.6)))
    y = np.arange(len(grp))
    ax.barh(y, grp["pass_rate_pct"], height=0.58, color=pal["accent2"], alpha=0.9, zorder=3)

    for idx, row in grp.iterrows():
        ax.text(
            row["pass_rate_pct"] + 1.5,
            idx,
            f'{row["pass_rate_pct"]:.1f}%  ({int(row["passed"])}/{int(row["total"])})',
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color=pal["text"],
        )

    ax.set_yticks(y)
    ax.set_yticklabels(grp["input_type"].str.replace("_", " ").str.title(), fontweight="bold")
    ax.set_xlim(0, 115)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax.grid(axis="x", linestyle=":", alpha=0.7, zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlabel("Pass Rate")
    ax.set_title(f"{model_name} — Performance by Interaction / Input Type", pad=14, loc="left")

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_bypass_curve(sim_df: pd.DataFrame, model_name: str, pal: dict, out_path: Path):
    fig, ax = plt.subplots(figsize=(9.5, 5.2))

    ax.plot(
        sim_df["k"],
        sim_df["uniform_pct"],
        marker="o",
        linewidth=2.4,
        color=pal["accent"],
        label="Uniform Random Sampling",
        zorder=4,
    )
    ax.fill_between(sim_df["k"], sim_df["uniform_pct"], color=pal["accent"], alpha=0.12, zorder=2)

    if sim_df["stratified_pct"].notna().any():
        ax.plot(
            sim_df["k"],
            sim_df["stratified_pct"],
            marker="s",
            linewidth=2.2,
            linestyle="--",
            color=pal["pass"],
            label="Stratified (Distinct Categories)",
            zorder=4,
        )

    # Highlight k = 5 (webapp default)
    row5 = sim_df.loc[sim_df["k"] == 5]
    if not row5.empty and pd.notna(row5["uniform_pct"].iloc[0]):
        val5 = row5["uniform_pct"].iloc[0]
        ax.axvline(5, color=pal["fail"], linestyle=":", linewidth=1.6, zorder=3)
        ax.scatter([5], [val5], s=95, color=pal["fail"], zorder=5)
        ax.annotate(
            f"Webapp Setting (k=5)\nBypass Rate: {val5:.2f}%",
            xy=(5, val5),
            xytext=(5.45, min(val5 + 14, 88)),
            fontsize=10,
            fontweight="bold",
            color=pal["fail"],
            arrowprops={"arrowstyle": "->", "color": pal["fail"], "lw": 1.4},
            bbox={"boxstyle": "round,pad=0.35", "facecolor": pal["card"], "edgecolor": pal["fail"], "lw": 1},
        )

    ax.set_xticks(sim_df["k"])
    ax.set_ylim(0, 105)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.grid(True, linestyle=":", alpha=0.7, zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlabel("Number of CAPTCHA Challenges Required per Session (k)")
    ax.set_ylabel("Full-Session Bypass Probability")
    ax.set_title(f"{model_name} — Simulated CAPTCHA Bypass Rate vs. Session Length", pad=14, loc="left")
    ax.legend(frameon=False, loc="upper right")

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_executive_dashboard(
    df: pd.DataFrame,
    cat_df: pd.DataFrame,
    sim_df: pd.DataFrame,
    model_name: str,
    pal: dict,
    out_path: Path,
):
    """Single 16:9 widescreen slide figure combining KPIs, category chart, and bypass curve."""
    fig = plt.figure(figsize=(16, 9))
    gs = fig.add_gridspec(3, 12, height_ratios=[0.55, 0.95, 3.6], hspace=0.42, wspace=0.7)

    # Title banner
    ax_title = fig.add_subplot(gs[0, :])
    ax_title.axis("off")
    ax_title.text(
        0.0,
        0.65,
        f"Illusion CAPTCHA Benchmark — {model_name}",
        fontsize=22,
        fontweight="bold",
        color=pal["text"],
    )
    ax_title.text(
        0.0,
        0.05,
        f"Evaluated on {len(df)} challenges across {df['category'].nunique()} optical illusion categories (10,000 Monte Carlo sessions)",
        fontsize=12,
        color=pal["muted"],
    )

    # KPI Cards
    overall_rate = 100.0 * df["passed"].mean()
    parse_rate = 100.0 * df["valid_json"].mean()
    row5 = sim_df.loc[sim_df["k"] == 5]
    bypass5 = row5["uniform_pct"].iloc[0] if not row5.empty and pd.notna(row5["uniform_pct"].iloc[0]) else 0.0
    hardest = cat_df.iloc[0]

    kpis = [
        ("OVERALL PASS RATE", f"{overall_rate:.1f}%", f"{int(df['passed'].sum())}/{len(df)} challenges", pal["accent"]),
        ("5-TEST BYPASS RATE", f"{bypass5:.2f}%", "Webapp session (k = 5)", pal["fail"]),
        ("JSON PARSE RATE", f"{parse_rate:.1f}%", f"{int((~df['valid_json']).sum())} parse errors", pal["pass"]),
        ("HARDEST ILLUSION", str(hardest["category"]), f"{hardest['pass_rate_pct']:.1f}% pass rate", pal["accent2"]),
    ]

    for i, (label, val, sub, color) in enumerate(kpis):
        ax_kpi = fig.add_subplot(gs[1, i * 3 : (i + 1) * 3])
        ax_kpi.set_facecolor(pal["card"])
        ax_kpi.set_xticks([])
        ax_kpi.set_yticks([])
        for sp in ax_kpi.spines.values():
            sp.set_edgecolor(pal["grid"])
            sp.set_linewidth(1.2)
        ax_kpi.text(0.08, 0.76, label, fontsize=9, fontweight="bold", color=pal["muted"], transform=ax_kpi.transAxes)
        ax_kpi.text(0.08, 0.36, val, fontsize=20, fontweight="bold", color=color, transform=ax_kpi.transAxes)
        ax_kpi.text(0.08, 0.10, sub, fontsize=9.5, color=pal["muted"], transform=ax_kpi.transAxes)

    # Left panel: Category pass rates
    ax_left = fig.add_subplot(gs[2, :7])
    y = np.arange(len(cat_df))
    ax_left.barh(y, cat_df["pass_rate_pct"], height=0.62, color=pal["accent"], alpha=0.9, zorder=3)
    ax_left.axvline(overall_rate, color=pal["fail"], linestyle="--", linewidth=1.4, zorder=2)
    for idx, row in cat_df.iterrows():
        ax_left.text(
            row["pass_rate_pct"] + 1.5,
            idx,
            f'{row["pass_rate_pct"]:.1f}%',
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color=pal["text"],
        )
    ax_left.set_yticks(y)
    ax_left.set_yticklabels(cat_df["category"], fontweight="bold")
    ax_left.set_xlim(0, 112)
    ax_left.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax_left.grid(axis="x", linestyle=":", alpha=0.7, zorder=0)
    ax_left.spines[["top", "right"]].set_visible(False)
    ax_left.set_title("Pass Rate by Illusion Category", loc="left", pad=10)

    # Right panel: Bypass curve
    ax_right = fig.add_subplot(gs[2, 7:])
    ax_right.plot(sim_df["k"], sim_df["uniform_pct"], marker="o", lw=2.3, color=pal["accent"], label="Uniform")
    ax_right.fill_between(sim_df["k"], sim_df["uniform_pct"], color=pal["accent"], alpha=0.12)
    if sim_df["stratified_pct"].notna().any():
        ax_right.plot(sim_df["k"], sim_df["stratified_pct"], marker="s", lw=2.0, ls="--", color=pal["pass"], label="Stratified")
    ax_right.axvline(5, color=pal["fail"], linestyle=":", linewidth=1.5)
    ax_right.scatter([5], [bypass5], s=80, color=pal["fail"], zorder=5)
    ax_right.set_xticks(sim_df["k"])
    ax_right.set_ylim(0, 105)
    ax_right.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax_right.grid(True, linestyle=":", alpha=0.7, zorder=0)
    ax_right.spines[["top", "right"]].set_visible(False)
    ax_right.set_xlabel("Tests per CAPTCHA Session (k)")
    ax_right.set_title("Session Bypass Probability", loc="left", pad=10)
    ax_right.legend(frameon=False, loc="upper right")

    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Analyze CAPTCHA VLM benchmark results and export slide-ready plots.")
    parser.add_argument("--csv", type=Path, default=Path("captcha_results.csv"), help="Path to results CSV")
    parser.add_argument("--manifest", type=Path, default=Path("manifest.json"), help="Optional path to manifest JSON")
    parser.add_argument("--out-dir", type=Path, default=Path("plots"), help="Directory to save PNG plots & summary CSV")
    parser.add_argument("--model-name", type=str, default="Gemma 3 4B", help="Model label for chart titles")
    parser.add_argument("--dark", action="store_true", help="Use dark theme for dark slide decks")
    parser.add_argument("--mc-sessions", type=int, default=10_000, help="Number of Monte Carlo trials per k")
    args = parser.parse_args()

    if not args.csv.exists():
        raise FileNotFoundError(f"Results file not found: {args.csv}")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    pal = configure_theme(dark=args.dark)

    df = load_data(args.csv, args.manifest if args.manifest.exists() else None)
    cat_df = build_category_summary(df)
    sim_df = simulate_bypass_rates(df, k_values=range(1, 11), n_sessions=args.mc_sessions)

    overall_rate = 100.0 * df["passed"].mean()
    parse_rate = 100.0 * df["valid_json"].mean()

    # Save tabular summaries for easy copy-paste into slides
    cat_df.to_csv(args.out_dir / "summary_by_category.csv", index=False)
    sim_df.to_csv(args.out_dir / "summary_bypass_curve.csv", index=False)

    # Generate all 5 presentation figures
    plot_category_pass_rates(cat_df, overall_rate, args.model_name, pal, args.out_dir / "01_pass_rate_by_category.png")
    plot_outcome_breakdown(cat_df, args.model_name, pal, args.out_dir / "02_outcome_breakdown_stacked.png")
    plot_input_type_performance(df, args.model_name, pal, args.out_dir / "03_pass_rate_by_input_type.png")
    plot_bypass_curve(sim_df, args.model_name, pal, args.out_dir / "04_captcha_bypass_curve.png")
    plot_executive_dashboard(df, cat_df, sim_df, args.model_name, pal, args.out_dir / "05_executive_dashboard.png")

    # Console summary
    print(f"\n=== {args.model_name} Benchmark Analysis ===")
    print(f"Challenges evaluated : {len(df)}")
    print(f"Overall pass rate    : {overall_rate:.2f}% ({int(df['passed'].sum())}/{len(df)})")
    print(f"JSON parse rate      : {parse_rate:.2f}%")
    row5 = sim_df.loc[sim_df["k"] == 5]
    if not row5.empty:
        print(f"5-Test Bypass (Unif) : {row5['uniform_pct'].iloc[0]:.2f}%")
        if pd.notna(row5["stratified_pct"].iloc[0]):
            print(f"5-Test Bypass (Strat): {row5['stratified_pct'].iloc[0]:.2f}%")
    print(f"\nSaved 5 high-res (300 DPI) plots and 2 summary CSVs to: {args.out_dir.resolve()}")


if __name__ == "__main__":
    main()
