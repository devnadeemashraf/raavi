# Contributing

Bug reports and pull requests are welcome. For a larger change, open an issue first.

Run `start.bat` once, then `uv sync` for the developer tools.

| Task | Command |
|---|---|
| Tests | `uv run pytest` |
| Lint, format | `uv run ruff check .`, `uv run ruff format .` |
| Server | `uv run python -m backend.server` |
| Interface with live reload | `npm run dev` in `frontend` |
| Interface type-check and build | `npm run build` in `frontend` |
| Website, plain files in `docs/` | `uv run python -m http.server 7880 -d docs` |

- The tests need neither the models nor a graphics card.
- `start.bat` removes the developer tools again. Run `uv sync` to get them back.
- Keep the audio free of musical instruments. The background is vocal-only, and effects are real sounds.
- Never commit a recording of a person without their permission. `data/` is ignored for that reason.
