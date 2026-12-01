# Tasks

## 1. Repository Scaffolding, Recipe, and Mirror Profile

- [x] 1.1 Create `.gitignore` and `.gitattributes` enforcing LF line endings for repository text, shell, JSON, Python, Markdown, and PowerShell files; verify `.gitattributes` rules and `git status` reflect only intended files.
- [x] 1.2 Author `recipes/rust.x86_64.json` (schema 2, Rust `1.100.0`, all 5 SHA-256-pinned `static.rust-lang.org` component entries across 4 archives, `path: ["bin", "lib/rustlib/x86_64-unknown-linux-gnu/bin"]`, `CARGO_HOME=/tmp/cargo`, `CARGO_BUILD_TARGET=x86_64-unknown-linux-musl`, `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, `registries: ["crates-io"]`, `default: true`, standalone mirror note `<= 300` chars) and `mirrors/crates-io.json` (schema 1, `id: "crates"`, `ecosystem: "cargo"`, `https://index.crates.io/`, `artifact_bases: [{"base_url": "https://static.crates.io/crates/"}]`, `default: false`); verify both validate cleanly against `sandbox-container/setup/toolchains.py`, `setup/mirrors.py`, and `network/mirror_settings.py`.

## 2. Unix Installer (`build.sh`) and Unit Tests

- [x] 2.1 Implement executable `build.sh` supporting `--arch` (`amd64`/`x64`/`arm64` normalization), `--recipe-dir`, `--mirror-name`, `--mirror-default`, `--no-register-hint`, and `-h`/`--help`, with root refusal, `trusted()` ancestor validation, `0700` directory creation, atomic `0644` writes, exact-byte default copies, and separate `--container-toolchain add` and optional `--container-mirror add`/`verify` hints (entering `tests/` when the kit's parent contains the output directory); verify syntax with `bash -n build.sh`.
- [x] 2.2 Implement `tests/test_build_sh.py` covering default install (`0700`, exact copies `rust-1.100.0.json` and `crates-io-mirror-1.json`, no temp files), `--arch` normalization and unsupported-architecture (`aarch64`/`arm64`/`riscv64`) refusal, custom `--mirror-name` and `--mirror-default` preserving `artifact_bases`, invalid mirror names, atomic reinstall, inside-kit and unsafe-ancestor refusals, home-directory `tests/` hint switching, `--no-register-hint`, and real cross-validation against `sandbox-container/setup/toolchains.py`, `setup/mirrors.py`, and `network/mirror_settings.py` (`cargo.toml` generation); verify all tests pass with zero skips in Python 3.12 (`localhost/docgen:1.0.0`) and Rocky Linux 9 Python 3.9 (`c7307cfbcff9`) on a private `0700` tmpfs.

## 3. Windows Installer (`build.ps1`) and PowerShell Test Suite

- [x] 3.1 Implement Windows PowerShell 5.1 and 7 compatible `build.ps1` (`Set-StrictMode -Version 3`, approved PSScriptAnalyzer singular verbs/nouns, drive-letter validation, exact-byte default copy, LF UTF-8 without BOM atomic writes preserving `artifact_bases` with `"ecosystem": "cargo"` on customization, and separate `Set-Location -LiteralPath` hints) together with `tests/build_ps1_tests.ps1` covering positive and negative installer cases; verify LF/no-BOM encoding and static PS 5.1 + PSScriptAnalyzer compliance audit.

## 4. Session Smoke Tests and Operator Documentation

- [x] 4.1 Implement executable LF-encoded `tests/smoke-rust.sh` (`/toolchains/rust/env.sh` diagnostic, `rustc`/`cargo`/`rust-lld` checks, `1.100.0` version checks, `CARGO_HOME`/`CARGO_BUILD_TARGET`/`rust-lld` linker env checks, offline `cargo new` + `cargo build --offline` + musl binary execution printing `Hello, world!`, cleanup trap) and `tests/smoke-cargo-mirror.sh` (`/opt/sandbox-egress/client/cargo.toml` checks, optional `[crate@version]` default `cfg-if@1.0.0`, isolated `CARGO_HOME`, `cargo --config` fetch + `Cargo.lock` check + offline musl build and execution, cleanup trap); verify with `bash -n` and targeted offline/negative shell tests in `tests/test_build_sh.py`.
- [x] 4.2 Write `README.md` covering native Linux, standalone WSL2, Windows Podman Machine, and current macOS/ARM64 status, prerequisites, `build.sh` and `build.ps1` options, separate optional crates.io mirror registration (never from `~`), `x86_64-unknown-linux-musl` + `rust-lld` model and C-linker build-script/proc-macro caveat, automatic selection via `"default": true` + `cargo --config /opt/sandbox-egress/client/cargo.toml`, host CA trust for `static.rust-lang.org`, removal commands, and both smoke tests; verify all documented details via `ReadmeTests` in `tests/test_build_sh.py`.

## 5. Cross-Integration and Repository Hygiene Verification

- [x] 5.1 Run end-to-end verification across the kit: confirm LF line endings and absence of UTF-8 BOM on all files, `0755` permissions on `build.sh`, `tests/smoke-rust.sh`, and `tests/smoke-cargo-mirror.sh`, clean `git diff --check`, clean `python3 -m py_compile tests/test_build_sh.py`, passing `tests/test_build_sh.py` on both Python 3.12 and Rocky Linux 9 Python 3.9, and `openspec validate add-rust-toolchain --strict` passing with 0 errors and 0 warnings.

## Workflow follow-up

- On a Windows host (PowerShell 5.1 and PowerShell 7), run `.\tests\build_ps1_tests.ps1` and `sandbox-container/tools/powershell.sh ../rust-toolchain`.
- On a real sandbox host (`sandbox-ref-38+`), register `rust` and `crates-io-mirror-1.json` and run `bash tests/smoke-rust.sh` (offline session) and `bash tests/smoke-cargo-mirror.sh` (mirror session).
- Archive the change with `/openspec-archive-change` after implementation and review complete.
