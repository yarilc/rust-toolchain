# rust-toolchain

A zero-build Rust toolchain kit providing Rust `1.101.0` (`rustc`, `cargo`, `rust-std` gnu + musl, and `rust-lld`) and the companion crates.io dependency mirror profile for the sandbox toolchain and mirror libraries of the seven Hull products.

The recipes pin 5 component extractions across 4 official `static.rust-lang.org` `.tar.xz` archives per architecture by SHA-256 without building any image on the host. Each configures `CARGO_HOME=/hull-cache/cargo`, `CARGO_BUILD_TARGET=<arch>-unknown-linux-musl` (`x86_64-unknown-linux-musl` or `aarch64-unknown-linux-musl`), `CARGO_TARGET_<ARCH>_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, `"registries": ["crates-io"]`, and `"default": true`.

## Architecture status

| Target Linux architecture | Recipe | Status |
| --- | --- | --- |
| `x86_64` (`amd64`) | `recipes/rust.x86_64.json` | Reviewed and pinned (`1.101.0`) |
| `aarch64` (`arm64`) | `recipes/rust.aarch64.json` | Reviewed and pinned (`1.101.0`) |

`build.sh` and `build.ps1` auto-detect the host architecture (normalizing `amd64`/`x64` to `x86_64` and `arm64` to `aarch64`) and accept `--arch` / `-Arch`. When a requested architecture has no reviewed recipe under `recipes/`, both scripts exit nonzero before writing anything and list the available architectures.

## Operators

Every sandbox wrapper (`hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz`, or `hull-slate`) shares one toolchain library and one mirror library. On native Linux and standalone WSL2, both are on the host, in `~/.local/share/hull-toolchains` and `~/.local/share/hull-mirrors`. Through the Windows or macOS Podman Machine, the extracted toolchains are inside the machine, while mirror profiles and recipe snapshots stay on the host, under `%USERPROFILE%\.config\hull\shared\` on Windows and `~/.config/hull/shared/` on macOS.

`build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) install `rust-1.101.0.json` and `crates-io-mirror-1.json` outside every session-writable workspace and never mutate either sandbox library directly. **Toolchain registration and mirror registration are separate operator decisions:**

1. Register `rust-1.101.0.json` with `--hull-toolchain add`.
2. *(Optional)* Register `crates-io-mirror-1.json` with `--hull-mirror add` if you want `mirror` or `provider` sessions to fetch crates from crates.io (`https://index.crates.io/` and `https://static.crates.io/crates/`).

**Keep this kit and its output directory outside every sandbox workspace, and do not run `add` from your home directory (`~`).** Both `--hull-toolchain add` and `--hull-mirror add` refuse files inside the directory they run from (or inside its parent when setup saved the worktree scope). Always run the commands as printed by `build.sh` or `build.ps1`.

### Releases

