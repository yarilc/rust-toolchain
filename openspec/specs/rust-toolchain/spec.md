# rust-toolchain Specification

## Purpose

Provides standalone, reproducible Rust (`1.101.0`, musl + `rust-lld`) toolchain recipes (`x86_64` and `aarch64`) and a companion crates.io dependency mirror profile for the shared sandbox toolchain and mirror libraries.

## Requirements

### Requirement: Publish a pinned Rust 1.101.0 musl recipe
The project SHALL publish schema 2 recipes `recipes/rust.x86_64.json` and `recipes/rust.aarch64.json`. Each recipe SHALL pin 5 component extractions from 4 `static.rust-lang.org` `1.101.0` `.tar.xz` archives by SHA-256, expose `bin` and `rust-lld` on `path`, configure `CARGO_HOME=/hull-cache/cargo`, the musl target, and the `rust-lld` linker env vars, declare `registries: ["crates-io"]` and `default: true`, and keep notes under 300 characters referencing `--hull-mirror add <file>`.

#### Scenario: Recipe pins all four Rust 1.101.0 component archives by SHA-256
- **WHEN** an operator or test inspects `recipes/rust.x86_64.json`
- **THEN** it conforms to sandbox toolchain schema 2, declares all 5 component `sources` with reviewed `static.rust-lang.org` URLs and SHA-256 digests (`rustc` bin/lib, `cargo`, `rust-std` gnu, `rust-std` musl), sets `CARGO_BUILD_TARGET=x86_64-unknown-linux-musl`, `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, `registries: ["crates-io"]`, `default: true`, and validates under sandbox toolchain policy

#### Scenario: Recipe pins all four Rust 1.101.0 component archives by SHA-256 on aarch64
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
- **THEN** `~/.config/rust-toolchain` exists with mode `0700`, holds exact byte copies `rust-1.101.0.json` and `crates-io-mirror-1.json`, and leaves no temporary files behind

#### Scenario: Install on aarch64 or Apple Silicon macOS
- **WHEN** a non-root operator runs `./build.sh --arch aarch64` or `./build.sh --arch arm64` (or runs `./build.sh` natively on an `arm64`/`aarch64` host, or `.\build.ps1 -Arch aarch64` / `-Arch arm64`)
- **THEN** the output directory holds exact byte copies of `recipes/rust.aarch64.json` as `rust-1.101.0.json` and `mirrors/crates-io.json` as `crates-io-mirror-1.json`, and leaves no temporary files behind

#### Scenario: Default install on Windows
- **WHEN** an operator runs `.\build.ps1` on `x86_64` from Windows PowerShell 5.1 or PowerShell 7 with the kit on a local drive
- **THEN** `%LOCALAPPDATA%\rust-toolchain` holds `rust-1.101.0.json` and `crates-io-mirror-1.json` (LF, UTF-8 without BOM) without using the Podman machine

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
`README.md` SHALL cover native Linux, standalone WSL2, the Windows Podman Machine and the macOS Apple Silicon Podman Machine with its native terminal workflow. It SHALL document the prerequisites, where Cargo keeps `CARGO_HOME`, `build.sh` and `build.ps1`, separate optional crates.io mirror registration that never runs from `~`, the musl and `rust-lld` model with its C-linker limitation, and `cargo --config /opt/hull-egress/client/cargo.toml`.

#### Scenario: Operator follows README on Linux, WSL2, or Windows
- **WHEN** an operator follows `README.md` for their host platform
- **THEN** they have verified prerequisites, exact `build.sh`/`build.ps1` usage, separate toolchain and mirror registration commands that pass wrapper location checks, musl/linker guidance, explicit `--config` Cargo mirror commands, removal commands, and checks of the installation with `--hull-toolchain verify rust` and `--hull-mirror verify crates-io`

#### Scenario: Operator checks macOS Apple Silicon status
- **WHEN** an operator reads the macOS section of `README.md`
- **THEN** it shows that `recipes/rust.aarch64.json` is reviewed and pinned, guides running `./build.sh` and the printed sandbox wrapper commands directly from a native macOS terminal (managed command and SELinux-compatible toolchain extraction) without manually SSHing into the Podman Machine, explains Podman Machine path sharing (`$HOME`), host CA trust behind TLS-intercepting proxies, and notes that after the Podman Machine is recreated, the `--hull-setup` restore prompt or `hull-core --hull-toolchain restore` restores `rust` while the `crates-io` profile stays registered

### Requirement: Verify Rust offline and Cargo mirror in a session
The kit SHALL ship LF-encoded `tests/smoke-rust.sh` and `tests/smoke-cargo-mirror.sh`, which first require `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`. The first SHALL verify offline the toolchain's `env.sh`, the pinned `rustc` and `cargo`, `rust-lld`, the musl variables, and a musl build and run, cleaning up on exit. The second SHALL verify `/opt/hull-egress/client/cargo.toml` and a `cargo --config` fetch and musl build through the mirror.

#### Scenario: Offline Rust smoke test passes
- **WHEN** a developer runs `bash tests/smoke-rust.sh` inside an offline sandbox session on `x86_64` or `aarch64` with `rust` registered
- **THEN** it reads the architecture-matched recipe, verifies `1.101.0`, `rust-lld`, `CARGO_HOME=/hull-cache/cargo`, `CARGO_BUILD_TARGET=<arch>-unknown-linux-musl`, and `CARGO_TARGET_<ARCH>_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, creates and builds a temporary crate with `cargo build --offline`, runs the compiled musl binary printing `Hello, world!`, exits `0`, and removes its temporary directory

