# Design: Add `aarch64` Recipe and macOS Apple Silicon Support

## Upstream Verification

All four official `static.rust-lang.org` Rust `1.100.0` `aarch64` `.tar.xz` archives were downloaded directly from upstream on 2026-12-01 and verified for exact SHA-256 digests and internal archive structure:

1. `https://static.rust-lang.org/dist/rustc-1.100.0-aarch64-unknown-linux-gnu.tar.xz`
   - SHA-256: `fcbfa5b8a0cb28f0c4edfb6dda6910ee910993db31f05258613f5cd5b851263a`
   - Verified entries: `rustc-1.100.0-aarch64-unknown-linux-gnu/rustc/bin/rustc` and `rustc-1.100.0-aarch64-unknown-linux-gnu/rustc/lib/rustlib/aarch64-unknown-linux-gnu/bin/rust-lld`
2. `https://static.rust-lang.org/dist/cargo-1.100.0-aarch64-unknown-linux-gnu.tar.xz`
   - SHA-256: `d07ee80eb6ba3c5845c554ac88086e1ff5d63f83d99c3c09cb32504cbedd6844`
   - Verified entry: `cargo-1.100.0-aarch64-unknown-linux-gnu/cargo/bin/cargo`
3. `https://static.rust-lang.org/dist/rust-std-1.100.0-aarch64-unknown-linux-gnu.tar.xz`
   - SHA-256: `c73f62fbe5d837f9807ed9e0076575dd8d3475c79af2b30e3570d328e6713f8f`
   - Verified entry: `rust-std-1.100.0-aarch64-unknown-linux-gnu/rust-std-aarch64-unknown-linux-gnu/lib/...`
4. `https://static.rust-lang.org/dist/rust-std-1.100.0-aarch64-unknown-linux-musl.tar.xz`
   - SHA-256: `30eceb11cecdb0f4374c6c6e9b193a195949e7ae2687840ffdd3daa637c06db2`
   - Verified entry: `rust-std-1.100.0-aarch64-unknown-linux-musl/rust-std-aarch64-unknown-linux-musl/lib/...`

## Recipe and Script Design

- `recipes/rust.aarch64.json` mirrors `recipes/rust.x86_64.json` with architecture-specific URLs, digests, archive paths, `path: ["bin", "lib/rustlib/aarch64-unknown-linux-gnu/bin"]`, `CARGO_BUILD_TARGET=aarch64-unknown-linux-musl`, `CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, and notes under 300 characters.
- `build.sh` and `build.ps1` require no modifications because both already enumerate `recipes/rust.*.json` and normalize `arm64` to `aarch64`.
- `tests/smoke-rust.sh` already selects `recipes/rust.$arch.json` from `uname -m`; instead of hardcoding `x86_64-unknown-linux-musl`, it reads `version`, `CARGO_BUILD_TARGET`, and the derived `CARGO_TARGET_<TARGET>_LINKER` key/value from the selected recipe and verifies them against the sourced `/toolchains/rust/env.sh`.
- `tests/smoke-cargo-mirror.sh` already honors `CARGO_BUILD_TARGET` exported by `/toolchains/rust/env.sh`; its unset fallback is updated to pick `aarch64-unknown-linux-musl` on `aarch64`/`arm64` hosts and `x86_64-unknown-linux-musl` otherwise.

## macOS Model B Alignment

`README.md` adopts the Model B operator workflow introduced in `sandbox-ref-47+` and `sandbox-ref-48+`:
- Operators run `./build.sh` and the printed `--container-toolchain add` / `--container-mirror add` commands directly from a native macOS terminal (`~/kits/rust-toolchain`, `~/.config/rust-toolchain`), without manually SSHing into the Podman Machine.
- Under `sandbox-ref-48+`, `--container-toolchain add` handles SELinux-enforcing Podman Machine Linux guests automatically.
- Clarifies that the checkout and `--recipe-dir` must stay under a directory shared with the Podman Machine (such as `$HOME`) and that recreating the Podman Machine removes its toolchain and mirror libraries.