Install the kit from its [GitHub Releases](https://github.com/yarilc/rust-toolchain/releases), not from a clone: `main` can hold changes that no release has smoke-tested yet. Each release publishes the kit in two formats, `rust-toolchain-vX.Y.Z.tar.gz` and `rust-toolchain-vX.Y.Z.zip`, with `SHA256SUMS` and a build provenance attestation for each archive. The archive holds everything the operator steps below use; tests, planning files and CI configuration stay in the repository.

The steps below install version `1.1.0`, the version of this README. Note: the latest published `v1.1.0` archive ships Rust `1.100.1` (`rust-1.100.1.json`), whereas `main` already updates the recipes to Rust `1.101.0` (`rust-1.101.0.json`) for the next kit release. The `v1.1.0` download URLs stay aligned with `VERSION` (`1.1.0`) until that release is tagged. Before you run the archive's files, verify both:
- **Checksum:** detects a damaged or incomplete download.
- **Attestation:** `gh attestation verify` checks, with the [GitHub CLI](https://cli.github.com/), that the archive was built by this repository's release workflow. If you cannot install the GitHub CLI, the checksum alone still detects a damaged download, but it does not prove where the archive came from.

Each archive extracts into its own versioned directory, such as `rust-toolchain-v1.1.0/`. Extract it under a kit directory such as `~/kits/` or `C:\Kits\`, never directly in your home directory: `build.sh` and `build.ps1` stop there and ask you to move the kit into a subdirectory.

### Linux and WSL2

Use this workflow on a native Linux host or inside a standalone WSL2 Linux distribution (for example Ubuntu in WSL2) that runs its own rootless Podman engine and Linux sandbox wrapper. If you run the sandbox from Windows PowerShell with `podman.exe` and its WSL-backed `hull` Podman Machine instead, follow [Windows (Podman Machine)](#windows-podman-machine).

Prerequisites:
- rootless Podman running as your own non-root user:
  ```bash
  podman info --format '{{.Host.Security.Rootless}}'   # must print: true
  ```
- a configured sandbox wrapper (`--hull-setup`);
- **a Hull release at `v1.2.0` or later**, whose sessions set `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`, where the recipe keeps `CARGO_HOME` (inside a session, `echo "$HULL_CACHE_DIR $HULL_SCRATCH_DIR"` must print `/hull-cache /hull-scratch`);
- Python 3 (also required by the sandbox wrappers);
- on standalone WSL2, keep the kit and the recipe directory on the native WSL2 Linux filesystem (`~/...`, `~/.config/...`) rather than under `/mnt/c` (`drvfs`);
- HTTPS access to `static.rust-lang.org` during toolchain registration only so `--hull-toolchain add` can fetch and SHA-256-verify the 4 pinned archives once each (behind a TLS-intercepting proxy, enable host CA trust in `--hull-setup`);
- for `--hull-mirror add`, every ancestor directory of `--recipe-dir` must belong to your user or `root` and must not be writable by group or others (`chmod 700 ~/.config` if your distribution created `~/.config` with `0775`).

#### Install from a release

Download the release into `~/kits`, verify it and extract it:

```bash
mkdir -p ~/kits && cd ~/kits
curl -fLO https://github.com/yarilc/rust-toolchain/releases/download/v1.1.0/rust-toolchain-v1.1.0.tar.gz
curl -fLO https://github.com/yarilc/rust-toolchain/releases/download/v1.1.0/SHA256SUMS
grep ' rust-toolchain-v1.1.0.tar.gz$' SHA256SUMS | sha256sum -c -
gh attestation verify rust-toolchain-v1.1.0.tar.gz --repo yarilc/rust-toolchain \
  --signer-workflow yarilc/rust-toolchain/.github/workflows/release.yml
tar -xzf rust-toolchain-v1.1.0.tar.gz
```

Install the Rust recipe and crates.io mirror profile:

```bash
cd ~/kits/rust-toolchain-v1.1.0
./build.sh
```

Useful options for `build.sh`:
- `--arch x86_64|aarch64`: override architecture auto-detection.
- `--recipe-dir DIR`: write files to another private directory outside the kit (default: `${XDG_CONFIG_HOME:-$HOME/.config}/rust-toolchain`, created with mode `0700`).
- `--mirror-name NAME`: override the installed mirror profile name (default: `crates-io`, matching `"registries": ["crates-io"]` in `rust`).
- `--mirror-default`: set `"default": true` on the installed mirror profile (default: `false`; when named `crates-io`, the default `rust` toolchain selects it automatically in `mirror` and `provider` sessions).
- `--no-register-hint`: omit installed paths and registration commands from stdout.

With the kit in `~/kits/rust-toolchain-v1.1.0`, `build.sh` prints separate toolchain and optional mirror commands:

```bash
cd /home/me/kits/rust-toolchain-v1.1.0 && hull-core --hull-toolchain add /home/me/.config/rust-toolchain/rust-1.101.0.json

# Optional (only if you want crates.io downloads in mirror or provider mode):
cd /home/me/kits/rust-toolchain-v1.1.0 && hull-core --hull-mirror add /home/me/.config/rust-toolchain/crates-io-mirror-1.json
hull-core --hull-mirror verify crates-io
```

Any wrapper works in place of `hull-core`.

Managing the installed toolchain and mirror profile:

```bash
hull-core --hull-toolchain list
hull-core --hull-toolchain verify rust
hull-core --hull-toolchain remove rust

hull-core --hull-mirror list
hull-core --hull-mirror verify crates-io
hull-core --hull-mirror remove crates-io
```

### Windows (Podman Machine)

Use this workflow from Windows PowerShell when the sandbox runs in the WSL-backed `hull` Podman Machine of `podman.exe`. If you run rootless Podman and a Linux wrapper natively inside a standalone WSL2 distribution instead, follow [Linux and WSL2](#linux-and-wsl2).

Prerequisites:
- `podman.exe` on `PATH` with WSL, and the `hull` Podman Machine that a wrapper's `--hull-install` or `--hull-setup` creates (it may be stopped: the wrappers start and stop it);
- **a Hull release at `v1.2.0` or later**, whose sessions set `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`, where the recipe keeps `CARGO_HOME` (inside a session, `echo "$HULL_CACHE_DIR $HULL_SCRATCH_DIR"` must print `/hull-cache /hull-scratch`);
- Windows PowerShell 5.1 or PowerShell 7 allowing local scripts (for example `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`);
- the kit and the recipe directory on a local Windows drive letter (`C:\...`; UNC shares are rejected);
- HTTPS access to `static.rust-lang.org` from the machine during registration (behind a TLS-intercepting proxy, enable host CA trust in `--hull-install` / `--hull-setup`, which imports the Windows CAs into the `hull` machine with Podman 6.0+, or run `podman machine stop hull`, `podman machine set hull --import-native-ca` and `podman machine start hull` once while no sandbox session is running).

#### Install from a release

From PowerShell, download the release into `C:\Kits`, compare the archive with its `SHA256SUMS` line, verify its attestation and extract it:

```powershell
New-Item -ItemType Directory -Force -Path C:\Kits | Out-Null
Set-Location -LiteralPath C:\Kits
Invoke-WebRequest -UseBasicParsing -OutFile rust-toolchain-v1.1.0.zip -Uri https://github.com/yarilc/rust-toolchain/releases/download/v1.1.0/rust-toolchain-v1.1.0.zip
Invoke-WebRequest -UseBasicParsing -OutFile SHA256SUMS -Uri https://github.com/yarilc/rust-toolchain/releases/download/v1.1.0/SHA256SUMS
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath rust-toolchain-v1.1.0.zip).Hash.ToLowerInvariant()
if (-not (Get-Content -LiteralPath SHA256SUMS | Where-Object { $_ -eq "$hash  rust-toolchain-v1.1.0.zip" })) { throw 'rust-toolchain-v1.1.0.zip does not match SHA256SUMS' }
gh attestation verify rust-toolchain-v1.1.0.zip --repo yarilc/rust-toolchain --signer-workflow yarilc/rust-toolchain/.github/workflows/release.yml
Expand-Archive -LiteralPath rust-toolchain-v1.1.0.zip -DestinationPath C:\Kits
```

If you downloaded the archive with a browser instead, Windows marks the extracted scripts as downloaded from the internet and `RemoteSigned` refuses to run them. After verifying the archive, unblock them once:

```powershell
Get-ChildItem -LiteralPath C:\Kits\rust-toolchain-v1.1.0 -Recurse | Unblock-File
```

Then build from the extracted directory:

```powershell
Set-Location -LiteralPath C:\Kits\rust-toolchain-v1.1.0
.\build.ps1
```

`build.ps1` does not call `podman.exe` or the Podman Machine. It writes `rust-1.101.0.json` and `crates-io-mirror-1.json` (LF, UTF-8 without BOM) under `%LOCALAPPDATA%\rust-toolchain` (override with `-RecipeDir`, on a local drive outside the kit; pass `-Arch`, `-MirrorName`, `-MirrorDefault`, or `-NoRegisterHint` as needed) and prints separate PowerShell registration commands:

```powershell
Set-Location -LiteralPath 'C:\Kits\rust-toolchain-v1.1.0'
hull-core --hull-toolchain add 'C:\Users\me\AppData\Local\rust-toolchain\rust-1.101.0.json'

# Optional (only if you want crates.io downloads in mirror or provider mode):
Set-Location -LiteralPath 'C:\Kits\rust-toolchain-v1.1.0'
hull-core --hull-mirror add 'C:\Users\me\AppData\Local\rust-toolchain\crates-io-mirror-1.json'
hull-core --hull-mirror verify 'crates-io'
```

On Windows the build sets the read-only attribute on each toolchain recipe it publishes, because the sandbox sees DrvFS files without it as group- and world-writable and refuses them; run the printed `--hull-toolchain add` command as is, without changing attributes or permissions. A rebuild replaces a read-only recipe and leaves the new one read-only; if the build fails, an existing recipe keeps its attribute.

Run the commands as printed with any sandbox wrapper (`hull-core`, `hull-amber`, `hull-jade`, etc.), never from your home folder (`C:\Users\me`).

If you recreate the Podman Machine, the extracted toolchains inside it are removed, but your mirror profiles stay on the host in `%USERPROFILE%\.config\hull\shared\mirrors\` and your recipe snapshots in `%USERPROFILE%\.config\hull\shared\toolchains\`. Rerun `--hull-setup` and accept its prompt to restore the saved toolchains, or run `hull-core --hull-toolchain restore`; you do not add the recipe or the mirror profile again.

### macOS (Apple Silicon Podman Machine)

Use this workflow from a native macOS terminal (`zsh` or `bash`) on Apple Silicon (`arm64` / `aarch64`) when running Homebrew `podman` and its `hull` Podman Machine with a managed sandbox command.

Prerequisites:
- the `hull` Podman Machine (`podman machine list`) that a wrapper's `--hull-setup` creates (it may be stopped: the wrappers start and stop it);
- **a Hull release at `v1.2.0` or later**, whose sessions set `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`, where the recipe keeps `CARGO_HOME` (inside a session, `echo "$HULL_CACHE_DIR $HULL_SCRATCH_DIR"` must print `/hull-cache /hull-scratch`);
- Python 3 on macOS (also required by the sandbox wrapper);
- keep the kit and `--recipe-dir` under a host path shared with the Podman Machine (such as `~/kits/rust-toolchain-v1.1.0` and the default `~/.config/rust-toolchain`), outside every sandbox workspace;
- HTTPS access to `static.rust-lang.org` from the Podman Machine during toolchain registration (behind a TLS-intercepting proxy, enable host CA trust in `--hull-setup`, which imports the macOS CAs into `hull`).

#### Install from a release

From your Mac terminal, download the release into `~/kits`, verify it and extract it (macOS uses `shasum -a 256` for the checksum):

```bash
mkdir -p ~/kits && cd ~/kits
curl -fLO https://github.com/yarilc/rust-toolchain/releases/download/v1.1.0/rust-toolchain-v1.1.0.tar.gz
curl -fLO https://github.com/yarilc/rust-toolchain/releases/download/v1.1.0/SHA256SUMS
grep ' rust-toolchain-v1.1.0.tar.gz$' SHA256SUMS | shasum -a 256 -c -
gh attestation verify rust-toolchain-v1.1.0.tar.gz --repo yarilc/rust-toolchain \
  --signer-workflow yarilc/rust-toolchain/.github/workflows/release.yml
tar -xzf rust-toolchain-v1.1.0.tar.gz
```

Then build from the extracted directory:

```bash
cd ~/kits/rust-toolchain-v1.1.0
./build.sh
```

`build.sh` automatically normalizes `arm64` to `aarch64`, selects `recipes/rust.aarch64.json`, writes `rust-1.101.0.json` and `crates-io-mirror-1.json` under `~/.config/rust-toolchain` (mode `0700`), and prints the exact commands to run directly from your macOS terminal — no manual `podman machine ssh` is required. Run the printed `--hull-toolchain add` command (and optionally `--hull-mirror add` and `verify`) with any configured sandbox wrapper (`hull-core`, `hull-amber`, `hull-jade`, etc.), never from `~`.

If you recreate the Podman Machine, the extracted toolchains inside it are removed, but your mirror profiles stay on the Mac in `~/.config/hull/shared/mirrors/` and your recipe snapshots in `~/.config/hull/shared/toolchains/`. Rerun `--hull-setup` and accept its prompt to restore the saved toolchains, or run `hull-core --hull-toolchain restore`; you do not add the recipe or the mirror profile again.

## Using Rust inside a sandbox session

Once registered, `rust` appears in `/toolchains/toolchains.md` and is added to `PATH` automatically in new sessions (`"default": true`). In an already-running session (or explicitly in any script), source `/toolchains/rust/env.sh`:

```bash
. /toolchains/rust/env.sh && rustc --version && cargo --version
```

Environment variables configured by the recipes:
- `CARGO_HOME=/hull-cache/cargo`
- `x86_64`: `CARGO_BUILD_TARGET=x86_64-unknown-linux-musl` and `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`
- `aarch64`: `CARGO_BUILD_TARGET=aarch64-unknown-linux-musl` and `CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`

**Where Cargo writes:** `CARGO_HOME` is in `/hull-cache`, the session's guest cache: private to the project and state directory, kept across sessions (on Windows and macOS, until the Podman Machine is recreated), and mounted `noexec`. The registry index, downloaded crates and git checkouts are found again by later sessions of the same project, instead of filling the session's small `/tmp`. Builds still go to the project's `target/` directory. Programs installed with `cargo install` land in `/hull-cache/cargo/bin` and cannot run from there, because the toolchain library does not support self-installed tools. From the host, `--hull-cache list` shows the cache, and `--hull-cache prune --project`, run from the project directory, removes it while no session of the project uses it.

**musl + `rust-lld` model (no C linker in runtime image):**
- The sandbox runtime image intentionally omits `gcc` and a system C linker. Builds target `x86_64-unknown-linux-musl` (on `x86_64`) or `aarch64-unknown-linux-musl` (on `aarch64`) and link with `rust-lld`, allowing pure-Rust binaries and libraries to compile and execute completely offline.
- Crates with `build.rs` build scripts or procedural macros compile host `x86_64-unknown-linux-gnu` or `aarch64-unknown-linux-gnu` code that requires a host C linker and therefore fail in the base runtime image.

**Dependency downloads in `mirror` or `provider` mode:**
- `rust` declares `"registries": ["crates-io"]` and `"default": true`. When you register `crates-io-mirror-1.json` (default name `crates-io`), new `mirror` and `provider` sessions automatically generate `/opt/hull-egress/client/cargo.toml` replacing `crates-io` with the local sparse mirror (`sparse+http://127.0.0.1:18081/mirror/crates-io/crates/`), even with `"default": false` on the mirror profile.
- Pass `--config /opt/hull-egress/client/cargo.toml` explicitly to Cargo:
  ```bash
  cargo --config /opt/hull-egress/client/cargo.toml fetch
  cargo --config /opt/hull-egress/client/cargo.toml build --offline
  ```
- If you name your mirror profile something other than `crates-io` (for example `--mirror-name corporate-crates`), either pass `--mirror-default` or list it in your project's `.hull-mirrors.json`.
- For private or LAN Cargo sparse registries (Artifactory, Kellnr, Cloudsmith), adapt [mirrors/crates-io.json](mirrors/crates-io.json) with your sparse index HTTPS `base_url`, crate download `artifact_bases`, and optional LAN `addresses`.

## Verifying an installation

After registration, check the toolchain from the host with any wrapper:

```bash
hull-core --hull-toolchain verify rust
```

Inside a new session, `. /toolchains/rust/env.sh && rustc --version && cargo --version` runs offline.

## Upgrading and rolling back

- **Upgrading:** install the new release next to the current one, as in your platform's section, for example into `~/kits/rust-toolchain-vX.Y.Z/` or `C:\Kits\rust-toolchain-vX.Y.Z\`. Run its `./build.sh` or `.\build.ps1` and the printed `--hull-toolchain add` command and optionally `--hull-mirror add`. The new version replaces `rust` atomically. Keep the previous directory until you no longer need to roll back, then delete it with its archive.
- **Rolling back:** in the previous version's directory, run `./build.sh` or `.\build.ps1` again with the same options, then its printed `--hull-toolchain add` command. This registers the previous recipe again.

## Maintainers: working from a clone

Kit maintainers work from a clone of `main`, which can hold unreleased changes:

```bash
git clone https://github.com/yarilc/rust-toolchain.git ~/kits/rust-toolchain
cd ~/kits/rust-toolchain
```

Update the clone with `git pull`. Build and register from the clone as an operator does from a release. If the kit is cloned directly inside `~` (`~/rust-toolchain`), `build.sh` automatically prints `cd ~/rust-toolchain/tests && ...` so `add` passes the writable-mount check even with worktree scope enabled.

### Session smoke tests

Run inside a sandbox session started from the clone (or any writable project directory holding it):

```bash
# Offline session: verifies HULL_CACHE_DIR and HULL_SCRATCH_DIR, rustc, cargo,
# rust-lld, env vars, and offline
# musl cargo build + binary execution
bash tests/smoke-rust.sh

# Mirror or provider session (with crates-io mirror profile active):
bash tests/smoke-cargo-mirror.sh
# Or with another pure-Rust crate@version:
bash tests/smoke-cargo-mirror.sh itoa@1.0.15
```

### Host unit tests

On native Linux or standalone WSL2:

```bash
python3 -m unittest discover -s tests -v
```

If `/tmp` is world-writable and `$HOME/.cache` is unavailable or group-writable, set `RUST_TOOLCHAIN_TEST_TMPDIR` to a private `0700` directory before running `unittest`. Set `HULL_REFERENCE_DIR` to a `hull` checkout to run the monorepo recipe cross-validation checks (by default the tests look for the sibling `../hull`).

On Windows PowerShell 5.1 or PowerShell 7:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests\build_ps1_tests.ps1
# Or with PowerShell 7:
pwsh -NoProfile -File tests\build_ps1_tests.ps1
```

On Linux or macOS with PowerShell 7, run `pwsh -NoProfile -File tests/build_ps1_tests.ps1`.

### Releasing

A release bumps `VERSION` and updates this README's release names and download paths to the new version in the same commit: the release packaging refuses a README that names another version.

Before a version is tagged, an operator runs the offline smoke tests
(`tests/smoke-rust.sh`) in Hull sessions on x86_64 and on aarch64 and records both runs in
`release-smoke.json`, committing only that file on the tested commit. The
release workflow publishes nothing unless that record confirms the tagged
version on both architectures with no other change since the tested commit.
Mirror smoke tests are manual checks outside this gate. The shared release
files come from hull; see its `docs/propagation.md`, section "Toolchain
kits".
