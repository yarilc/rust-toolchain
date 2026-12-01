# rust-toolchain Specification

## Purpose

Provides a standalone, reproducible Rust (`1.100.0`, musl + `rust-lld`) toolchain recipe and a companion crates.io dependency mirror profile for the shared sandbox toolchain and mirror libraries.

## Requirements

### Requirement: Publish a pinned Rust 1.100.0 musl recipe
The project SHALL publish schema 2 recipe `recipes/rust.<arch>.json`, starting with `x86_64`. The recipe SHALL pin the 5 component extractions from 4 `static.rust-lang.org` `1.100.0` `.tar.xz` archives by SHA-256, expose `bin` and `rust-lld` on `path`, set `CARGO_HOME`, `CARGO_BUILD_TARGET`, and `rust-lld` linker env vars, declare `registries: ["crates-io"]` and `default: true`, and keep notes under 300 characters referencing `--container-mirror add <file>`.

#### Scenario: Recipe pins all four Rust 1.100.0 component archives by SHA-256
- **WHEN** an operator or test inspects `recipes/rust.x86_64.json`
- **THEN** it conforms to sandbox toolchain schema 2, declares all 5 component `sources` with reviewed `static.rust-lang.org` URLs and SHA-256 digests (`rustc` bin/lib, `cargo`, `rust-std` gnu, `rust-std` musl), sets `CARGO_BUILD_TARGET=x86_64-unknown-linux-musl`, `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, `registries: ["crates-io"]`, `default: true`, and validates under sandbox toolchain policy

#### Scenario: Register the Rust toolchain
- **WHEN** an operator runs the printed `--container-toolchain add` command for `rust` with any shared wrapper
- **THEN** `/toolchains/rust` is installed, verified offline against the runtime image via `cargo --version`, and listed in `/toolchains/toolchains.md` as default on `PATH`

### Requirement: Publish a companion crates.io mirror profile
The project SHALL ship `mirrors/crates-io.json` conforming to sandbox mirror schema 1 with `name: "crates-io"`, `revision: "1"`, `default: false`, and one Cargo upstream (`id: "crates"`, `ecosystem: "cargo"`, `base_url: "https://index.crates.io/"`, and `artifact_bases` approving `https://static.crates.io/crates/`). The profile SHALL declare no LAN `addresses` or credentials.

#### Scenario: Inspect the bundled crates.io mirror profile
- **WHEN** an operator or test loads `mirrors/crates-io.json`
- **THEN** it validates under sandbox mirror policy with `default: false`, `base_url: "https://index.crates.io/"`, and `artifact_bases: [{"base_url": "https://static.crates.io/crates/"}]`

