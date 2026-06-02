# Allo-HCT 100-day and 180-day Risk Calculator

This repository contains a lightweight Streamlit research application for fixed-time risk stratification after allogeneic hematopoietic cell transplantation (allo-HCT).

The application provides:

- single-patient 100-day and 180-day risk estimates;
- high- versus low-risk assignment using development-cohort thresholds;
- individual feature-contribution plots aggregated to original clinical variables;
- batch CSV prediction using the same selected clinical-variable form.

## Important Notice

This tool is for research demonstration and model inspection only. It is not intended for direct clinical decision-making, treatment selection, or replacement of clinician judgment.

Do not upload identifiable patient information.

## Repository Structure

```text
.
├── app.py
├── raw_feature_pipeline_utils.py
├── requirements.txt
├── README.md
├── .gitignore
├── .streamlit/
│   └── config.toml
└── model_assets/
    ├── 100d_LightGBM_paper_pipeline.pkl
    ├── 180d_Logistic_Ridge_paper_pipeline.pkl
    └── metadata.json
```

The `metadata.json` file contains display labels, selected-variable metadata, threshold values and non-patient-level defaults for the web form. It does not contain patient-level records.

## Run Locally

```powershell
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push this folder to a public GitHub repository.
2. Go to <https://streamlit.io/cloud>.
3. Select the repository and branch.
4. Set the main file path to:

```text
app.py
```

5. Deploy.

## Citation

If this application is used with the accompanying manuscript, cite the manuscript and the public data resources described therein.
