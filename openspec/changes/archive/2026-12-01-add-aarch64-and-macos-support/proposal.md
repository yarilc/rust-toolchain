# Change Proposal: Add `aarch64` Recipe and macOS Apple Silicon Support

## Why

Apple Silicon Macs running Podman Desktop's Linux VM (`aarch64` / `arm64`) and Linux `aarch64` hosts cannot register `rust-toolchain` today because only `recipes/rust.x86_64.json` is published. In addition, `tests/smoke-rust.sh` currently hardcodes `x86_64-unknown-linux-musl` and `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER`, and `README.md` still states that `aarch64` is pending a reviewed variant rather than documenting the native Mac terminal workflow (Model B, `sandbox-ref-47+` and `sandbox-ref-48+`).

## What Changes

- Add reviewed schema 2 recipe `recipes/rust.aarch64.json` pinning Rust `1.100.0` (`rustc`, `cargo`, `rust-std` gnu, `rust-std` musl) from official `static.rust-lang.org` `.tar.xz` archives verified by SHA-256 and internal layout (including `lib/rustlib/aarch64-unknown-linux-gnu/bin/rust-lld`), with `CARGO_BUILD_TARGET=aarch64-unknown-linux-musl` and `CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`.
- Make `tests/smoke-rust.sh` validate the architecture-matched musl target and `rust-lld` linker environment variable from the selected recipe (`x86_64` or `aarch64`), and make `tests/smoke-cargo-mirror.sh` default its fallback target from `uname -m`.
- Update `README.md` architecture status, musl/`rust-lld` documentation, and macOS Apple Silicon Podman Machine instructions (native Mac terminal Model B workflow with `sandbox-ref-47+` and `sandbox-ref-48+`).
- Update `tests/test_build_sh.py` (including real `sandbox-container` cross-validation and fake `aarch64` smoke test coverage) and `tests/build_ps1_tests.ps1`.

## Impact

- **No changes required to `build.sh` or `build.ps1`**: both scripts already auto-discover `recipes/rust.*.json` and normalize `arm64` to `aarch64`.
- **No changes required to `mirrors/crates-io.json`**: crates.io sparse index and static crate archive URLs are architecture-independent.
- **Backward compatible**: existing `x86_64` workflows, filenames (`rust-1.100.0.json`, `crates-io-mirror-1.json`), and `x86_64` pins are unchanged.
