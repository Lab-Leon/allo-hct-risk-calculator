"""Streamlit reader companion for the 16 September 2026 study models."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

import streamlit as st


APP_DIR = Path(__file__).resolve().parent
DATA = json.loads((APP_DIR / "demo_data.json").read_text(encoding="utf-8"))
HORIZONS = DATA["horizons"]
PROFILES = DATA["profiles"]
LABELS = DATA["feature_labels"]
STRATA = {"higher": "Higher research stratum", "lower": "Lower research stratum"}

STYLES = """
<style>
.block-container {max-width: 78rem; padding-top: 2.2rem; padding-bottom: 1.4rem}
[data-testid="stHeader"] {background: transparent}
.demo-hero {padding: .95rem 1.35rem 1.05rem; margin: 0 0 .15rem;
  background: #edf5f6; border: 1px solid #d8e8eb; border-radius: 15px}
.demo-kicker {color: #235d67; letter-spacing: .09em; font-size: .74rem;
  text-transform: uppercase; font-weight: 750; margin: 0 0 .25rem}
.demo-hero h1 {margin: 0; padding: 0; font-size: clamp(1.45rem, 3.6vw, 2.05rem);
  color: #173848; line-height: 1.12; letter-spacing: -.03em}
.demo-hero p {margin: .42rem 0 0; color: #345562; font-size: .9rem}
.demo-card {border: 1px solid #dde6e9; border-radius: 13px; padding: .82rem .98rem;
  margin-bottom: .58rem; background: white}
.demo-card h2 {padding: 0; margin: .08rem 0 .28rem; font-size: 1.12rem; color: #173848}
.demo-card p {margin: .22rem 0; color: #3b525c; font-size: .86rem}
.demo-stratum {border-left: 4px solid #147d82}
.demo-stratum.demo-higher {border-left-color: #a04438}
.demo-rates {display: grid; grid-template-columns: 1fr 1fr; gap: .5rem; margin: .55rem 0}
.demo-rate {background: #f2f7f8; border: 1px solid #e1ecee; border-radius: 9px; padding: .46rem .58rem}
.demo-rate b {display: block; font-size: 1.28rem; line-height: 1.18; color: #183b48}
.demo-rate span {font-size: .79rem; color: #345562}
.demo-card .demo-note, .demo-note {font-size: .77rem; color: #425d66; line-height: 1.36}
.demo-inputs {display: grid; grid-template-columns: 1fr 1fr; column-gap: 1.05rem;
  row-gap: .05rem; margin: .38rem 0 0; font-size: .79rem}
.demo-input-item {display: flex; justify-content: space-between; align-items: baseline;
  gap: .45rem; padding: .22rem 0; border-bottom: 1px solid #eef3f4}
.demo-input-k {color: #405c65; white-space: nowrap}
.demo-input-v {font-weight: 600; color: #173848; text-align: right; overflow-wrap: anywhere}
.demo-chart {margin: .62rem 0 .4rem}
.demo-chart-row {display: grid; grid-template-columns: minmax(8.6rem, 1.05fr) minmax(4.5rem, 1.05fr) 3.4rem;
  gap: .42rem; align-items: center; padding: .24rem 0; border-bottom: 1px solid #eef3f4}
.demo-field {font-size: .82rem; color: #234652; line-height: 1.16}
.demo-value {font-size: .81rem; font-variant-numeric: tabular-nums; text-align: right; color: #173848}
.demo-plot {position: relative; height: .78rem; background: #f1f6f7; border-radius: 4px; overflow: hidden}
.demo-plot::after {content: ""; position: absolute; left: 50%; top: 0; bottom: 0;
  border-left: 1px solid #6d858e}
.demo-mark {position: absolute; height: .52rem; top: .13rem; min-width: 0; border-radius: 3px}
.demo-negative {right: 50%; background: #137f86}
.demo-positive {left: 50%; background: #b75443}
.demo-legend {font-size: .77rem; color: #3b525c; display: flex; gap: 1rem; flex-wrap: wrap}
.demo-legend b:first-child {color: #066873}
.demo-legend b:last-child {color: #963e2d}
.demo-footer {margin-top: .15rem; color: #425d66; font-size: .77rem; line-height: 1.38}
@media (max-width: 720px) {
  .block-container {padding-top: 2rem}
  .demo-hero {padding: .85rem 1rem}
  .demo-inputs {grid-template-columns: 1fr}
}
</style>
"""


def sync_selection() -> None:
    st.query_params.from_dict({
        "horizon": st.session_state["demo_horizon"],
        "profile": st.session_state["demo_profile"],
    })


def valid_selection(parameter: str, options: dict, default: str) -> str:
    value = st.query_params.get(parameter, default)
    return value if value in options else default


def observed_rate(label: str, counts: dict) -> str:
    events, total = counts["events"], counts["n"]
    return (
        f'<div class="demo-rate"><span>{label}</span><b>{events / total:.1%}</b>'
        f'<span>{events:,} / {total:,} deaths</span></div>'
    )


def profile_inputs(profile: dict) -> str:
    items = "".join(
        '<div class="demo-input-item">'
        f'<span class="demo-input-k">{escape(label)}</span>'
        f'<span class="demo-input-v">{escape(profile["inputs"][key])}</span>'
        "</div>"
        for key, label in LABELS.items()
    )
    return f'<div class="demo-inputs">{items}</div>'


def format_shap_pp(value: float) -> str:
    if abs(value) < 0.005:
        return "0.00"
    if value < 0:
        return f"\u2212{abs(value):.2f}"
    return f"+{value:.2f}"


def contribution_chart(contributions: dict) -> str:
    # One shared scale across all profiles and horizons.
    scale = 100 * max(
        abs(value)
        for profile in PROFILES.values()
        for result in profile["results"].values()
        for value in result["shap"].values()
    )
    rows = []
    for key, raw in sorted(contributions.items(), key=lambda entry: -abs(entry[1])):
        value = 100 * raw
        width = 50 * abs(value) / scale
        direction = "negative" if value < 0 else "positive"
        number = format_shap_pp(value)
        rows.append(
            '<div class="demo-chart-row">'
            f'<span class="demo-field">{escape(LABELS[key])}</span>'
            f'<span class="demo-plot" aria-hidden="true"><i class="demo-mark demo-{direction}" '
            f'style="width:{width:.5f}%"></i></span><span class="demo-value">{number}</span></div>'
        )
    return f'<div class="demo-chart">{"".join(rows)}</div>'


def main() -> None:
    st.set_page_config(page_title="Allo-HCT mortality stratification", layout="wide")
    st.html(STYLES)
    st.html(
        f"""
        <section class="demo-hero">
          <div class="demo-kicker">Interactive research companion · Frozen model release {DATA["version"]}</div>
          <h1>Early mortality stratification after allo-HCT</h1>
          <p>Explore the frozen day-100 and day-180 models across three hand-authored fictional pre-transplant profiles (no patient-data entry).</p>
        </section>
        """
    )

    st.session_state.setdefault("demo_horizon", valid_selection("horizon", HORIZONS, "100d"))
    st.session_state.setdefault("demo_profile", valid_selection("profile", PROFILES, "profile-b"))
    horizon_column, profile_column = st.columns([1, 1])
    with horizon_column:
        horizon_key = st.radio(
            "Prediction horizon", list(HORIZONS), format_func=lambda key: HORIZONS[key]["label"],
            key="demo_horizon", horizontal=True, on_change=sync_selection,
        )
    with profile_column:
        profile_key = st.selectbox(
            "Fictional profile", list(PROFILES), format_func=lambda key: PROFILES[key]["label"],
            key="demo_profile", on_change=sync_selection,
        )
    horizon = HORIZONS[horizon_key]
    profile = PROFILES[profile_key]
    result = profile["results"][horizon_key]
    stratum = result["stratum"]

    overview, explanation = st.columns([1.02, 1.04], gap="small")
    with overview:
        st.html(
            f"""
            <section class="demo-card demo-stratum demo-{stratum}">
              <div class="demo-kicker">{escape(profile["label"])} · {escape(horizon["label"])}</div>
              <h2>{STRATA[stratum]}</h2>
              <p>{escape(profile["description"])}</p>
              <p class="demo-note">{escape(horizon["model"])} · Frozen development OOF cutoff = {horizon["threshold"]:.4f}</p>
            </section>
            <section class="demo-card">
              <h2>Observed evaluation-cohort mortality by stratum</h2>
              <p class="demo-note">Separate-cohort external evaluation · Records with known {escape(horizon["label"].lower())} status</p>
              <div class="demo-rates">
                {observed_rate("Lower stratum", horizon["lower"])}
                {observed_rate("Higher stratum", horizon["higher"])}
              </div>
              <p class="demo-note">External AUC {horizon["auc"]:.3f} · O/E ratio {horizon["oe"]:.3f} · Cox HR {horizon["hr"]:.2f} (95% CI {horizon["hr_ci_low"]:.2f} to {horizon["hr_ci_high"]:.2f})</p>
            </section>
            <section class="demo-card">
              <h2>10 fictional input values</h2>
              {profile_inputs(profile)}
            </section>
            """
        )

    with explanation:
        st.html(
            f"""
            <section class="demo-card">
              <h2>Grouped SHAP contributions</h2>
              <p class="demo-note">Signed percentage-point shifts to base-model output relative to the frozen development-cohort empirical reference (n = 25).</p>
              <div class="demo-legend"><b>← Lower model output</b><b>Higher model output →</b></div>
              {contribution_chart(result["shap"])}
              <p class="demo-note">Stratum assignment uses the development-calibrated score and fixed cutoff. Negative partial contributions for moderate pulmonary comorbidity or mild hepatic disease reflect multivariable reweighting conditional on composite HCT-CI score, not clinical protection. SHAP describes model behavior without causal interpretation.</p>
            </section>
            """
        )
    st.html(
        '<p class="demo-footer">Fixed fictional examples only. For research, methodological inspection, and education. '
        'Cohort percentages are observed evaluation-cohort group proportions; because external O/E ratios are below 1.0, '
        'this companion does not supply individual mortality probabilities or clinical treatment recommendations.</p>'
    )


if __name__ == "__main__":
    main()
