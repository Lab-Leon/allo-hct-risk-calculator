from __future__ import annotations

import json
import pickle
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st


APP_DIR = Path(__file__).resolve().parent
ASSET_DIR = APP_DIR / "model_assets"
METADATA_PATH = ASSET_DIR / "metadata.json"

HORIZONS = {"100d": "100 days", "180d": "180 days"}
MODEL_FILES = {
    "100d": "100d_LightGBM_paper_pipeline.pkl",
    "180d": "180d_Logistic_Ridge_paper_pipeline.pkl",
}


@st.cache_resource
def load_package(horizon: str) -> dict:
    with open(ASSET_DIR / MODEL_FILES[horizon], "rb") as handle:
        return pickle.load(handle)


@st.cache_data
def load_metadata() -> dict:
    with open(METADATA_PATH, "r", encoding="utf-8") as handle:
        return json.load(handle)


def parse_encoded_features(group: dict) -> list[str]:
    encoded = group.get("encoded_features", [])
    if isinstance(encoded, str):
        return [item.strip() for item in encoded.split(";") if item.strip()]
    return list(encoded)


def selected_feature_groups(pkg: dict) -> list[dict]:
    features = set(pkg["features"])
    groups = []
    for group in pkg.get("feature_groups", []):
        cols = [col for col in parse_encoded_features(group) if col in features]
        if not cols:
            continue
        groups.append(
            {
                "raw_feature": group["raw_feature"],
                "encoded_features": cols,
                "is_categorical": bool(group.get("is_categorical", len(cols) > 1)),
            }
        )
    return groups


def raw_inputs_to_encoded_frame(pkg: dict, values: dict) -> pd.DataFrame:
    row = {feature: 0.0 for feature in pkg["features"]}
    for group in selected_feature_groups(pkg):
        raw = group["raw_feature"]
        cols = group["encoded_features"]
        value = values.get(raw)
        if group["is_categorical"]:
            encoded_column = value.get("encoded_column") if isinstance(value, dict) else value
            if encoded_column in row:
                row[encoded_column] = 1.0
        else:
            row[cols[0]] = float(value)
    return pd.DataFrame([row], columns=pkg["features"])


def predict_frame(pkg: dict, frame: pd.DataFrame, apply_harmonization: bool) -> np.ndarray:
    features = list(pkg["features"])
    missing = [feature for feature in features if feature not in frame.columns]
    if missing:
        raise ValueError("Missing model columns: " + ", ".join(missing[:12]))
    work = frame.copy()
    work[features] = work[features].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    if apply_harmonization and len(work) > 1:
        work = pkg["harmonizer"].transform(work)
    return pkg["model"].predict_proba(work[features].to_numpy(dtype=float))[:, 1]


def prepared_feature_frame(pkg: dict, frame: pd.DataFrame) -> pd.DataFrame:
    features = list(pkg["features"])
    work = frame.copy()
    work[features] = work[features].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    return work[features].astype(float)


def individual_group_contributions(pkg: dict, row: pd.DataFrame, display_names: dict) -> tuple[pd.DataFrame, float, str]:
    x = prepared_feature_frame(pkg, row)
    model = pkg["model"]
    features = list(pkg["features"])
    feature_to_index = {feature: index for index, feature in enumerate(features)}

    if hasattr(model, "booster_"):
        contrib = np.asarray(model.booster_.predict(x, pred_contrib=True))[0]
        encoded_values = contrib[:-1]
        baseline = float(contrib[-1])
        scale_label = "log-odds contribution"
    elif hasattr(model, "named_steps") and "clf" in model.named_steps:
        clf = model.named_steps["clf"]
        z = model.named_steps["scale"].transform(x) if "scale" in model.named_steps else x.to_numpy(dtype=float)
        encoded_values = z[0] * np.asarray(clf.coef_).reshape(-1)
        baseline = float(np.asarray(clf.intercept_).reshape(-1)[0])
        scale_label = "log-odds contribution"
    else:
        raise ValueError("This model type does not expose individual contribution values.")

    rows = []
    for group in selected_feature_groups(pkg):
        raw = group["raw_feature"]
        indexes = [feature_to_index[col] for col in group["encoded_features"] if col in feature_to_index]
        if not indexes:
            continue
        contribution = float(encoded_values[indexes].sum())
        rows.append(
            {
                "Clinical variable": display_names.get(raw, raw.replace("_", " ").title()),
                "Contribution": contribution,
                "Direction": "Higher predicted risk" if contribution >= 0 else "Lower predicted risk",
            }
        )
    out = pd.DataFrame(rows)
    out["Absolute contribution"] = out["Contribution"].abs()
    return out.sort_values("Absolute contribution", ascending=False).reset_index(drop=True), baseline, scale_label


