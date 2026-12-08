# Repository Guidelines

## Project Structure

Cairn Demand lab is a Streamlit app that simulates demand and pricing for a fictional outdoor retailer.

- `streamlit_app.py` wires up navigation, product selection, and URL-bound scenario controls.
- `app_pages/` contains the Forecast, Pricing, and Scenarios pages.
- `utils/model.py` contains synthetic sales history and Monte Carlo calculations. `utils/charts.py` builds ECharts options, and `utils/ui.py` handles shared UI and scenario state.
- `tests/test_app.py` contains headless app checks. Theme settings live in `.streamlit/config.toml`, and logos and icons live in `static/`.

## Local Development

Run these commands from the repository root.

```sh
python3 -m venv ../forecasting-app-venv
source ../forecasting-app-venv/bin/activate
python -m pip install -r requirements.txt pytest
python -m streamlit run streamlit_app.py
python -m pytest tests
```

The first three commands set up an isolated environment with the app dependencies and test runner. Use the Streamlit preview wheel specified in `requirements.txt`. The last two commands launch the app and run the headless tests.

## Database Provisioning

- Database-backed features must use an existing database provisioned outside this project. The environment must supply the connection settings and any required credentials through external configuration, such as environment variables or deployment secrets.
- Application code and project scripts must never create a database automatically, including a local database as a fallback. If the required connection configuration is missing or invalid, report a configuration error for the affected feature without exposing credentials.

## Coding Style

Use four-space indentation, `snake_case` for functions and variables, `PascalCase` for classes, and `UPPER_SNAKE_CASE` for constants. Follow the surrounding type annotations. Reuse the existing `Levers` model and UI helpers when changing scenario controls so URL parameters and saved scenarios stay consistent.

## Testing

Use pytest and `streamlit.testing.v1.AppTest`. Name test files `test_*.py` and test functions `test_<behavior>`. Reuse the `at` fixture for page and widget checks. The suite covers baseline metrics, promo effects, product changes, and page rendering. Keep simulation inputs seeded so assertions are reproducible.

## Commits and Pull Requests

Git history contains one initialization commit, `init version`. Use short, descriptive subjects such as `Fix scenario reset after product switch`. In pull requests, summarize the behavior change, report verification results, and link related issues when available. Include screenshots for visible changes.

## Code Discovery

Use the codebase-memory MCP graph to locate symbols and trace calls. Index the repository if needed. Use text search for literals and configuration.
