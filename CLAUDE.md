# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

A multi-tab Streamlit app for legal professionals to compare two settlement scenarios (A and B) against the expected value of litigation, with negotiation-round tracking, present-value calculations, risk scoring, and JSON export.

## Running the App

```bash
pip install streamlit pandas numpy plotly python-dateutil
streamlit run app.py
```

No `requirements.txt` is present; install dependencies manually.

## Architecture

Three files with clear separation of concerns:

| File | Role |
|---|---|
| `app.py` | Streamlit UI, session state management, backup/restore, tab rendering |
| `calculator.py` | `SettlementComparisonCalculator` — all financial math |
| `validators.py` | Pure validation functions; no Streamlit imports |

### Data Flow

1. All Streamlit widgets write directly into `st.session_state` via explicit `key=` parameters.
2. `get_all_inputs()` in `app.py` aggregates the entire session state into a plain dict.
3. That dict is passed to `validate_settlement_inputs()` (returns `{valid, errors, warnings}`) and then to `calculator.calculate_settlement_comparison()`.
4. The results dict flows back to the UI for rendering metrics, charts, and recommendations.

### Calculator (`calculator.py`)

- `calculate_settlement_comparison(inputs)` is the main entry point; it calls four sub-methods and returns a unified results dict.
- Present value per payment uses `(1 + annual_rate)^(months/12)` as the discount factor. Payments on or before today use a factor of 1.0.
- Payment structures: `Lump Sum`, `2 Payments` (6-month gap), `3 Payments` (6-month gaps), `Quarterly for 1 Year`. `python-dateutil.relativedelta` handles all date arithmetic.
- Risk scoring: four factors (business relationship, publicity, enforcement difficulty, litigation uncertainty) each scored 0–3, summed out of 12. Score ≥ 8 → settlement strongly recommended; ≥ 5 → preferred; ≥ 3 → consider; < 3 → litigation viable.

### Persistence (`app.py`)

- Backup files are written to `backups/settlement_backup_{safe_name}.json`, keyed by case name.
- `get_backup_filename()` is temporarily monkey-patched via `globals()` during load operations to redirect `load_user_data()` to a specific backup file. This is intentional — do not refactor away.
- Auto-save runs on every tab render but skips the write if an MD5 hash of the serialized data matches the previous save (`_last_save_hash`).
- Date fields (`mediation_date`, `first_payment_date_a`, `first_payment_date_b`) and `negotiation_history` timestamps require special handling during JSON round-trip (ISO string ↔ `date`/`datetime`).

## Key Conventions

- `validators.py` must never import from Streamlit. Validators operate purely on the input dict and return structured result dicts.
- `SettlementComparisonCalculator` is instantiated once and stored in `st.session_state['calculator']` for the lifetime of the session.
- `format_currency()` renders negative values as `-$X`, not `($X)`.
- Keys excluded from JSON backup: `calculator`, `calculation_results`, `settlement_inputs`, `show_clear_success`, `show_reset_confirm`, `perform_reset`, `data_loaded`, `_last_save_hash`.
