## What changed

<!-- One or two sentences. Link the issue if there is one. -->

## Type

- [ ] Bug fix
- [ ] Feature
- [ ] Refactor / internal
- [ ] Docs / tooling

## Checklist

- [ ] Tests added or updated (`python -m unittest discover -s tests -v` passes)
- [ ] UI smoke test passes (`python tests/smoke_ui.py`, offscreen)
- [ ] `CHANGELOG.md` updated under `[Unreleased]`
- [ ] No version bump (bumps happen at release time via `scripts/bump_version.py`)
- [ ] UI text stays minimal and English-only; no new heavy PySide6 Addons imports
- [ ] Compared folders are never modified outside explicit Copy to A/B
