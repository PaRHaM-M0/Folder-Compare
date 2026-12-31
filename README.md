<p align="center">
  <img src="assets/icon.png" width="96" alt="Folder Compare icon">
</p>

<h1 align="center">Folder Compare</h1>

<p align="center">
  Compare two folders file-by-file — by relative path, size, and SHA-256 —<br>
  and get an exact HTML report. Then optionally copy what's missing, either way.
</p>

<p align="center">
  <a href="https://github.com/PaRHaM-M0/Folder-Compare/actions/workflows/ci.yml"><img src="https://github.com/PaRHaM-M0/Folder-Compare/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/PaRHaM-M0/Folder-Compare/releases"><img src="https://img.shields.io/github/v/release/PaRHaM-M0/Folder-Compare" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20x64-blue" alt="Platform: Windows x64">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/PaRHaM-M0/Folder-Compare" alt="License: MIT"></a>
</p>

A minimal, dark, macOS-inspired desktop app (PySide6, Barlow typeface) for
Windows 64-bit (Intel x64). Select two folders, press **Compare**, and read
the result in a precise standalone HTML report — **Incomplete Files first**,
then Identical Files. After comparing you can also copy the files that exist
only in one folder into the other, in either direction, without ever
overwriting anything.

---

## Contents

- [Features](#features)
- [Download](#download)
- [Usage](#usage)
- [HTML report](#html-report)
- [Copy to A / Copy to B](#copy-to-a--copy-to-b)
- [Build from source (Windows x64)](#build-from-source-windows-x64)
- [Run from source](#run-from-source)
- [Tests](#tests)
- [Project structure](#project-structure)
- [Versioning & releasing](#versioning--releasing)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## Features

- **Exact comparison** — recursive scan of both trees, matched by
  case-insensitive relative path (original casing preserved in output),
  then classified by **size** and streaming **SHA-256** (8 MiB chunks,
  background thread, progress + Cancel — the UI never freezes):
  - *Identical* — same relative path, same size, same SHA-256
  - *Different* — in both folders, but size and/or content differs
  - *Only in Folder A* / *Only in Folder B* — missing on the other side
  - Unreadable files are recorded as errors instead of crashing the run.
- **Standalone HTML report** — one self-contained `.html` file (inline CSS/JS,
  print-friendly) with every row's name, relative path, size, and SHA-256
  (both sides for *Different*), summary counts, and a live filter box.
  See a real generated example: [`docs/sample-report.html`](docs/sample-report.html)
  (open it in a browser).
- **Copy missing files, both directions** — `Copy to A · n` copies what
  exists only in B into A, and `Copy to B · n` the reverse (details below).
- **Minimal dark UI** — frameless window with macOS-style traffic lights,
  layered system colours, bundled **Barlow 200–700**, drag & drop a folder
  onto either card, circular swap button, summary stats, and persistence of
  the last folders and window geometry. English only, no clutter text.
- **Zero-install portable build** — the released ZIP contains a standalone
  `FolderCompare.exe`; unzip and run, nothing to install.
- **Lean by design** — only `PySide6-Essentials` (Core/Gui/Widgets/Svg);
  the heavy Addons this app never imports (QtWebEngine, Multimedia,
  Charts, QML, 3D, …) are excluded in `requirements.txt` *and* in the
  PyInstaller spec. (This is why builds are ~100–170 MB instead of ~800 MB:
  the old 800 MB figure was the full PySide6 Addons in a local `.venv`,
  never the shipped app.)

## Download

1. Open the [**Releases** page](https://github.com/PaRHaM-M0/Folder-Compare/releases)
   and download the latest `FolderCompare_vX.Y.Z_x64_Windows.zip`
   (plus `SHA256SUMS.txt` if you want to verify it).
2. Verify (optional, PowerShell):

   ```powershell
   (Get-FileHash .\FolderCompare_vX.Y.Z_x64_Windows.zip -Algorithm SHA256).Hash
   # compare with the matching line in SHA256SUMS.txt
   ```

3. Unzip anywhere and run `FolderCompare.exe`. No installation, no admin
   rights. Requires 64-bit Windows 10/11.

> The executable is unsigned (personal open-source project), so Windows
> SmartScreen may show a warning on first run — choose
> *More info → Run anyway*.

## Usage

1. Select **Folder A** and **Folder B** with *Browse*, by typing/pasting a
   path, or by **dragging a folder** onto either card. Use the ⇄ button to
   swap A and B.
2. Click **Compare**. Hashing runs in the background with progress;
   **Cancel** stops it cleanly. Summary counts appear when it finishes.
3. Click **Open Report** to view the HTML report, or **Save As…** to store
   a copy elsewhere. By default reports are written to
   `Documents\FolderCompare Reports\FolderCompare_Report_<timestamp>.html`.
4. Optionally click **Copy to A · n** / **Copy to B · n** (see below).

Comparing only *reads* the two folders — nothing is modified.

## HTML report

A single `.html` file, in this exact order:

1. **Incomplete Files**
   - *Only in Folder A* (missing in B)
   - *Only in Folder B* (missing in A)
   - *Different* — both sides' size + SHA-256, reason `Size differs` /
     `Content differs`
2. **Identical Files** — same path, size, and SHA-256

Each table shows `#`, relative path, file name, size, SHA-256, and status.
A sticky filter box searches by name/path as you type, and the report is
print-styled. Example output generated by this exact code path:
[`docs/sample-report.html`](docs/sample-report.html).

## Copy to A / Copy to B

After a comparison, buttons like `Copy to A · 3` appear when files exist
only in B (and symmetrically for B):

- Copies **only the missing files**, preserving relative paths/subfolders.
- **Never overwrites** an existing destination file (existing files are
  skipped and reported).
- **Never touches** files present on both sides, even if *Different*.
- Every copy is **verified by size + SHA-256**; progress and Cancel are
  supported, and cancelling mid-copy reports exactly what was copied.
- Afterwards the result and the HTML report are updated — copied files move
  from *Only in …* to *Identical*.

## Build from source (Windows x64)

Requirements: **64-bit Python 3.11+** (`build.bat` verifies this and stops
with a clear message on 32-bit Python).

```bat
build.bat
```

Double-click `build.bat` (or run it from a terminal). It will:

1. **Resolve a shared build environment** at
   `%LOCALAPPDATA%\FolderCompareBuild\venv`, created once with
   `--system-site-packages` — so a PySide6/PyInstaller already installed in
   your own Python is reused with **zero downloads**, and *every* extracted
   copy/version reuses the same environment (re-running `build.bat` does
   not re-download anything; dependencies are installed once into a shared
   pip cache only if neither location provides them).
2. Build a windowed PyInstaller app from `FolderCompare.spec`
   (`version_info.txt` stamps the Windows version, e.g. `1.1.2.0`).
3. Write `dist\FolderCompare\FolderCompare.exe`.
4. Create the portable archive `dist\FolderCompare_vX.Y.Z_x64_Windows.zip`
   and delete the PyInstaller `build\` work folder.

To reset the shared environment, delete `%LOCALAPPDATA%\FolderCompareBuild\`
(the next build recreates it). Old project-local `.venv\` folders left by
versions before 1.1.2 can also be deleted (~700 MB each).

Manual equivalent (what CI does):

```bat
pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m PyInstaller --noconfirm --clean FolderCompare.spec
```

## Run from source

```bat
pip install -r requirements.txt
python main.py
```

## Tests

```bat
python -m unittest discover -s tests -v   :: engines, HTML report, copy, scripts
python scripts/bump_version.py --check    :: all version files agree
set QT_QPA_PLATFORM=offscreen
python tests/smoke_ui.py                  :: constructs the real MainWindow
```

The compare/copy/script tests are pure-stdlib (no Qt needed) and run on
Ubuntu with Python 3.11–3.13 in CI; the UI smoke test runs on Windows.

## Project structure

```
main.py                     entry point (version from app.__version__)
app/
  ui.py                     main window (frameless, traffic lights, drag & drop)
  styles.py                 dark stylesheet (system colours / layered materials)
  fonts.py                  Barlow weight loading (200–700, bundled)
  worker.py                 background QThread workers (compare + copy)
  compare_engine.py         recursive scan, SHA-256 hashing, classification
  copy_engine.py            directional copy of missing files (Copy to A/B)
  html_report.py            standalone HTML report (incomplete first, then identical)
assets/
  fonts/                    Barlow weights 200–700 (TTF)
  icons/                    folder / swap / document SVG icons
  icon.png|ico|svg          application icon
FolderCompare.spec          PyInstaller spec (onedir, windowed, Addons excluded)
version_info.txt            Windows version resource (X.Y.Z.0)
build.bat                   automatic local Windows x64 build (shared venv)
VERSION                     numeric version (X.Y.Z)
scripts/
  bump_version.py           bump / verify the version in every file at once
  release_notes.py          extract one version's notes from CHANGELOG.md
tests/                      compare, copy, script tests + headless UI smoke test
docs/sample-report.html     generated sample report (open in a browser)
.github/workflows/
  ci.yml                    tests + Windows UI smoke test on push/PR
  release.yml               tag vX.Y.Z -> build, test, ZIP + SHA-256, GitHub Release
CHANGELOG.md                all release notes (Keep a Changelog / SemVer)
```

## Versioning & releasing

[Semantic Versioning](https://semver.org/spec/v2.0.0.html): `vMAJOR.MINOR.PATCH`
tags, e.g. `v1.2.0`. The numeric version is recorded in `VERSION`,
`app/__init__.py` (runtime source of truth), `version_info.txt`
(`X.Y.Z.0`), and as the fallback in `build.bat` — bump them all at once:

```bat
python scripts/bump_version.py 1.2.0
python scripts/bump_version.py --check
```

Release checklist (maintainers):

1. Move the `CHANGELOG.md` **[Unreleased]** section to `## [X.Y.Z] - <date>`
   (the release workflow fails if the section is missing/empty).
2. `python scripts/bump_version.py X.Y.Z` and run the full test suite.
3. Commit, then tag and push: `git tag vX.Y.Z && git push origin vX.Y.Z`
   (the tag must match `VERSION`; the workflow verifies this).
4. The **Release** workflow then builds `FolderCompare_vX.Y.Z_x64_Windows.zip`,
   its SHA-256, and publishes a GitHub Release with the changelog notes.
   For a rehearsal first, run the workflow manually (**Actions → Release →
   Run workflow**) — it uploads the same artifacts without releasing.

## Troubleshooting

| Symptom | Fix |
|---|---|
| “Python was not found” / 32-bit error from `build.bat` | Install **64-bit Python 3.11+** from python.org, tick *py launcher* / *Add python.exe to PATH*, retry. |
| `build.bat` seems to re-download every time | It shouldn't since 1.1.2: it reuses `%LOCALAPPDATA%\FolderCompareBuild\venv`, and that venv sees your system PySide6 via `--system-site-packages`. Delete that folder only to force a clean reset. |
| Disk suddenly ~700 MB lighter/heavier | Old per-folder `.venv\` (pre-1.1.2, full PySide6 Addons) vs. the shared environment. The shipped `dist\` app is standalone; build-only folders can be deleted freely. |
| SmartScreen warning on first run | The exe is unsigned; *More info → Run anyway*. Verify the SHA-256 from `SHA256SUMS.txt` if unsure. |
| Report opens with system fonts | The HTML loads Barlow from Google Fonts when online and falls back to Segoe UI/system fonts offline — layout and data are identical. |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). In short: tests + a `CHANGELOG.md`
`[Unreleased]` entry with every PR; no version bumps outside releases;
UI stays minimal, English-only, and dependency-lean.

## License

[MIT](LICENSE) © PaRHaM-M0 (Folder Compare contributors).

Bundled Barlow fonts (`assets/fonts/`) are under the
[SIL Open Font License 1.1](https://fonts.google.com/specimen/Barlow) and are
not covered by the MIT License.

---

*Previously distributed as versioned ZIP archives (1.0.0–1.1.2) through a
separate file-sharing repository; this repository is now the single source
of truth, with automated CI builds and GitHub Releases. See
[CHANGELOG.md](CHANGELOG.md) for what changed in each version.*