### Requirement: Install recipe and mirror profile outside the kit
`build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) SHALL install the architecture-matched `rust` recipe and crates.io mirror profile without calling Podman or building images. Each SHALL support `--arch`/`-Arch` (auto-detected, normalizing `amd64`/`x64` and `arm64`), `--recipe-dir`/`-RecipeDir`, optional `--mirror-name`/`-MirrorName` and `--mirror-default`/`-MirrorDefault`, and `0700` directory permissions on Unix.

#### Scenario: Default install on Linux or WSL2
- **WHEN** a non-root operator runs `./build.sh` on `x86_64` with `XDG_CONFIG_HOME` unset
- **THEN** `~/.config/rust-toolchain` exists with mode `0700`, holds exact byte copies `rust-1.100.0.json` and `crates-io-mirror-1.json`, and leaves no temporary files behind

#### Scenario: Default install on Windows
- **WHEN** an operator runs `.\build.ps1` on `x86_64` from Windows PowerShell 5.1 or PowerShell 7 with the kit on a local drive
- **THEN** `%LOCALAPPDATA%\rust-toolchain` holds `rust-1.100.0.json` and `crates-io-mirror-1.json` (LF, UTF-8 without BOM) without using the Podman machine

#### Scenario: Custom mirror name and default flag
- **WHEN** an operator passes `--mirror-name corporate-crates --mirror-default` (or PowerShell equivalents)
- **THEN** `corporate-crates-mirror-1.json` is written atomically with `"name": "corporate-crates"`, `"default": true`, and preserved `artifact_bases`, while invalid mirror names fail before writing any file

#### Scenario: Atomic reinstall of the same versions
- **WHEN** the installed files already exist and the operator reruns `build.sh` or `build.ps1`
- **THEN** both files are replaced atomically so readers never observe a partial file

#### Scenario: Unsupported architecture or unsafe path refused
- **WHEN** the requested architecture lacks a reviewed `rust` recipe (for example `--arch aarch64`), `--recipe-dir`/`-RecipeDir` is inside the kit, `build.sh` runs as root or under a group/world-writable ancestor, or `build.ps1` uses a non-drive-letter path
- **THEN** the script exits nonzero before creating or modifying any file and reports an actionable diagnostic

### Requirement: Print separate toolchain and mirror registration commands
Unless `--no-register-hint`/`-NoRegisterHint` is given, each script SHALL print both installed file paths and shell-quoted registration commands from the kit directory (or `tests/` when the kit's parent contains the output directory): first `--container-toolchain add` for `rust`, and separately optional `--container-mirror add` and `verify` commands for the crates.io mirror profile. Neither script SHALL mutate sandbox libraries.

#### Scenario: Printed commands on Linux or WSL2
- **WHEN** `./build.sh` succeeds with the kit at `~/kits/rust-toolchain`
- **THEN** stdout prints `cd <kit> && sandbox-container --container-toolchain add <rust>`, followed separately by `cd <kit> && sandbox-container --container-mirror add <mirror-profile>` and `sandbox-container --container-mirror verify crates-io`

#### Scenario: Kit cloned directly in the home directory
- **WHEN** the kit's parent directory contains the output directory (for example `~/rust-toolchain` or `C:\Users\me\rust-toolchain` with the default recipe directory)
- **THEN** every printed registration command enters the kit's `tests` directory so both `--container-toolchain add` and `--container-mirror add` pass the wrappers' writable-mount check even with worktree scope enabled

#### Scenario: Printed commands on Windows
- **WHEN** `.\build.ps1` succeeds
- **THEN** stdout prints PowerShell commands using `Set-Location -LiteralPath '...'` and single-quoted Windows paths (with apostrophes doubled) for `rust`, and separately for optional `--container-mirror add` and `verify`

#### Scenario: Registration hint suppressed or script failed
- **WHEN** `--no-register-hint`/`-NoRegisterHint` is passed or either script exits nonzero
- **THEN** no registration command is printed

### Requirement: Document operator workflows across host platforms
`README.md` SHALL cover native Linux, standalone WSL2, Windows Podman Machine, and current macOS/ARM64 status. It SHALL document prerequisites, `build.sh` and `build.ps1`, separate optional crates.io mirror registration (never advising `add` from `~`), the `x86_64-unknown-linux-musl` + `rust-lld` model (including the C-linker limitation for build scripts/proc macros), `cargo --config /opt/sandbox-egress/client/cargo.toml`, and both smoke tests.

#### Scenario: Operator follows README on Linux, WSL2, or Windows
- **WHEN** an operator follows `README.md` for their host platform
- **THEN** they have verified prerequisites, exact `build.sh`/`build.ps1` usage, separate toolchain and mirror registration commands that pass wrapper location checks, musl/linker guidance, explicit `--config` Cargo mirror commands, removal commands, and session smoke tests

#### Scenario: Operator checks macOS Apple Silicon status
- **WHEN** an operator reads the macOS section of `README.md`
- **THEN** it states that `x86_64` is currently pinned while `aarch64` requires a reviewed ARM64 recipe variant and explains how `--arch` reports unsupported architectures cleanly

### Requirement: Verify Rust offline and Cargo mirror in a session
The project SHALL provide LF-encoded `tests/smoke-rust.sh` and `tests/smoke-cargo-mirror.sh`. `tests/smoke-rust.sh` SHALL verify `/toolchains/rust/env.sh`, pinned `rustc`/`cargo` versions, `rust-lld`, configured env vars, and offline musl `cargo build` + binary execution, cleaning up on exit. `tests/smoke-cargo-mirror.sh` SHALL verify `/opt/sandbox-egress/client/cargo.toml` and `cargo --config` crate fetch and offline musl build through the local mirror.

#### Scenario: Offline Rust smoke test passes
- **WHEN** a developer runs `bash tests/smoke-rust.sh` inside an offline sandbox session with `rust` registered
- **THEN** it verifies `1.100.0`, `rust-lld`, `CARGO_HOME=/tmp/cargo`, `CARGO_BUILD_TARGET=x86_64-unknown-linux-musl`, and `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, creates and builds a temporary crate with `cargo build --offline`, runs the compiled musl binary printing `Hello, world!`, exits `0`, and removes its temporary directory

#### Scenario: Offline smoke test reports missing toolchain
- **WHEN** `bash tests/smoke-rust.sh` runs in a session where `/toolchains/rust/env.sh` is absent
- **THEN** it exits nonzero naming `rust` with a diagnostic pointing to `README.md` and leaves no temporary directory behind

#### Scenario: Mirror smoke test fetches and builds a crates.io dependency
- **WHEN** a developer runs `bash tests/smoke-cargo-mirror.sh [crate@version]` in a `mirror` or `provider` session with an active crates.io mirror profile
- **THEN** it verifies `/opt/sandbox-egress/client/cargo.toml` replaces `crates-io` with `sparse+http://127.0.0.1:18081/mirror/`, fetches and builds a temporary crate depending on the requested dependency (default `cfg-if@1.0.0`) with isolated `CARGO_HOME`, runs the compiled musl binary, exits `0`, and removes its temporary directory
