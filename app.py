from __future__ import annotations

import streamlit as st


st.set_page_config(
    page_title="Allo-HCT Research Demonstrator — Maintenance",
    page_icon="🧪",
    layout="centered",
)

st.title("Allo-HCT Research Demonstrator")
st.warning("The previous single-patient probability interface has been retired.")

st.markdown(
    """
This site is temporarily limited to a research-method notice while the accompanying
manuscript and model package are being revised.

- Model development used a **public synthetic benchmark**, not a real registry cohort.
- The submitted models showed **modest external discrimination and poor calibration**.
- Race and ethnicity are being excluded from the revised-primary models.
- The prior interface's individual probabilities and patient-level explanations are
  no longer available.

If the frozen revised analysis passes all prespecified checks, this page may be replaced
by a batch-only research stratification demonstrator. That version will accept only
deidentified research CSV batches and will return relative research-stratum labels and
data-quality warnings—never individual probabilities, patient-level SHAP values,
treatment advice, or surveillance recommendations.
"""
)

st.error("Not for clinical decision-making, diagnosis, prognosis, counseling, or patient care.")

st.caption(
    "No patient input is accepted on this maintenance page. "
    "Model lineage, performance, calibration limits, version, and hashes will be shown "
    "before any revised demonstrator is activated."
)
