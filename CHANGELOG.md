# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Rust `1.101.0` (previously `1.100.1`): `rustc`, `cargo` and `rust-std` for
  the `gnu` and `musl` targets, SHA-256 pinned for `x86_64` and `aarch64`.
  `build.sh` and `build.ps1` install `rust-1.101.0.json`.
- The shared release files (`.github/scripts/`, `.github/workflows/` and
  `tests/test_reference_copy.py`) moved from `kit-ref-6` to `kit-ref-9`
  (through `kit-ref-7` and `kit-ref-8`), following the monorepo's rename from
  `hull-core` to `hull`.
- The recipe check tests assemble `hull-core` from a `hull` checkout
  (`HULL_REFERENCE_DIR`, or else the sibling `hull`).

### Fixed

- The registration hint of `build.sh` and `build.ps1` names every Hull
  wrapper, `hull-opal` included, in the order of `README.md`.
- `README.md` says where the toolchain and mirror libraries live on each
  platform. Recreating the Windows or macOS Podman Machine keeps mirror
  profiles and recipe snapshots on the host: accept the restore prompt of
  `--hull-setup`, or run `hull-core --hull-toolchain restore`, instead of
  registering the recipe and the mirror profile again.
- The Windows host CA commands in `README.md` name the dedicated `hull`
  Podman Machine.
- `README.md` names the seven Hull products, explains the `v1.1.0` archive
  (`1.100.1`) vs. `main` (`1.101.0`) version split under `### Releases`, names
  Homebrew `podman` on macOS and `podman.exe` with WSL on Windows instead of
  Podman Desktop, drops Windows-only `--hull-install` from macOS
  prerequisites, says that `--hull-setup` imports the macOS CAs into `hull`,
  drops "running" from the machine prerequisites, lists `-Arch` for
  `build.ps1`, documents `HULL_REFERENCE_DIR`, and uses
  `tests\build_ps1_tests.ps1` on both Windows test commands (plus `pwsh` on
  Linux or macOS).
- The `check_trusted_dir` docstring in `build.sh` names `hull` instead of
  `hull-core`.

## [1.1.0] - 2026-12-21

### Changed

- The recipes need Hull `v1.2.0` or later, whose sessions provide the guest cache `/hull-cache` and the per-session scratch `/hull-scratch` (hull-core `hull-ref-18` and later). `CARGO_HOME` moves from the session's 128 MiB `/tmp` to `/hull-cache/cargo`, so the registry index and downloaded crates are kept across sessions of the same project. The smoke tests stop with a pointer to the README prerequisites in a session that lacks the two directories.
- The README installs, upgrades and rolls back the kit from its verified GitHub Release, extracted under `~/kits/` or `C:\Kits\`, instead of a clone of `main`. Cloning, smoke tests and host unit tests moved to the section "Maintainers: working from a clone".
- When the kit has no `tests/` directory to register from, `build.sh` and `build.ps1` now tell the operator to move the kit into a subdirectory such as `~/kits/` or `C:\Kits\`, instead of cloning it again.
- The release packaging (hull-core `kit-ref-4`) refuses a README whose release archive names or download paths name another version than `VERSION`, or that names no archive of `VERSION`.

### Pinned components

- Rust `1.100.1`: `rustc`, `cargo`, `rust-std` for `gnu` and `musl` targets (SHA-256 pinned for `x86_64` and `aarch64`)
- crates.io mirror profile (`crates-io-mirror-1`)

## [1.0.0] - 2026-12-11

### Added

First stable release. Pinned components:

- Rust 1.100.1: rustc, cargo, rust-std for gnu and musl targets (SHA-256 pinned)

### Fixed

- On Windows, `build.ps1` publishes each toolchain recipe with the read-only attribute, so `--hull-toolchain add` accepts it under default DrvFS permissions; a rebuild replaces a read-only recipe.

### Release process

- Published as a GitHub Release with reproducible source archives, `SHA256SUMS` and build provenance attestations, gated by kit CI and the operator smoke record `release-smoke.json` (x86_64 and aarch64).
