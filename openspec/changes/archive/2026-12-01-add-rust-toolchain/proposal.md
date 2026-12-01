# Proposal

## Why

The `rust` toolchain recipe (`1.100.0`, musl + `rust-lld`) and the companion `crates-io` dependency mirror profile are currently bundled inside `sandbox-container`, coupling Rust release updates and Cargo sparse-index mirror guidance to the core sandbox repository. Extracting them into this standalone `rust-toolchain` kit aligns Rust with the other standalone toolchain repositories, allows independent Rust release updates, and preserves the security boundary between read-only toolchain registration and operator-approved mirror destinations.

## What Changes

- Publish the reviewed schema 2 Rust recipe at `recipes/rust.x86_64.json`, pinning Rust `1.100.0` across its 5 component extractions from 4 SHA-256-verified `static.rust-lang.org` `.tar.xz` archives (`rustc` bin/lib, `cargo`, `rust-std` gnu, `rust-std` musl), exposing `bin` and `lib/rustlib/x86_64-unknown-linux-gnu/bin` (`rust-lld`), setting `CARGO_HOME=/tmp/cargo`, `CARGO_BUILD_TARGET=x86_64-unknown-linux-musl`, `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, `registries: ["crates-io"]`, and `default: true`, with its mirror note updated for standalone file-path registration.
- Publish the companion schema 1 crates.io dependency mirror profile at `mirrors/crates-io.json` (`name: "crates-io"`, `revision: "1"`, `default: false`, `id: "crates"`, `ecosystem: "cargo"`, sparse index `https://index.crates.io/`, and crate tarball prefix `https://static.crates.io/crates/`), with no LAN exceptions or credentials.
- Add zero-build host installer scripts `build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) that install the architecture-matched `rust` recipe and companion crates.io mirror profile atomically outside the kit (`0700` + `trusted()` ancestor checks on Unix, local drive-letter checks on Windows) and print two separate registration blocks: `--container-toolchain add` and optional `--container-mirror add` plus `--container-mirror verify`.
- Add `README.md` covering native Linux, standalone WSL2, Windows Podman Machine, and current macOS/ARM64 status, including the `x86_64-unknown-linux-musl` + `rust-lld` linker model (and build-script/proc-macro C-linker limitation), automatic selection of `crates-io` via `"default": true`, explicit `cargo --config /opt/sandbox-egress/client/cargo.toml` invocation, host CA trust for `static.rust-lang.org`, and both smoke tests.
- Add offline session smoke test (`tests/smoke-rust.sh`), Cargo mirror session smoke test (`tests/smoke-cargo-mirror.sh`), host installer test suites (`tests/test_build_sh.py` and `tests/build_ps1_tests.ps1`), and repository configuration (`.gitignore`, `.gitattributes`).

## Capabilities

### New Capabilities
- `rust-toolchain`: Standalone Rust (`1.100.0`, musl + `rust-lld`) sandbox toolchain recipe, companion crates.io dependency mirror profile, cross-platform zero-build host installers, operator documentation, and offline/mirror verification suites.

### Modified Capabilities

## Impact

- New files are scoped exclusively to the `rust-toolchain` repository; `sandbox-container` and sibling wrappers are not modified by this change (removal of the bundled catalog entries from `sandbox-container` is tracked as a separate later phase).
- Works with all shared sandbox wrappers (`sandbox-container`, `claude-container`, `codex-container`, `opencode-container`, `pi-container`, `antigravity-container`) supporting toolchain schema 2 and dependency mirror schema 1 via file-path `--container-toolchain add` and `--container-mirror add`.
- Neither `build.sh` nor `build.ps1` requires Podman or network access; `--container-toolchain add` downloads and SHA-256-verifies the 4 pinned `static.rust-lang.org` HTTPS archives once each on demand during registration.
