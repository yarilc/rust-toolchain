# Design

## Context

See `proposal.md` for motivation and scope. This repository is a greenfield standalone toolchain kit (`LICENSE` and `openspec/` only) aligned with `go-toolchain`, `jvm-toolchain`, `python-toolchain`, and `node-toolchain` for compatibility with `sandbox-container` (`sandbox-ref-38+`) and all sibling agent wrappers.

Three sandbox invariants shape the design:
1. **Multi-archive musl + `rust-lld` toolchain (`"default": true`)**: The sandbox runtime image intentionally omits a C compiler and linker (`gcc`/`ld`). The `rust` recipe therefore extracts 5 components from 4 official `static.rust-lang.org` archives (`rustc` bin & lib, `cargo`, `rust-std` gnu, `rust-std` musl), adds `lib/rustlib/x86_64-unknown-linux-gnu/bin` (`rust-lld`) to `PATH`, and defaults `CARGO_BUILD_TARGET=x86_64-unknown-linux-musl` with `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`. Pure-Rust crates build and run offline; crates needing a host C linker (`build.rs` scripts or procedural macros) are unsupported in the base runtime image.
2. **Default toolchain auto-selection + explicit Cargo `--config`**: Because `rust` sets `"default": true` and `"registries": ["crates-io"]`, registering `crates-io-mirror-1.json` (under its default name `crates-io`) enables `/opt/sandbox-egress/client/cargo.toml` automatically in `mirror` and `provider` sessions even with `"default": false` on the mirror profile. Unlike pip or npm, Cargo does not pick up that file via an environment variable, so callers pass `cargo --config /opt/sandbox-egress/client/cargo.toml fetch|build`.
3. **Strict `trusted()` check on `--container-mirror add`**: On Linux/WSL2/macOS, `sandbox-container/setup/mirrors.py` rejects profile paths whose file or any ancestor directory is group/world-writable (`mode & 0o022 != 0`) or not owned by the caller or root. Both installers validate paths before writing and never mutate sandbox libraries.

## Goals / Non-Goals

**Goals:**
- Ship reviewed, immutable JSON definitions (`recipes/rust.x86_64.json`, `mirrors/crates-io.json`) matching sandbox toolchain schema 2 and mirror schema 1.
- Provide zero-build installers `build.sh` (Linux, standalone WSL2, macOS Bash 3.2+ and Python 3.9+) and `build.ps1` (Windows PowerShell 5.1 and 7) with identical flag semantics, pre-write validation, atomic writes, LF + UTF-8 no-BOM output, preserved `artifact_bases` on customization, and separate toolchain/mirror registration hints.
- Provide session smoke tests (`tests/smoke-rust.sh`, `tests/smoke-cargo-mirror.sh`) and host test suites (`tests/test_build_sh.py`, `tests/build_ps1_tests.ps1`), including cross-validation against `sandbox-container/setup/toolchains.py`, `setup/mirrors.py`, and `network/mirror_settings.py` (`cargo.toml` generation).

**Non-Goals:**
- Building container images or bundling Rust archives inside this repository.
- Shipping an unreviewed `aarch64` recipe in this change (the `recipes/rust.<arch>.json` layout and `--arch` handling make adding an `aarch64` variant a drop-in change later).
- Modifying `sandbox-container` or sibling wrappers (Phase 2 handles bundled catalog removal).
- Auto-registering toolchains or mirror profiles from `build.sh` or `build.ps1`.

## Decisions

