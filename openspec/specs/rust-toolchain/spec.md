# rust-toolchain Specification

## Purpose

Provides standalone, reproducible Rust (`1.100.1`, musl + `rust-lld`) toolchain recipes (`x86_64` and `aarch64`) and a companion crates.io dependency mirror profile for the shared sandbox toolchain and mirror libraries.

## Requirements

### Requirement: Publish a pinned Rust 1.100.1 musl recipe
The project SHALL publish schema 2 recipes `recipes/rust.x86_64.json` and `recipes/rust.aarch64.json`. Each recipe SHALL pin 5 component extractions from 4 `static.rust-lang.org` `1.100.1` `.tar.xz` archives by SHA-256, expose `bin` and `rust-lld` on `path`, configure `CARGO_HOME=/hull-cache/cargo`, the musl target, and the `rust-lld` linker env vars, declare `registries: ["crates-io"]` and `default: true`, and keep notes under 300 characters referencing `--hull-mirror add <file>`.

#### Scenario: Recipe pins all four Rust 1.100.1 component archives by SHA-256
- **WHEN** an operator or test inspects `recipes/rust.x86_64.json`
- **THEN** it conforms to sandbox toolchain schema 2, declares all 5 component `sources` with reviewed `static.rust-lang.org` URLs and SHA-256 digests (`rustc` bin/lib, `cargo`, `rust-std` gnu, `rust-std` musl), sets `CARGO_BUILD_TARGET=x86_64-unknown-linux-musl`, `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, `registries: ["crates-io"]`, `default: true`, and validates under sandbox toolchain policy

#### Scenario: Recipe pins all four Rust 1.100.1 component archives by SHA-256 on aarch64
- **WHEN** an operator or test inspects `recipes/rust.aarch64.json`
- **THEN** it conforms to sandbox toolchain schema 2, declares all 5 component `sources` with reviewed `static.rust-lang.org` `aarch64` URLs and SHA-256 digests (`rustc` bin/lib, `cargo`, `rust-std` gnu, `rust-std` musl), exposes `bin` and `lib/rustlib/aarch64-unknown-linux-gnu/bin`, sets `CARGO_BUILD_TARGET=aarch64-unknown-linux-musl`, `CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, `registries: ["crates-io"]`, `default: true`, and validates under sandbox toolchain policy

#### Scenario: Register the Rust toolchain
- **WHEN** an operator runs the printed `--hull-toolchain add` command for `rust` with any shared wrapper
- **THEN** `/toolchains/rust` is installed, verified offline against the runtime image via `cargo --version`, and listed in `/toolchains/toolchains.md` as default on `PATH`

### Requirement: Publish a companion crates.io mirror profile
The project SHALL ship `mirrors/crates-io.json` conforming to sandbox mirror schema 1 with `name: "crates-io"`, `revision: "1"`, `default: false`, and one Cargo upstream (`id: "crates"`, `ecosystem: "cargo"`, `base_url: "https://index.crates.io/"`, and `artifact_bases` approving `https://static.crates.io/crates/`). The profile SHALL declare no LAN `addresses` or credentials.

#### Scenario: Inspect the bundled crates.io mirror profile
- **WHEN** an operator or test loads `mirrors/crates-io.json`
- **THEN** it validates under sandbox mirror policy with `default: false`, `base_url: "https://index.crates.io/"`, and `artifact_bases: [{"base_url": "https://static.crates.io/crates/"}]`