#### Scenario: Offline smoke test reports missing toolchain
- **WHEN** `bash tests/smoke-rust.sh` runs in a session where `/toolchains/rust/env.sh` is absent
- **THEN** it exits nonzero naming `rust` with a diagnostic pointing to `README.md` and leaves no temporary directory behind

#### Scenario: Smoke test in a session of an older Hull
- **WHEN** `bash tests/smoke-rust.sh` or `bash tests/smoke-cargo-mirror.sh` runs in a session without `HULL_CACHE_DIR=/hull-cache` or `HULL_SCRATCH_DIR=/hull-scratch`
- **THEN** it exits nonzero before using the toolchain, with a message naming both variables and the README prerequisites, and leaves no file behind

#### Scenario: Mirror smoke test fetches and builds a crates.io dependency
- **WHEN** a developer runs `bash tests/smoke-cargo-mirror.sh [crate@version]` in a `mirror` or `provider` session with an active crates.io mirror profile
- **THEN** it verifies `/opt/hull-egress/client/cargo.toml` replaces `crates-io` with `sparse+http://127.0.0.1:18081/mirror/`, fetches and builds a temporary crate depending on the requested dependency (default `cfg-if@1.0.0`) with isolated `CARGO_HOME`, runs the compiled musl binary for the active target architecture, exits `0`, and removes its temporary directory

### Requirement: Registration hint names every Hull wrapper
When `build.sh` or `build.ps1` prints its registration commands, it SHALL name every Hull wrapper that can run them, in the order of the wrapper list in `README.md`: `hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate`.

#### Scenario: Hint printed by build.sh
- **WHEN** `./build.sh` succeeds without `--no-register-hint`
- **THEN** its output says that any sandbox wrapper (`hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate`) can run the printed commands

#### Scenario: Hint printed by build.ps1
- **WHEN** `.\build.ps1` succeeds without `-NoRegisterHint`
- **THEN** it names the same seven wrappers, in the same order, before the PowerShell commands