def plot_individual_contributions(contrib_df: pd.DataFrame, scale_label: str) -> plt.Figure:
    data = contrib_df.head(15).iloc[::-1].copy()
    colors = np.where(data["Contribution"] >= 0, "#B23A48", "#3B6EA8")
    fig, ax = plt.subplots(figsize=(7.4, max(3.6, 0.38 * len(data) + 1.0)), dpi=160)
    ax.barh(data["Clinical variable"], data["Contribution"], color=colors, alpha=0.9)
    ax.axvline(0, color="#222222", linewidth=0.9)
    ax.set_xlabel(scale_label)
    ax.set_ylabel("")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    return fig


def default_index(options: list[dict], preferred: str | None = None) -> int:
    if not options:
        return 0
    if preferred:
        for index, option in enumerate(options):
            if option["label"] == preferred:
                return index
    for index, option in enumerate(options):
        if option["label"].lower() == "no":
            return index
    return 0


def encode_raw_batch(pkg: dict, raw_df: pd.DataFrame, metadata: dict, horizon: str) -> pd.DataFrame:
    display_to_raw = {
        spec["label"]: raw for raw, spec in metadata["features"][horizon].items()
    }
    normalized = raw_df.rename(columns=display_to_raw).copy()
    rows = []
    for _, source_row in normalized.iterrows():
        values = {}
        for group in selected_feature_groups(pkg):
            raw = group["raw_feature"]
            spec = metadata["features"][horizon][raw]
            if group["is_categorical"]:
                value = str(source_row.get(raw, spec.get("default_label", ""))).strip()
                lookup = {option["label"]: option for option in spec["options"]}
                lookup_lower = {option["label"].lower(): option for option in spec["options"]}
                values[raw] = lookup.get(value) or lookup_lower.get(value.lower()) or spec["options"][0]
            else:
                values[raw] = pd.to_numeric(source_row.get(raw, spec["default"]), errors="coerce")
                if pd.isna(values[raw]):
                    values[raw] = spec["default"]
        rows.append(raw_inputs_to_encoded_frame(pkg, values))
    return pd.concat(rows, ignore_index=True)


st.set_page_config(page_title="Allo-HCT Risk Calculator", layout="wide")
metadata = load_metadata()

st.title("Allo-HCT 100-day and 180-day Risk Calculator")
st.caption(
    "Research-use fixed-time risk stratification tool. This application is not intended for direct clinical decision-making."
)

horizon = st.selectbox("Endpoint", list(HORIZONS.keys()), format_func=lambda key: HORIZONS[key])
pkg = load_package(horizon)
threshold = float(metadata["thresholds"][horizon])
display_names = metadata["display_names"]

st.info(
    f"Selected model for {HORIZONS[horizon]}: {metadata['model_names'][horizon]}. "
    f"High-risk threshold: {threshold:.4f}."
)

tab_single, tab_batch, tab_about = st.tabs(["Single patient", "Batch CSV", "About"])

