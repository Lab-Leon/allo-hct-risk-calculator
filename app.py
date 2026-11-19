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
.block-container {max-width: 77rem; padding-top: 3rem; padding-bottom: 2rem}
[data-testid="stHeader"] {background: transparent}
.demo-hero {padding: 1.1rem 1.45rem 1.2rem; margin: 0 0 .15rem;
  background: #edf5f6; border: 1px solid #d8e8eb; border-radius: 16px}
.demo-kicker {color: #235d67; letter-spacing: .095em; font-size: .76rem;
  text-transform: uppercase; font-weight: 750; margin: 0 0 .32rem}
.demo-hero h1 {margin: 0; padding: 0; font-size: clamp(1.55rem, 4vw, 2.3rem);
  color: #173848; line-height: 1.1; letter-spacing: -.035em}
.demo-hero p {margin: .5rem 0 0; color: #345562; font-size: .92rem}
.demo-card {border: 1px solid #e0e8ea; border-radius: 13px; padding: .9rem 1rem;
  margin-bottom: .62rem; background: white}
.demo-card h2 {padding: 0; margin: .1rem 0 .3rem; font-size: 1.18rem; color: #173848}
.demo-card p {margin: .25rem 0; color: #3b525c; font-size: .88rem}
.demo-stratum {border-left: 4px solid #147d82}
.demo-stratum.demo-higher {border-left-color: #a04438}
.demo-rates {display: grid; grid-template-columns: 1fr 1fr; gap: .55rem; margin: .65rem 0}
.demo-rate {background: #f2f7f8; border: 1px solid #e1ecee; border-radius: 9px; padding: .5rem .6rem}
.demo-rate b {display: block; font-size: 1.33rem; line-height: 1.2; color: #183b48}
.demo-rate span {font-size: .8rem; color: #345562}
.demo-card .demo-note, .demo-note {font-size: .78rem; color: #425d66; line-height: 1.35}
.demo-inputs {display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
  column-gap: .5rem; margin: .3rem 0 0; font-size: .81rem}
.demo-inputs dt, .demo-inputs dd {margin: 0; padding: .26rem 0; border-bottom: 1px solid #eef3f4}
.demo-inputs dt {color: #405c65}
.demo-inputs dd {font-weight: 600; color: #173848; overflow-wrap: anywhere}
.demo-chart {margin: .65rem 0 .35rem}
.demo-chart-row {display: grid; grid-template-columns: minmax(7.4rem, 1fr) minmax(4.3rem, 1.05fr) 3.1rem;
  gap: .38rem; align-items: center; padding: .23rem 0; border-bottom: 1px solid #eef3f4}
.demo-field {font-size: .82rem; color: #234652; line-height: 1.14}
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
.demo-footer {margin-top: .1rem; color: #425d66; font-size: .78rem}
@media (max-width: 720px) {
  .block-container {padding-top: 2.6rem}
  .demo-hero {padding: .85rem 1rem}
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
    terms = "".join(
        f"<dt>{escape(label)}</dt><dd>{escape(profile['inputs'][key])}</dd>"
        for key, label in LABELS.items()
    )
    return f'<dl class="demo-inputs">{terms}</dl>'


def contribution_chart(contributions: dict) -> str:
    # One scale for every profile and horizon. Bar text carries the exact display
    # value so the direction and magnitude remain interpretable without color.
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
        number = f"{value:+.2f}" if abs(value) >= 0.005 else "0.00"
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
          <div class="demo-kicker">Interactive research demonstration · Model release {DATA["version"]}</div>
          <h1>Early mortality stratification after allo-HCT</h1>
          <p>Explore two prediction horizons for the same fictional pre-transplant profiles.</p>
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

    overview, explanation = st.columns([.97, 1.08], gap="small")
    with overview:
        st.html(
            f"""
            <section class="demo-card demo-stratum demo-{stratum}">
              <div class="demo-kicker">{escape(profile["label"])} · {escape(horizon["label"])}</div>
              <h2>{STRATA[stratum]}</h2>
              <p>{escape(profile["description"])}</p>
              <p class="demo-note">{escape(horizon["model"])} · Threshold fixed in P5628</p>
            </section>
            <section class="demo-card">
              <h2>Observed mortality by stratum</h2>
              <p class="demo-note">P5679 external evaluation · Records with known {escape(horizon["label"].lower())} outcomes</p>
              <div class="demo-rates">
                {observed_rate("Lower stratum", horizon["lower"])}
                {observed_rate("Higher stratum", horizon["higher"])}
              </div>
              <p class="demo-note">External AUC {horizon["auc"]:.3f} · Observed-to-expected ratio {horizon["oe"]:.3f}</p>
            </section>
            """
        )
        with st.expander("View 10 fictional input values"):
            st.html(profile_inputs(profile))

    with explanation:
        st.html(
            f"""
            <section class="demo-card">
              <h2>Grouped SHAP contributions</h2>
              <p class="demo-note">Percentage-point contributions to the base model output relative to the P5628 reference.</p>
              <div class="demo-legend"><b>← Lower model output</b><b>Higher model output →</b></div>
              {contribution_chart(result["shap"])}
              <p class="demo-note">The research stratum uses the calibrated score and frozen threshold. SHAP describes model behavior and has no causal interpretation.</p>
            </section>
            """
        )
    st.html(
        '<p class="demo-footer">Fixed fictional examples only. For research and education. '
        'The cohort percentages are observed group proportions. The demonstrator does not supply '
        'individual mortality probabilities or clinical recommendations.</p>'
    )


if __name__ == "__main__":
    main()
