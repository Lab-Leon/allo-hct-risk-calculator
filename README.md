# Allo-HCT Early Mortality Stratification — Interactive Research Companion

Live application: **https://allo-hct-risk-calculator.streamlit.app**

This Streamlit research companion accompanies the audited CIBMTR real-cohort modeling study (*Development and Separate-Cohort External Evaluation of Early All-Cause Mortality Stratification Models After Allogeneic Hematopoietic Cell Transplantation*, frozen model release `2026-09-16`).

## Scope and Clinical-Safety Boundary

- **Fixed fictional profiles only**: Presents three hand-authored fictional pre-transplant profiles (`Profile A`, `Profile B`, and `Profile C`) evaluated across two horizons (`Day 100` and `Day 180`).
- **No patient-data entry or file upload**: Intentionally omits interactive clinical data entry and individual mortality probability readouts because external calibration in the external evaluation cohort showed systematic overprediction (observed-to-expected ratios of `0.773` at day 100 and `0.724` at day 180).
- **Zero CIBMTR record redistribution**: The app reads exclusively from `demo_data.json`, which stores only aggregate evaluation-cohort stratum proportions, external discrimination/calibration/hazard metrics, and exact precomputed grouped SHAP attributions for the three fictional profiles. No CIBMTR workbooks, individual study records, background rows, or model binaries are included.

## Running Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Select a prediction horizon (`Day 100` or `Day 180`) and a fictional profile (`Profile A`–`Profile C`) to inspect the assigned research stratum, all 10 clinical predictor values, grouped SHAP contributions (percentage-point shifts relative to the frozen development-cohort empirical background), and observed evaluation-cohort mortality by stratum.

Deep links are supported via query parameters:
- `?horizon=100d&profile=profile-b`
- `?horizon=180d&profile=profile-b`
- `?horizon=100d&profile=profile-a`

## Model Summary

| Horizon | Model family | Shared predictors | Frozen development OOF cutoff | Evaluation AUC | Evaluation O/E ratio | Evaluation Cox HR (95% CI) |
| --- | --- | --- | --- | --- | --- | --- |
| Day 100 | Elastic-net logistic regression | 10 clinical variable groups | 0.1108 | 0.688 | 0.773 | 2.85 (2.07 to 4.04) |
| Day 180 | Ridge logistic regression | 10 clinical variable groups | 0.1960 | 0.690 | 0.724 | 2.66 (2.03 to 3.66) |

*Note on multivariable SHAP interpretation*: Because the composite `HCT-CI` score is included alongside overlapping binary comorbidity indicators (`Moderate pulmonary comorbidity`, `Mild hepatic disease`, and `Treated diabetes`), negative partial SHAP contributions for pulmonary or mild hepatic comorbidity reflect multivariable reweighting conditional on the composite score rather than clinical protection.
