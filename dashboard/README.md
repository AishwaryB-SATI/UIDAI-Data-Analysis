# Recovered Streamlit version

The original dashboard source is retained in app.py. Run from the repository root:

```sh
pip install -r dashboard/requirements.txt
python dashboard/restore.py
streamlit run dashboard/app.py
```

The restore script recreates all exact activity rows from the browser data and restores the simplified map. The full original map and initial build scripts remain in the original saved Aadhaar-Analytics.zip. GitHub Pages serves the separate browser-only dashboard in docs/. Raw source workbooks are not included; source URL and redistribution terms are not independently verified. The hosted data contain only derived activity aggregates; no Aadhaar numbers or personal records.
