# Changelog

All notable changes to Folder Compare are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> Versions up to 1.1.2 were distributed as manually built ZIP archives.
> Starting with the migration of the source into this repository, releases
> are built automatically by GitHub Actions (see
> `.github/workflows/release.yml`) and published as GitHub Releases.
> The per-version notes below were reconstructed from the delivered
> 1.0.0 / 1.1.0 / 1.1.1 / 1.1.2 archives.

## [Unreleased]

### Added

- GitHub Actions CI: engine/copy/script tests on Ubuntu (Python 3.11–3.13)
  plus a Windows UI smoke test that constructs the real `MainWindow`.
- GitHub Actions release workflow: pushing a `vX.Y.Z` tag (after verifying
  it matches `VERSION`) builds the Windows x64 app, runs the tests, creates
  `FolderCompare_vX.Y.Z_x64_Windows.zip` + `SHA256SUMS.txt`, and publishes a
  GitHub Release whose notes are extracted from this changelog. A manual
  `workflow_dispatch` run builds the same artifacts without releasing.
- `scripts/bump_version.py` — one command bumps/checks the version in
  `VERSION`, `app/__init__.py`, `version_info.txt` and the `build.bat`
  fallback (the runtime version now comes from `app.__version__` only).
- `scripts/release_notes.py` — extracts a single version section from this
  file for release notes; fails loudly on a missing/empty section.
- Professional repository scaffolding: rewritten README, MIT `LICENSE`,
  `CONTRIBUTING.md`, issue/PR templates, `.gitignore`, and a generated
  sample HTML report in `docs/sample-report.html`.

### Changed

- `main.py` reads the application version from `app.__version__` instead of
  a hard-coded string, so there is one less place to keep in sync.

## [1.1.2] - 2026-12-31

### Fixed

- `build.bat` no longer re-downloads dependencies on every build or for
  every extracted copy/version. The build environment now lives outside
  the project at `%LOCALAPPDATA%\FolderCompareBuild\venv`, is created once
  with `--system-site-packages` (so a PySide6/PyInstaller already installed
  in your own Python is reused with zero downloads), and is reused by
  every later run. Dependencies are installed only once, into a shared
  pip cache, when neither location already provides them.

### Removed

- Project-local `.venv\` folders from older versions are no longer created;
  deleting old ones frees roughly 700 MB each.

## [1.1.1] - 2026-12-31

### Fixed

- Build size: `requirements.txt` now installs **`PySide6-Essentials`**
  (QtCore/QtGui/QtWidgets/QtSvg only) instead of the full `PySide6`
  metapackage, which also pulls in the unused Addons (QtWebEngine,
  Multimedia, Charts, QML/Quick, 3D, …). The local virtual environment
  shrank from ~674 MB to ~245 MB.
- `FolderCompare.spec` excludes every heavy Addon module and filters their
  binaries/datas out of the PyInstaller output, so they never ship even if
  present on the build machine.
- `build.bat` deletes the PyInstaller `build\` work folder after a
  successful build.

## [1.1.0] - 2026-12-31

### Added

- **Copy to A / Copy to B** — after a comparison, copy the files that exist
  only in Folder B into Folder A (and vice versa), preserving relative
  paths and subfolders. Existing destination files are never overwritten,
  files present on both sides with different content are never touched,
  every copy is verified by size + SHA-256, progress and cancellation are
  supported, and the HTML report is regenerated afterwards.
- `app/copy_engine.py` with `copy_missing_files()` / `apply_copy_outcome()`,
  background `CopyWorker`/`CopyThread`, and `tests/test_copy.py`.

## [1.0.0] - 2026-12-31

### Added

- Initial Windows x64 (Intel) desktop app built with PySide6:
  select two folders and compare their contents recursively by relative
  path, file size, and SHA-256 (8 MiB streaming chunks, background thread
  with progress and Cancel).
- Classification into *identical*, *different* (size and/or content),
  *only in Folder A*, and *only in Folder B*.
- Standalone dark HTML report (`Documents\FolderCompare Reports\…` by
  default, **Open Report** / **Save As…** in the UI) listing **Incomplete
  Files first**, then Identical Files, with name, relative path, size and
  SHA-256 per row and a live filter box.
- Minimal dark UI in English, inspired by Apple Human Interface Guidelines
  (Clarity · Deference · Depth): frameless window with macOS-style traffic
  lights, layered materials, drag & drop of folders onto either card,
  swap A/B button, summary stats, last-folder/window-geometry persistence.
- Bundled Barlow font in weights 200–700 (`assets/fonts/`).
- `build.bat` automatic Windows x64 build: PyInstaller onedir/windowed app
  from `FolderCompare.spec` (version stamped from `version_info.txt`),
  portable `FolderCompare_vX.Y.Z_x64_Windows.zip`, numeric `VERSION` file.
- Unit tests for the compare engine and HTML report ordering.

[Unreleased]: https://github.com/PaRHaM-M0/Folder-Compare/compare/v1.1.2...HEAD
[1.1.2]: https://github.com/PaRHaM-M0/Folder-Compare/releases/tag/v1.1.2
[1.1.1]: https://github.com/PaRHaM-M0/Folder-Compare/releases/tag/v1.1.1
[1.1.0]: https://github.com/PaRHaM-M0/Folder-Compare/releases/tag/v1.1.0
[1.0.0]: https://github.com/PaRHaM-M0/Folder-Compare/releases/tag/v1.0.0