### Requirement: Install recipe and mirror profile outside the kit
`build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) SHALL install the architecture-matched `rust` recipe (`x86_64` or `aarch64`) and crates.io mirror profile without calling Podman or building images. Each SHALL support `--arch`/`-Arch` (auto-detected, normalizing `amd64`/`x64` and `arm64`), `--recipe-dir`/`-RecipeDir`, optional `--mirror-name`/`-MirrorName` and `--mirror-default`/`-MirrorDefault`, and `0700` directory permissions on Unix.

#### Scenario: Default install on Linux or WSL2
- **WHEN** a non-root operator runs `./build.sh` on `x86_64` with `XDG_CONFIG_HOME` unset
- **THEN** `~/.config/rust-toolchain` exists with mode `0700`, holds exact byte copies `rust-1.100.1.json` and `crates-io-mirror-1.json`, and leaves no temporary files behind

#### Scenario: Install on aarch64 or Apple Silicon macOS
- **WHEN** a non-root operator runs `./build.sh --arch aarch64` or `./build.sh --arch arm64` (or runs `./build.sh` natively on an `arm64`/`aarch64` host, or `.\build.ps1 -Arch aarch64` / `-Arch arm64`)
- **THEN** the output directory holds exact byte copies of `recipes/rust.aarch64.json` as `rust-1.100.1.json` and `mirrors/crates-io.json` as `crates-io-mirror-1.json`, and leaves no temporary files behind

#### Scenario: Default install on Windows
- **WHEN** an operator runs `.\build.ps1` on `x86_64` from Windows PowerShell 5.1 or PowerShell 7 with the kit on a local drive
- **THEN** `%LOCALAPPDATA%\rust-toolchain` holds `rust-1.100.1.json` and `crates-io-mirror-1.json` (LF, UTF-8 without BOM) without using the Podman machine

#### Scenario: Custom mirror name and default flag
- **WHEN** an operator passes `--mirror-name corporate-crates --mirror-default` (or PowerShell equivalents)
- **THEN** `corporate-crates-mirror-1.json` is written atomically with `"name": "corporate-crates"`, `"default": true`, and preserved `artifact_bases`, while invalid mirror names fail before writing any file

#### Scenario: Atomic reinstall of the same versions
- **WHEN** the installed files already exist and the operator reruns `build.sh` or `build.ps1`
- **THEN** both files are replaced atomically so readers never observe a partial file

#### Scenario: Unsupported architecture or unsafe path refused
- **WHEN** the requested architecture lacks a reviewed `rust` recipe (for example `--arch riscv64`), `--recipe-dir`/`-RecipeDir` is inside the kit, `build.sh` runs as root or under a group/world-writable ancestor, or `build.ps1` uses a non-drive-letter path
- **THEN** the script exits nonzero before creating or modifying any file and reports an actionable diagnostic listing `aarch64, x86_64`

### Requirement: Print separate toolchain and mirror registration commands
Unless `--no-register-hint`/`-NoRegisterHint` is given, each script SHALL print both installed file paths and shell-quoted registration commands from the kit directory (or `tests/` when the kit's parent contains the output directory): first `--hull-toolchain add` for `rust`, and separately optional `--hull-mirror add` and `verify` commands for the crates.io mirror profile. Neither script SHALL mutate sandbox libraries.

#### Scenario: Printed commands on Linux or WSL2
- **WHEN** `./build.sh` succeeds with the kit at `~/kits/rust-toolchain`
- **THEN** stdout prints `cd <kit> && hull-core --hull-toolchain add <rust>`, followed separately by `cd <kit> && hull-core --hull-mirror add <mirror-profile>` and `hull-core --hull-mirror verify crates-io`

#### Scenario: Kit cloned directly in the home directory
- **WHEN** the kit's parent directory contains the output directory (for example `~/rust-toolchain` or `C:\Users\me\rust-toolchain` with the default recipe directory)
- **THEN** every printed registration command enters the kit's `tests` directory so both `--hull-toolchain add` and `--hull-mirror add` pass the wrappers' writable-mount check even with worktree scope enabled

#### Scenario: Printed commands on Windows
- **WHEN** `.\build.ps1` succeeds
- **THEN** stdout prints PowerShell commands using `Set-Location -LiteralPath '...'` and single-quoted Windows paths (with apostrophes doubled) for `rust`, and separately for optional `--hull-mirror add` and `verify`

#### Scenario: Registration hint suppressed or script failed
- **WHEN** `--no-register-hint`/`-NoRegisterHint` is passed or either script exits nonzero
- **THEN** no registration command is printed

### Requirement: Document operator workflows across host platforms
`README.md` SHALL cover native Linux, standalone WSL2, Windows Podman Machine, and macOS Apple Silicon Podman Machine (Model B native terminal workflow). It SHALL document prerequisites, including the Hull release it needs (sessions that set `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`, without naming a `hull-ref-N` tag) and where Cargo keeps `CARGO_HOME`, `build.sh` and `build.ps1`, separate optional crates.io mirror registration (never from `~`), the musl + `rust-lld` model (and C-linker limitation), `cargo --config /opt/hull-egress/client/cargo.toml`, and both smoke tests.

#### Scenario: Operator follows README on Linux, WSL2, or Windows
- **WHEN** an operator follows `README.md` for their host platform
- **THEN** they have verified prerequisites, exact `build.sh`/`build.ps1` usage, separate toolchain and mirror registration commands that pass wrapper location checks, musl/linker guidance, explicit `--config` Cargo mirror commands, removal commands, and session smoke tests

#### Scenario: Operator checks macOS Apple Silicon status
- **WHEN** an operator reads the macOS section of `README.md`
- **THEN** it shows that `recipes/rust.aarch64.json` is reviewed and pinned, guides running `./build.sh` and the printed sandbox wrapper commands directly from a native macOS terminal (managed command and SELinux-compatible toolchain extraction) without manually SSHing into the Podman Machine, explains Podman Machine path sharing (`$HOME`), host CA trust behind TLS-intercepting proxies, and notes that recreating the Podman Machine requires re-registering `rust` and optionally `crates-io`

### Requirement: Verify Rust offline and Cargo mirror in a session
The project SHALL provide LF-encoded `tests/smoke-rust.sh` and `tests/smoke-cargo-mirror.sh`. Both SHALL first require `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`. `tests/smoke-rust.sh` SHALL verify `/toolchains/rust/env.sh`, pinned `rustc`/`cargo` versions, `rust-lld`, architecture-matched musl env vars, and offline musl build + execution, cleaning up on exit. `tests/smoke-cargo-mirror.sh` SHALL verify `/opt/hull-egress/client/cargo.toml` and `cargo --config` fetch and offline musl build through the local mirror on `x86_64` and `aarch64`.

#### Scenario: Offline Rust smoke test passes
- **WHEN** a developer runs `bash tests/smoke-rust.sh` inside an offline sandbox session on `x86_64` or `aarch64` with `rust` registered
- **THEN** it reads the architecture-matched recipe, verifies `1.100.1`, `rust-lld`, `CARGO_HOME=/hull-cache/cargo`, `CARGO_BUILD_TARGET=<arch>-unknown-linux-musl`, and `CARGO_TARGET_<ARCH>_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, creates and builds a temporary crate with `cargo build --offline`, runs the compiled musl binary printing `Hello, world!`, exits `0`, and removes its temporary directory

