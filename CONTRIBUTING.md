# Contributing to Folder Compare

Thanks for helping improve Folder Compare. This repository is the single
source of truth for the app (it replaced the manually-built ZIP archives
that used to be shared through a separate repo).

## Setup

Requirements: **64-bit Python 3.11+** and Windows x64 to run/build the app.

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

> Only `PySide6-Essentials` is used (Core/Gui/Widgets/Svg). Please do not
> depend on Addons modules (QtWebEngine, QtMultimedia, …) — they balloon
> the build by hundreds of MB and are explicitly excluded in
> `FolderCompare.spec`.

## Running the tests

The engines, HTML report, and version scripts are pure-stdlib and testable
without Qt:

```bat
python -m unittest discover -s tests -v
python scripts/bump_version.py --check
```

Headless UI smoke test (constructs the real window, no display needed):

```bat
set QT_QPA_PLATFORM=offscreen
python tests/smoke_ui.py
```

CI runs all of the above: engine tests on Ubuntu with Python 3.11–3.13,
plus the UI smoke test on Windows.

## Product principles (please keep them)

- **UI stays minimal and English-only.** No extra explanatory text in the
  interface; clarity over decoration. Inspired by Apple HIG:
  Clarity · Deference · Depth.
- **Dark theme, Barlow font** (weights 200–700 are bundled; register new
  weights in `app/fonts.py`).
- **Comparing never modifies the compared folders.** Writing happens only
  through the explicit *Copy to A / Copy to B* actions, which never
  overwrite an existing file and verify size + SHA-256 after copying.
- **Keep work off the UI thread.** Hashing/copying run in `app/worker.py`
  background threads with progress and cancellation.

## Pull requests

1. Branch from `main`, keep the change focused.
2. Add/update tests for engine, copy, report, or script changes.
3. Run the test commands above.
4. Add a `CHANGELOG.md` entry under `[Unreleased]` (Added / Changed /
   Fixed / Removed) — release notes are generated from it.
5. Do **not** bump the version in a normal PR. Version bumps happen at
   release time with `python scripts/bump_version.py X.Y.Z` (see README →
   Versioning & releasing) so versions and tags never drift apart.

## Reporting bugs

Use the bug-report issue template and include: Folder Compare version,
Windows version, exact steps, and (if relevant) a redacted report excerpt.
Never attach private file contents.
