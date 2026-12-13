# Tasks

## 1. Recipe & Smoke Scripts
- [x] 1.1 Create `recipes/rust.aarch64.json` (schema 2, LF, UTF-8 without BOM) with the 5 verified `1.100.0` `aarch64` component sources, `path`, `env`, `registries`, `notes`, `check`, and `default: true`.
- [x] 1.2 Update `tests/smoke-rust.sh` to validate `CARGO_BUILD_TARGET` and `CARGO_TARGET_<ARCH>_UNKNOWN_LINUX_MUSL_LINKER` dynamically from the architecture-matched recipe, and update `tests/smoke-cargo-mirror.sh` fallback target from `uname -m`.

## 2. Documentation
- [x] 2.1 Update `README.md` architecture table, intro, musl + `rust-lld` section, and macOS Apple Silicon Podman Machine (Model B, `sandbox-ref-47+` / `sandbox-ref-48+`) workflow.

## 3. Tests
- [x] 3.1 Update `tests/test_build_sh.py` to test `recipes/rust.aarch64.json`, `--arch aarch64` / `arm64`, unsupported architectures (`riscv64`, `ppc64le`), `sandbox-container` cross-validation on both `x86_64` and `aarch64`, `tests/smoke-rust.sh` on both `x86_64` and `aarch64`, and updated `README.md` assertions.
- [x] 3.2 Update `tests/build_ps1_tests.ps1` to test `-Arch aarch64` / `arm64` and unsupported architectures (`riscv64`, `ppc64le`).

## 4. Verification
- [x] 4.1 Validate OpenSpec change strictly (`openspec validate add-aarch64-and-macos-support --strict`).
- [x] 4.2 Run `tests/test_build_sh.py` in `localhost/docgen:1.0.0` with `SANDBOX_CONTAINER_DIR=/sandbox`, run ShellCheck 0.11.0 on `build.sh`, `tests/smoke-rust.sh`, and `tests/smoke-cargo-mirror.sh`, and run `git diff --check`.
- [x] 4.3 Follow-up after closure: run `tests/build_ps1_tests.ps1` on Windows PowerShell 5.1/7 and run `tests/smoke-rust.sh` + `tests/smoke-cargo-mirror.sh` on a real Apple Silicon macOS Podman Machine. (closed 2026-12-13: superseded by the v1.0.0 release smoke runs on macOS Apple Silicon and Windows 11 x86_64)
