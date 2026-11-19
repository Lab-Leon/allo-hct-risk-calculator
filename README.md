# Allo-HCT early mortality stratification

This Streamlit demonstrator accompanies the 16 September 2026 real-cohort analysis. It offers three hand-authored fictional profiles and uses the model outputs generated for those profiles at day 100 and day 180. The interface has no patient-data entry or file upload.

Run the application with:

    streamlit run app.py

Select a horizon and a profile to see the corresponding research stratum, grouped SHAP contributions and observed mortality by stratum in the P5679 external cohort. To open a specific view, use the URL parameters `horizon=100d` or `horizon=180d` and `profile=profile-a` through `profile-c`.

The day-100 elastic-net logistic model and day-180 ridge logistic model were developed in P5628 using the same 10 clinical variable groups. The fictional research strata were calculated with the frozen development calibration and thresholds. The signed grouped SHAP values describe changes to the base-model output in percentage points relative to the same P5628 background used for the manuscript SHAP analysis. The page serves precomputed results from `demo_data.json`, which contains no source records, background rows or model binaries. The displayed external proportions are calculated over cases with known outcomes at the selected horizon. The fixed examples are for research and education.

The files under `model_assets/` and `raw_feature_pipeline_utils.py` belong to the historical calculator release. The current application reads only `demo_data.json`.
