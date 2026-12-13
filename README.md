# LogCluster — Universal Log Pattern Grouping

A Python-first web app for unsupervised log exploration. LogCluster groups similar log messages, summarizes recurring patterns, and highlights one-off events without requiring labeled data.

## Features

- Dashboard UI built to a product reference: dark navigation rail, aurora hero, KPI cards, trend chart, cluster donut, key insights, top clusters, distribution, and activity feed
- Streamlit app with pasted logs, file uploads, sample data, and CSV export
- CSV, JSON, and JSONL dataset uploads with selectable message and optional reference-label columns
- Unsupervised clustering with scikit-learn TF-IDF and DBSCAN
- Configurable similarity threshold and minimum pattern size
- Format-aware normalization for Linux/syslog, Apache/Nginx access and error logs, JSON records, and generic text
- Automatic normalization of timestamps, IP addresses, UUIDs, hexadecimal IDs, and numbers
- Consistent rare-pattern reporting using the configured minimum event count
- Optional external clustering evaluation with Adjusted Rand Index (ARI) and Normalized Mutual Information (NMI)
- Bounded local analysis: uploads are limited to 10 MiB and each analysis to 2,000 distinct normalized templates
- Pages for overview, log upload, explorer, clusters, rare patterns, analytics, model evaluation, and settings
- Input is analyzed in the local Streamlit app session

## Upload datasets

Choose **Log Upload** in the sidebar and select **Upload a file** for a `.csv`, `.json`, or `.jsonl` dataset. For structured data, choose the column containing log messages and, optionally, a reference-template label column. The app drops blank message rows and keeps selected labels aligned. It reports ARI and NMI only when reference labels are supplied.

Plain-text `.log` and `.txt` files continue to work as one event per line. Linux/syslog timestamps, hosts, and process IDs are excluded from message shapes; Apache/Nginx access request fields and JSON message/source/level fields are normalized before clustering. Other records use generic value normalization.

## Resource limits and evaluation

The local app accepts inputs up to 10 MiB and stops when an analysis exceeds 2,000 distinct normalized templates. These conservative limits reduce memory pressure; they do not represent enterprise-scale or unlimited streaming support. Repeated-pattern coverage is the share of lines in groups meeting the configured minimum size; it is not model accuracy. Rare patterns are groups below that same threshold.

The **LogHub Linux 2k benchmark** button loads the bundled 2,000-line raw sample and its `EventTemplate` labels from `data/`. The app checks message/label row alignment and displays ARI and NMI on the Model Evaluation page. The dataset is included for research/academic use; see [`data/LOGHUB-LICENSE.txt`](data/LOGHUB-LICENSE.txt) for the applicable notice and citation requirements.

## Run locally

```powershell
cd LogCluster-Universal-Log-Pattern-Grouping--main
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

Open the local URL printed by Streamlit. On systems where `py` is not available, replace it with `python`.

## Run tests

```powershell
py -m unittest discover -s tests -v
```

## Project structure

- `app.py` — page routing, upload flow, and Streamlit widgets
- `ui.py` — dashboard styling and HTML/SVG components
- `static/` — full-canvas dashboard background and illustration assets
- `dashboard.py` — dashboard aggregations, rarity thresholds, and external metrics
- `logcluster.py` — log normalization, bounded aggregation, and unsupervised clustering
- `data/` — the small LogHub Linux benchmark and its usage notice
- `tests/` — focused tests for normalization, grouping, evaluation, and input validation