### Requirement: A kit outside a subdirectory stops with relocation guidance
When `build.sh` or `build.ps1` would register from the kit's `tests/` directory, because the kit's parent holds the output directory, and that directory is missing, as in a release archive extracted directly in the home directory, the script SHALL stop before writing any file. Its message SHALL name the missing directory and tell the operator to move the kit into a subdirectory such as `~/kits/` or `C:\Kits\`.

#### Scenario: Archive extracted in the home directory
- **WHEN** an operator runs `./build.sh` from `~/rust-toolchain-vX.Y.Z`, extracted from the release archive, with the default recipe directory under `~/.config`
- **THEN** the script exits nonzero, writes no file, names `~/rust-toolchain-vX.Y.Z/tests`, and tells the operator to move the kit into a subdirectory such as `~/kits/`

#### Scenario: Archive extracted in the Windows profile directory
- **WHEN** an operator runs `.\build.ps1` from a kit extracted directly in the profile directory that holds `%LOCALAPPDATA%`, with the default recipe directory
- **THEN** the script exits nonzero, creates no recipe directory, prints no registration command, and tells the operator to move the kit into a subdirectory such as `C:\Kits\`

#### Scenario: Archive extracted under a kit directory
- **WHEN** the operator extracts the same archive under `~/kits/` or `C:\Kits\` and runs the build script
- **THEN** the script writes its files and prints registration commands that enter the kit directory

### Requirement: Windows recipes are published read-only
`build.ps1` SHALL publish the `rust` recipe on Windows with the read-only attribute before it reports success, so that `--hull-toolchain add` accepts it under default DrvFS permissions. A rebuild SHALL replace a read-only recipe and leave the new one read-only. When a recipe cannot be replaced or its attribute cannot be set, the build SHALL exit nonzero, name the recipe and print no registration command.

#### Scenario: First build
- **WHEN** an operator runs `.\build.ps1` on Windows and no recipe exists
- **THEN** the build succeeds, the published recipe has the read-only attribute, and the printed `--hull-toolchain add` commands register it without a permission error

#### Scenario: Rebuild over a read-only recipe
- **WHEN** the operator reruns `.\build.ps1` and a recipe from an earlier build is read-only
- **THEN** the build replaces the recipe and the new recipe has the read-only attribute

#### Scenario: Failed rebuild
- **WHEN** the build cannot replace an existing read-only recipe
- **THEN** the build exits nonzero with a diagnostic that names the recipe, prints no registration command, and the existing recipe keeps its read-only attribute

#### Scenario: Attribute cannot be set
- **WHEN** the build cannot set the read-only attribute on a published recipe
- **THEN** the build exits nonzero with a diagnostic that names the recipe and prints no registration command

### Requirement: Operators install the kit from verified releases
For each platform, `README.md` SHALL install the kit from its published GitHub Release: download, checksum and attestation verification, extraction under `~/kits/` or `C:\Kits\`, then the build and the printed commands. Upgrade and rollback SHALL use releases. Operator sections SHALL check an installation with `--hull-toolchain verify`. `git clone`, `git pull`, smoke tests and host unit tests SHALL appear only in the maintainer section, which starts from a clone.

#### Scenario: First installation on Linux, WSL2 or macOS
- **WHEN** an operator follows the Linux and WSL2 or the macOS section for kit version `X.Y.Z`
- **THEN** the steps download `rust-toolchain-vX.Y.Z.tar.gz` and `SHA256SUMS` from the kit's GitHub Release, verify the checksum with `sha256sum` (`shasum -a 256` on macOS) and the attestation with `gh attestation verify`, extract the archive under `~/kits/`, and run `./build.sh` and the printed commands from `~/kits/rust-toolchain-vX.Y.Z`

#### Scenario: First installation on Windows
- **WHEN** an operator follows the Windows section for kit version `X.Y.Z`
- **THEN** the steps download `rust-toolchain-vX.Y.Z.zip` and `SHA256SUMS`, compare the archive's SHA-256 with its `SHA256SUMS` line in PowerShell, verify its attestation, extract it under `C:\Kits\`, and run `.\build.ps1` and the printed commands from `C:\Kits\rust-toolchain-vX.Y.Z`
- **AND** the section explains how to unblock the extracted scripts when the archive was downloaded with a browser

#### Scenario: Upgrade and rollback
- **WHEN** an operator reads "Upgrading and rolling back"
- **THEN** an upgrade installs the new release next to the previous one, builds it, registers its printed recipe, and keeps the previous directory until rollback is no longer needed
- **AND** a rollback builds the previous release again in its directory and registers its printed recipe

#### Scenario: Operator steps use only archive files
- **WHEN** an operator follows any operator section of `README.md` from an extracted archive
- **THEN** every file and command it uses is in the archive or installed by the wrappers, and the installation is checked with `--hull-toolchain verify rust`
- **AND** `git clone`, `git pull`, the smoke tests and the host unit tests appear only under "Maintainers: working from a clone"

### Requirement: README states the minimum Hull
The prerequisites of each platform section in `README.md` SHALL name Hull `v1.2.0` or later, whose sessions set `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`, and SHALL give the command that shows both variables in a session. `README.md` SHALL name no `hull-ref-N` tag.

#### Scenario: Operator checks the minimum Hull
- **WHEN** an operator reads the prerequisites of the Linux and WSL2, Windows or macOS section
- **THEN** they name a Hull release at `v1.2.0` or later and the two session variables, say that `echo "$HULL_CACHE_DIR $HULL_SCRATCH_DIR"` must print `/hull-cache /hull-scratch` in a session, and name no `hull-ref-N` tag

### Requirement: README describes the libraries and Podman Machine recovery
`README.md` SHALL say where the toolchain and mirror libraries live: on the host on native Linux and standalone WSL2, and, through the Windows or macOS Podman Machine, extracted toolchains inside the machine with mirror profiles and recipe snapshots on the host. After the machine is recreated, it SHALL restore toolchains through the `--hull-setup` prompt or `hull-core --hull-toolchain restore`, with no new registration. Windows host CA commands SHALL name the `hull` machine.

#### Scenario: Library locations
- **WHEN** an operator reads the start of the Operators section of `README.md`
- **THEN** it names `~/.local/share/hull-toolchains` and `~/.local/share/hull-mirrors` for native Linux and standalone WSL2, and `%USERPROFILE%\.config\hull\shared\` and `~/.config/hull/shared/` as the host directories of the Windows and macOS Podman Machine

#### Scenario: Podman Machine recreated on Windows
- **WHEN** an operator reads the Windows section after recreating the Podman Machine
- **THEN** it says that the extracted toolchains are removed, that mirror profiles stay in `%USERPROFILE%\.config\hull\shared\mirrors\` and recipe snapshots in `%USERPROFILE%\.config\hull\shared\toolchains\`, and that rerunning `--hull-setup` and accepting its restore prompt, or running `hull-core --hull-toolchain restore`, restores the toolchains with no new `add`

#### Scenario: Podman Machine recreated on macOS
- **WHEN** an operator reads the macOS section after recreating the Podman Machine
- **THEN** it says that the extracted toolchains are removed, that mirror profiles stay in `~/.config/hull/shared/mirrors/` and recipe snapshots in `~/.config/hull/shared/toolchains/`, and that rerunning `--hull-setup` and accepting its restore prompt, or running `hull-core --hull-toolchain restore`, restores the toolchains with no new `add`

#### Scenario: Host CA import on Windows
- **WHEN** an operator behind a TLS-intercepting proxy reads the Windows prerequisites
- **THEN** they enable host CA trust in `--hull-install` / `--hull-setup`, or run `podman machine stop hull`, `podman machine set hull --import-native-ca` and `podman machine start hull`, and no `podman machine stop`, `set` or `start` command in `README.md` omits the machine name
