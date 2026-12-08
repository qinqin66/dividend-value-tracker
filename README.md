
# Dividend-Value Relative Allocation Tracker

A daily monitoring dashboard for the relative performance
of CSI Dividend Index and Shanghai Composite Index.

## Indices

| Index | Code |
|---|---|
| Shanghai Composite Index | 000001 |
| CSI Dividend Index | 000922 |

## Core indicator

R(t) = CSI Dividend Close(t) / Shanghai Composite Close(t)

## Historical benchmarks

- Fixed baseline: 2010-01-01 to 2026-12-04
- Rolling baseline: 3 years
- Rolling baseline: 5 years
- Rolling baseline: 10 years

## Features

- Daily official CSIndex historical data retrieval
- Historical ratio calculation
- Fixed and rolling historical percentiles
- Historical ratio thresholds
- Relative allocation signals
- Interactive Plotly charts
- Historical CSV download
- GitHub Actions scheduled updates

## Installation

Python 3.11 recommended.

```bash
pip install -r requirements.txt

python tracker.py --full

streamlit run app.py
```

## Deployment

1. Create a public GitHub repository.
2. Upload all project files.
3. Enable GitHub Actions write permissions:
   Settings -> Actions -> General ->
   Workflow permissions -> Read and write permissions.
4. Run the workflow manually for initial data retrieval.
5. Connect the repository to Streamlit Community Cloud.
6. Select app.py as the application entry point.
7. Deploy and obtain your public URL.

Streamlit Cloud:
https://share.streamlit.io/

## Daily update

GitHub Actions runs on weekdays at 16:30 Beijing time.

The application retains historical data and calculates
the latest available ratio.

## Important methodology

Shanghai Composite Index is a broad-market proxy,
not a pure value-factor index.

The ratio measures relative performance rather than
absolute valuation.

Allocation signals are research references, not
automated trading instructions.

