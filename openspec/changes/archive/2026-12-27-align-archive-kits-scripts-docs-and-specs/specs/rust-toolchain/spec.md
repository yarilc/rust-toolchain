## ADDED Requirements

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

## MODIFIED Requirements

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
