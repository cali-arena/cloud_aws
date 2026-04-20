# Cloud ETL Analytics Project

## 1. Project Overview
This project establishes a comprehensive, automated data engineering environment mapping macroeconomic and equity APIs into actionable, local / cloud-stored tabular analyses. It acts as an aggressive demonstration of ETL automation using the Medallion framework, maintaining rigid execution defenses at extraction, transformation, and aggregation points.

## 2. Architecture (Medallion)
- **Bronze (Raw / Load):** Fetches verbatim API telemetry payloads (JSON) safely parsing network boundaries.
- **Silver (Cleanse / Schema):** Parses nested dicts into verified CSV objects checking variables instantly.
- **Gold (Aggregated / Modeled):** Reads stage inputs compiling analytical indicators into high-level features for direct business viewing.
- **ML / Notebook:** Extends datasets structurally into readable Python logic and visualization charts.

## 3. Data Sources
- **Alpha Vantage:** Supplying IBM target profile strings and chronologically reversed equity history (API Key authenticated).
- **Banco Central do Brasil (BCB):** Open-access data supplying historical Selic benchmarks.

## 4. Folder Structure
- `src/` - Orchestration pipeline scripts.
- `tmp/` - Dynamic Local storage destination capturing the entire Bronze/Silver/Gold payload.
- `notebooks/` - Analytics payload visualizing the terminal artifacts.

## 5. Setup Instructions
Clone the repository, verify python dependencies (`pip install -r requirements.txt`), and structure an `.env` block explicitly targeting fallbacks:
```env
AWS_ACCESS_KEY_ID=xxx
AWS_SECRET_ACCESS_KEY=xxx
AWS_DEFAULT_REGION=us-east-1
S3_BUCKET_NAME=your_s3_bucket
ALPHA_VANTAGE_API_KEY=xxx
EXECUTION_MODE=S3
```

## 6. Execution Commands
To run the full end-to-end framework, trigger Python iteratively spanning the execution stack:
```bash
# Verify API bindings and S3 connectivity
python3 -m src.utils.validator

# Bronze — fetch raw API payloads and upload to S3
python3 -m src.main

# Silver — normalize and clean raw data
python3 -m src.silver.transform

# Gold — compute aggregated financial metrics
python3 -m src.gold.metrics

# ML — generate short-term price forecast
python3 -m src.ml.forecast
```

## 7. Storage Fallback Framework
The system contains abstract memory handling. If S3 fails execution permissions, updating `.env` parameters to `EXECUTION_MODE=LOCAL_FALLBACK` activates a parallel localized save mirroring absolute mapping directories keeping development 100% unrestricted.

## 8. Known Limitations
- **Alpha Vantage Free Tier:** 25 API calls per day on the free plan. Use `EXECUTION_MODE=LOCAL_FALLBACK` during development to avoid hitting the limit.
- **S3 Permissions:** Ensure the IAM user has no restrictive Permissions Boundary. The project requires `s3:PutObject`, `s3:GetObject`, `s3:HeadBucket`, and `s3:ListBucket` on the target bucket.

## 9. Evidence Checklist
- [x] S3 access validated: `head_bucket`, `put_object`, `get_object` passing in cloud mode.
- [x] Bronze layer: raw JSON payloads stored in `s3://mbas3-aws/bronze/`.
- [x] Silver layer: normalized CSVs stored in `s3://mbas3-aws/silver/`.
- [x] Gold layer: aggregated KPI metrics stored in `s3://mbas3-aws/gold/`.
- [x] ML layer: Linear Regression forecast stored in `s3://mbas3-aws/ml/`.
- [x] Notebook-ready files pushed to `s3://mbas3-aws/notebook/`.
- [x] `analise_final.ipynb` fully executed with 7 dashboard panels.

## 10. How to Run Analytical Notebook
```bash
jupyter notebook notebooks/analise_final.ipynb
```

## 11. Cloud Architecture
```
Alpha Vantage API ──┐
                    ├──► Bronze (S3 raw JSON) ──► Silver (S3 clean CSV) ──► Gold (S3 KPIs) ──► ML (S3 forecast) ──► Notebook
BCB Selic API ──────┘
```
