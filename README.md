# Paisabazaar App

Small Streamlit-based project for exploring and evaluating credit-card data and prompt/RAG experiments.

## Quick start

- Install dependencies:

```bash
pip install -r requirements.txt
```

- Run the app:

```bash
streamlit run app.py
```

## Key files

- `app.py` — Streamlit frontend.
- `requirements.txt` — Python dependencies.
- `cards_data.json` — (raw) card data used by the app.
- `structured_cards.json`, `structured_cards_v2.json` — normalized card records.
- `credit_card_queries_5000_dataset.csv` — evaluation queries dataset.

## Useful scripts

- `find_missing_cards.py` — identify cards missing from structured data.
- `clean_results.py` — post-process evaluation outputs.
- `evaluate.py` / `evaluate.py` — run evaluation pipelines and produce `eval_results.csv`.
- `prompt_engine.py` — tools to build prompts used by the system.
- `rag_engine.py` — retrieval-augmented generation helpers.

## Data & results

- Evaluation outputs: `eval_results.csv`, `eval_results_v2.csv`.
- `cards_data.json` and `structured_cards*.json` contain the source card information.

## Notes

- A `.gitignore` has been added to exclude virtualenvs, caches, editor settings and large artifacts.
- If you want a more detailed README (API, design, tests), tell me which sections to expand.