### 1. Multi-source recipe (`recipes/rust.x86_64.json`) and standalone note
- **Choice**: Publish `recipes/rust.x86_64.json` preserving all 5 SHA-256-pinned `static.rust-lang.org` `1.100.0` component entries (`rustc` bin & lib share the same URL/SHA-256 so `toolchains.py` downloads each of the 4 archives once), `path: ["bin", "lib/rustlib/x86_64-unknown-linux-gnu/bin"]`, `CARGO_HOME=/tmp/cargo`, `CARGO_BUILD_TARGET=x86_64-unknown-linux-musl`, `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, `registries: ["crates-io"]`, `check: ["cargo", "--version"]`, and `default: true`. Update note 2 from `--container-mirror add crates-io` to `--container-mirror add <file>` (236 chars, under the 300-char limit in `setup/toolchains.py`).
- **Alternatives considered**: Keeping `add crates-io` in note 2 (would become stale after Phase 2 removes catalog names).

### 2. Companion crates.io mirror profile with `artifact_bases`
- **Choice**: Ship `mirrors/crates-io.json` with `id: "crates"`, `ecosystem: "cargo"`, `base_url: "https://index.crates.io/"`, and `artifact_bases: [{"base_url": "https://static.crates.io/crates/"}]`, `default: false`, `revision: "1"`. When defaults are unchanged, both installers write exact byte copies. When customized via `--mirror-name` or `--mirror-default`, both installers serialize 2-space LF JSON preserving `artifact_bases` and enforce the 64 KiB `MAX_PROFILE` limit.
- **Alternatives considered**: Using `ConvertTo-Json` directly in `build.ps1` (rejected because PowerShell 5.1 emits CRLF and unwraps single-element arrays).

### 3. Cross-platform `build.sh` and `build.ps1`
- **Choice**: Follow the validated `jvm-toolchain` / `python-toolchain` installer pattern:
  - `build.sh` parses CLI flags in Bash 3.2+, refuses root, and delegates path resolution, `trusted()` ancestor validation, JSON validation, `0700` dir creation, `mkstemp` + `0644` + `os.replace` atomic writes, and separate hint printing to `python3 -I`.
  - `build.ps1` maintains PowerShell 5.1 and 7 compatibility (`Set-StrictMode -Version 3`, `@(...)` around JSON arrays, no `??`/ternary/>2-arg `Join-Path`, explicit UTF-8 no-BOM LF writes via `[IO.File]::WriteAllBytes`, atomic `File.Replace`/`File.Move`, PSScriptAnalyzer-clean approved singular verbs/nouns, and `Format-MirrorProfileJson` preserving `artifact_bases` with `"ecosystem": "cargo"`).
  - Both scripts switch registration `cd`/`Set-Location` to `<kit>/tests` whenever the kit's parent contains the output directory.
- **Alternatives considered**: None; maintaining uniform flags and security guarantees across all standalone kits reduces operator friction.

### 4. Session smoke tests (`smoke-rust.sh` and `smoke-cargo-mirror.sh`)
- **Choice**:
  - `tests/smoke-rust.sh` verifies `/toolchains/rust/env.sh`, sources it, checks `rustc`, `cargo`, `rust-lld`, `CARGO_HOME`, `CARGO_BUILD_TARGET`, `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER`, and pinned `1.100.0` version strings, runs `cargo new --vcs none --quiet` + `cargo build --offline --quiet` in a temporary workspace dir, executes the musl binary asserting `Hello, world!`, and cleans up on `EXIT`/`INT`/`TERM`.
  - `tests/smoke-cargo-mirror.sh` accepts an optional `[crate@version]` (default `cfg-if@1.0.0`, a tiny zero-dependency pure-Rust crate with no build script or proc macros), verifies `/toolchains/rust/env.sh` and `${SANDBOX_CARGO_CONFIG:-/opt/sandbox-egress/client/cargo.toml}` (`replace-with = "sandbox-mirror"` and `sparse+http://127.0.0.1:18081/mirror/`), sets isolated `CARGO_HOME="$work/cargo-home"`, runs `cargo --config "$cargo_config" fetch` (confirming `Cargo.lock` records the crate) and `cargo --config "$cargo_config" build --offline` + executes the compiled musl binary, cleaning up on exit.
- **Alternatives considered**: Fetching only without compiling (misses end-to-end verification that the downloaded `.crate` builds with `rust-lld`); choosing a crate with `build.rs` or proc macros (would fail in the C-linker-free runtime image).

## Risks / Trade-offs

- **[Crates with `build.rs` or procedural macros]** → Fail to link host build scripts because the runtime image has no C linker. Mitigation: document clearly in `README.md` and recipe notes, and choose a pure-Rust zero-dependency default (`cfg-if@1.0.0`) for `tests/smoke-cargo-mirror.sh`.
- **[Forgetting `--config /opt/sandbox-egress/client/cargo.toml`]** → Cargo ignores the mirror and tries direct `index.crates.io` (blocked by sandbox egress). Mitigation: highlight `--config` in `README.md`, recipe note 2, and `tests/smoke-cargo-mirror.sh`.
- **[Upstream `static.rust-lang.org` download behind corporate TLS inspection]** → `--container-toolchain add` fetches 4 archives over HTTPS. Mitigation: document host CA trust in `--container-setup` (and `podman machine set --import-native-ca` on Windows) in `README.md`.
- **[Windows PowerShell 5.1/7 execution unavailable in this Linux container]** → Mitigation: keep `build.ps1` and `tests/build_ps1_tests.ps1` strictly aligned with PS 5.1 syntax and PSScriptAnalyzer rules, verify via static audit, and track real Windows host execution in `tasks.md` follow-up.
