# Project Engineering Guidelines

## Project Guidelines

The following project guidelines apply to all internal repositories:

- Keep features modular and avoid cross-layer coupling.
- Put configuration in `config.toml` and never hardcode secrets.
- Keep scripts reproducible with `uv run`.
- Add concise logging for setup, ingestion, and retrieval flows.

## Code Review Checklist

- Is configuration read from files or environment?
- Are errors actionable for developers?
- Is behavior covered by at least one verification script?

## Documentation

- Add docs for setup and operational commands.
- Keep examples realistic and copy-paste friendly.