with tab_single:
    st.subheader("Clinical input")
    st.caption(f"The form uses the {len(selected_feature_groups(pkg))} selected original clinical variables for this endpoint.")
    values = {}
    columns = st.columns(3)
    for index, group in enumerate(selected_feature_groups(pkg)):
        raw = group["raw_feature"]
        spec = metadata["features"][horizon][raw]
        with columns[index % 3]:
            if group["is_categorical"]:
                options = spec["options"]
                chosen = st.selectbox(
                    spec["label"],
                    options,
                    index=default_index(options, spec.get("default_label")),
                    format_func=lambda option: option["label"],
                    key=f"{horizon}_{raw}",
                )
                values[raw] = chosen
            else:
                values[raw] = st.number_input(
                    spec["label"],
                    min_value=float(spec["min"]),
                    max_value=float(spec["max"]),
                    value=float(spec["default"]),
                    step=float(spec.get("step", 1.0)),
                    format="%.2f",
                    key=f"{horizon}_{raw}",
                )

    if st.button("Calculate risk", type="primary"):
        encoded_row = raw_inputs_to_encoded_frame(pkg, values)
        risk = float(predict_frame(pkg, encoded_row, apply_harmonization=False)[0])
        risk_group = "High risk" if risk >= threshold else "Low risk"
        col_a, col_b = st.columns(2)
        col_a.metric(f"Predicted {HORIZONS[horizon]} event risk", f"{risk * 100:.1f}%")
        col_b.metric("Risk group", risk_group)

        contrib_df, baseline, scale_label = individual_group_contributions(pkg, encoded_row, display_names)
        st.subheader("Individual feature contribution")
        st.caption(
            "Positive values push the model output toward higher predicted risk; negative values push it toward lower predicted risk. "
            "One-hot encoded columns are aggregated back to original clinical variables."
        )
        st.pyplot(plot_individual_contributions(contrib_df, scale_label), clear_figure=True)
        with st.expander("Show contribution table"):
            st.dataframe(
                contrib_df[["Clinical variable", "Contribution", "Direction"]].style.format({"Contribution": "{:.4f}"}),
                use_container_width=True,
            )
            st.write(f"Model baseline on the {scale_label} scale: {baseline:.4f}")

with tab_batch:
    st.subheader("Batch prediction")
    st.caption(
        "Upload a CSV containing the same clinical-variable labels as the example file. "
        "For cohort-level batch prediction, continuous variables are harmonized using the model's unsupervised location-scale mapping."
    )
    example = pd.DataFrame([metadata["example_raw"][horizon]])
    st.download_button(
        "Download example CSV",
        example.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"example_{horizon}_input.csv",
    )
    uploaded = st.file_uploader("Upload raw clinical-variable CSV", type=["csv"])
    if uploaded is not None:
        raw_df = pd.read_csv(uploaded)
        try:
            encoded = encode_raw_batch(pkg, raw_df, metadata, horizon)
            risks = predict_frame(pkg, encoded, apply_harmonization=True)
            out = raw_df.copy()
            out[f"{horizon}_risk"] = risks
            out[f"{horizon}_risk_group"] = np.where(risks >= threshold, "High risk", "Low risk")
            st.dataframe(out.head(50), use_container_width=True)
            st.download_button(
                "Download predictions",
                out.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"{horizon}_risk_predictions.csv",
            )
        except Exception as exc:
            st.error(str(exc))

with tab_about:
    st.markdown(
        """
        **Intended use.** This application is a research demonstrator accompanying a retrospective multicohort allo-HCT risk-stratification study. It should not be used as a standalone treatment decision tool.

        **Endpoints.** The models estimate source-specific fixed-time event risk at 100 and 180 days after allogeneic hematopoietic cell transplantation.

        **Interpretation.** The reported probability is model output on the development-cohort scale. The high- and low-risk labels use thresholds selected in the development cohort. Individual feature contributions are model attributions, not causal effects.

        **Privacy.** Do not upload identifiable patient information.
        """
    )