#### Scenario: Offline smoke test reports missing toolchain
- **WHEN** `bash tests/smoke-rust.sh` runs in a session where `/toolchains/rust/env.sh` is absent
- **THEN** it exits nonzero naming `rust` with a diagnostic pointing to `README.md` and leaves no temporary directory behind

#### Scenario: Smoke test in a session of an older Hull
- **WHEN** `bash tests/smoke-rust.sh` or `bash tests/smoke-cargo-mirror.sh` runs in a session without `HULL_CACHE_DIR=/hull-cache` or `HULL_SCRATCH_DIR=/hull-scratch`
- **THEN** it exits nonzero before using the toolchain, with a message naming both variables and the README prerequisites, and leaves no file behind

#### Scenario: Mirror smoke test fetches and builds a crates.io dependency
- **WHEN** a developer runs `bash tests/smoke-cargo-mirror.sh [crate@version]` in a `mirror` or `provider` session with an active crates.io mirror profile
- **THEN** it verifies `/opt/hull-egress/client/cargo.toml` replaces `crates-io` with `sparse+http://127.0.0.1:18081/mirror/`, fetches and builds a temporary crate depending on the requested dependency (default `cfg-if@1.0.0`) with isolated `CARGO_HOME`, runs the compiled musl binary for the active target architecture, exits `0`, and removes its temporary directory
