# rust-toolchain

A zero-build Rust toolchain kit providing Rust `1.100.1` (`rustc`, `cargo`, `rust-std` gnu + musl, and `rust-lld`) and the companion crates.io dependency mirror profile for the sandbox toolchain and mirror libraries (`hull-core` and its sibling wrappers).

The recipes pin 5 component extractions across 4 official `static.rust-lang.org` `.tar.xz` archives per architecture by SHA-256 without building any image on the host. Each configures `CARGO_HOME=/tmp/cargo`, `CARGO_BUILD_TARGET=<arch>-unknown-linux-musl` (`x86_64-unknown-linux-musl` or `aarch64-unknown-linux-musl`), `CARGO_TARGET_<ARCH>_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`, `"registries": ["crates-io"]`, and `"default": true`.

## Architecture status

| Target Linux architecture | Recipe | Status |
| --- | --- | --- |
| `x86_64` (`amd64`) | `recipes/rust.x86_64.json` | Reviewed and pinned (`1.100.1`) |
| `aarch64` (`arm64`) | `recipes/rust.aarch64.json` | Reviewed and pinned (`1.100.1`) |

`build.sh` and `build.ps1` auto-detect the host architecture (normalizing `amd64`/`x64` to `x86_64` and `arm64` to `aarch64`) and accept `--arch` / `-Arch`. When a requested architecture has no reviewed recipe under `recipes/`, both scripts exit nonzero before writing anything and list the available architectures.

## Operators

Every sandbox wrapper (`hull-core`, `hull-amber`, `hull-jade`, `hull-slate`, `hull-quartz`, or `hull-cobalt`) shares one host toolchain library (`~/.local/share/hull-toolchains`) and one host mirror library (`~/.local/share/hull-mirrors`).

`build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) install `rust-1.100.1.json` and `crates-io-mirror-1.json` outside every session-writable workspace and never mutate either sandbox library directly. **Toolchain registration and mirror registration are separate operator decisions:**

1. Register `rust-1.100.1.json` with `--hull-toolchain add`.
2. *(Optional)* Register `crates-io-mirror-1.json` with `--hull-mirror add` if you want `mirror` or `provider` sessions to fetch crates from crates.io (`https://index.crates.io/` and `https://static.crates.io/crates/`).

**Keep this kit and its output directory outside every sandbox workspace, and do not run `add` from your home directory (`~`).** Both `--hull-toolchain add` and `--hull-mirror add` refuse files inside the directory they run from (or inside its parent when setup saved the worktree scope). Always run the commands as printed by `build.sh` or `build.ps1`.

### Linux and WSL2

Use this workflow on a native Linux host or inside a standalone WSL2 Linux distribution (for example Ubuntu in WSL2) that runs its own rootless Podman engine and Linux sandbox wrapper. If you run the sandbox from Windows PowerShell with Podman Desktop's WSL-backed Podman Machine instead, follow [Windows (Podman Machine)](#windows-podman-machine).

Prerequisites:
- rootless Podman running as your own non-root user:
  ```bash
  podman info --format '{{.Host.Security.Rootless}}'   # must print: true
  ```
- a configured sandbox wrapper (`--hull-setup`; `hull-ref-1+`, `hull-ref-1+` recommended for dependency mirrors);
- Python 3 (also required by the sandbox wrappers);
- on standalone WSL2, keep this checkout and the recipe directory on the native WSL2 Linux filesystem (`~/...`, `~/.config/...`) rather than under `/mnt/c` (`drvfs`);
- HTTPS access to `static.rust-lang.org` during toolchain registration only so `--hull-toolchain add` can fetch and SHA-256-verify the 4 pinned archives once each (behind a TLS-intercepting proxy, enable host CA trust in `--hull-setup`);
- for `--hull-mirror add`, every ancestor directory of `--recipe-dir` must belong to your user or `root` and must not be writable by group or others (`chmod 700 ~/.config` if your distribution created `~/.config` with `0775`).

Install the Rust recipe and crates.io mirror profile:

```bash
git clone https://github.com/yarilc/rust-toolchain.git ~/kits/rust-toolchain
cd ~/kits/rust-toolchain
./build.sh
```

Useful options for `build.sh`:
- `--arch x86_64|aarch64`: override architecture auto-detection.
- `--recipe-dir DIR`: write files to another private directory outside the kit (default: `${XDG_CONFIG_HOME:-$HOME/.config}/rust-toolchain`, created with mode `0700`).
- `--mirror-name NAME`: override the installed mirror profile name (default: `crates-io`, matching `"registries": ["crates-io"]` in `rust`).
- `--mirror-default`: set `"default": true` on the installed mirror profile (default: `false`; when named `crates-io`, the default `rust` toolchain selects it automatically in `mirror` and `provider` sessions).
- `--no-register-hint`: omit installed paths and registration commands from stdout.

With the clone in `~/kits/rust-toolchain`, `build.sh` prints separate toolchain and optional mirror commands:

```bash
cd /home/me/kits/rust-toolchain && hull-core --hull-toolchain add /home/me/.config/rust-toolchain/rust-1.100.1.json

# Optional (only if you want crates.io downloads in mirror or provider mode):
cd /home/me/kits/rust-toolchain && hull-core --hull-mirror add /home/me/.config/rust-toolchain/crates-io-mirror-1.json
hull-core --hull-mirror verify crates-io
```

Any wrapper works in place of `hull-core`. If the kit is cloned directly inside `~` (`~/rust-toolchain`), `build.sh` automatically prints `cd ~/rust-toolchain/tests && ...` so `add` passes the writable-mount check even with worktree scope enabled.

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

Use this workflow from Windows PowerShell when the sandbox runs in Podman Desktop's WSL-backed Podman Machine. If you run rootless Podman and a Linux wrapper natively inside a standalone WSL2 distribution instead, follow [Linux and WSL2](#linux-and-wsl2).

Prerequisites:
- a running rootless Podman Machine with the WSL provider and a configured sandbox wrapper (`--hull-install` / `--hull-setup`; `hull-ref-1+` recommended);
- Windows PowerShell 5.1 or PowerShell 7 allowing local scripts (for example `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`);
- this checkout and the recipe directory on a local Windows drive letter (`C:\...`; UNC shares are rejected);
- HTTPS access to `static.rust-lang.org` from the machine during registration (behind a TLS-intercepting proxy, enable host CA trust in `--hull-setup` and run `podman machine stop`, `podman machine set --import-native-ca`, `podman machine start` once).

From PowerShell in this checkout on a local drive:

```powershell
git clone https://github.com/yarilc/rust-toolchain.git C:\Kits\rust-toolchain
cd C:\Kits\rust-toolchain
.\build.ps1
```

`build.ps1` does not call `podman.exe` or the Podman Machine. It writes `rust-1.100.1.json` and `crates-io-mirror-1.json` (LF, UTF-8 without BOM) under `%LOCALAPPDATA%\rust-toolchain` (override with `-RecipeDir`, on a local drive outside the kit; pass `-MirrorName`, `-MirrorDefault`, or `-NoRegisterHint` as needed) and prints separate PowerShell registration commands:

```powershell
Set-Location -LiteralPath 'C:\Kits\rust-toolchain'
hull-core --hull-toolchain add 'C:\Users\me\AppData\Local\rust-toolchain\rust-1.100.1.json'

# Optional (only if you want crates.io downloads in mirror or provider mode):
Set-Location -LiteralPath 'C:\Kits\rust-toolchain'
hull-core --hull-mirror add 'C:\Users\me\AppData\Local\rust-toolchain\crates-io-mirror-1.json'
hull-core --hull-mirror verify 'crates-io'
```

On Windows the build sets the read-only attribute on each toolchain recipe it publishes, because the sandbox sees DrvFS files without it as group- and world-writable and refuses them; run the printed `--hull-toolchain add` command as is, without changing attributes or permissions. A rebuild replaces a read-only recipe and leaves the new one read-only; if the build fails, an existing recipe keeps its attribute.

Run the commands as printed with any sandbox wrapper (`hull-core`, `hull-amber`, `hull-jade`, etc.), never from your home folder (`C:\Users\me`).

If you recreate the Podman Machine, its toolchain and mirror libraries are removed: rerun `--hull-install` / `--hull-setup`, then register `rust` and (optionally) `crates-io` again.

### macOS (Apple Silicon Podman Machine)

Use this workflow from a native macOS terminal (`zsh` or `bash`) on Apple Silicon (`arm64` / `aarch64`) when running Podman Desktop's Linux Podman Machine with a `hull-ref-1+` managed sandbox command (`hull-ref-1+` required for SELinux-enforcing Podman Machine Linux guests).

Prerequisites:
- a running rootless Podman Machine (`podman machine list`) and a configured macOS sandbox wrapper (`--hull-install` / `--hull-setup`, `hull-ref-1+` recommended);
- Python 3 on macOS (also required by the sandbox wrapper);
- keep this checkout and `--recipe-dir` under a host path shared with the Podman Machine (such as `~/kits/rust-toolchain` and the default `~/.config/rust-toolchain`), outside every sandbox workspace;
- HTTPS access to `static.rust-lang.org` from the Podman Machine during toolchain registration (behind a TLS-intercepting proxy, enable host CA trust in `--hull-setup` and import your CA into the Podman Machine).

From a native macOS terminal:

```bash
git clone https://github.com/yarilc/rust-toolchain.git ~/kits/rust-toolchain
cd ~/kits/rust-toolchain
./build.sh
```

`build.sh` automatically normalizes `arm64` to `aarch64`, selects `recipes/rust.aarch64.json`, writes `rust-1.100.1.json` and `crates-io-mirror-1.json` under `~/.config/rust-toolchain` (mode `0700`), and prints the exact commands to run directly from your macOS terminal — no manual `podman machine ssh` is required. Run the printed `--hull-toolchain add` command (and optionally `--hull-mirror add` and `verify`) with any configured sandbox wrapper (`hull-core`, `hull-amber`, `hull-jade`, etc.), never from `~`.

If you recreate the Podman Machine, its toolchain and mirror libraries are removed: rerun `--hull-install` / `--hull-setup`, then register `rust` and (optionally) `crates-io` again.

## Using Rust inside a sandbox session

Once registered, `rust` appears in `/toolchains/toolchains.md` and is added to `PATH` automatically in new sessions (`"default": true`). In an already-running session (or explicitly in any script), source `/toolchains/rust/env.sh`:

```bash
. /toolchains/rust/env.sh && rustc --version && cargo --version
```

Environment variables configured by the recipes:
- `CARGO_HOME=/tmp/cargo`
- `x86_64`: `CARGO_BUILD_TARGET=x86_64-unknown-linux-musl` and `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`
- `aarch64`: `CARGO_BUILD_TARGET=aarch64-unknown-linux-musl` and `CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld`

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

## Verification and smoke tests

### Session smoke tests

Run inside a sandbox session started from this checkout (or any writable project directory):

```bash
# Offline session: verifies rustc, cargo, rust-lld, env vars, and offline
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

If `/tmp` is world-writable and `$HOME/.cache` is unavailable or group-writable, set `RUST_TOOLCHAIN_TEST_TMPDIR` to a private `0700` directory before running `unittest`.

On Windows PowerShell 5.1 or PowerShell 7:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests\build_ps1_tests.ps1
# Or with PowerShell 7:
pwsh -NoProfile -File tests/build_ps1_tests.ps1
```

## Upgrading and rolling back

- **Upgrading:** update this repository (`git pull`), rerun `./build.sh` or `.\build.ps1`, and run the printed `--hull-toolchain add` command and optionally `--hull-mirror add`.
- **Rolling back:** register the previous `rust-<old-version>.json` file again with `--hull-toolchain add`.

## Releases

Each kit version is published as a GitHub Release of
[`yarilc/rust-toolchain`](https://github.com/yarilc/rust-toolchain/releases) with a source
archive in two formats (`rust-toolchain-vX.Y.Z.tar.gz` and `.zip`), `SHA256SUMS` and
a build provenance attestation for each file. Download the archive and
`SHA256SUMS`, then verify them before use:

```bash
sha256sum -c --ignore-missing SHA256SUMS
gh attestation verify rust-toolchain-vX.Y.Z.tar.gz --repo yarilc/rust-toolchain
```

The archive holds the files an operator needs to build and register the
toolchain; tests, planning files and CI configuration stay in the repository.

Before a version is tagged, an operator runs the offline smoke tests
(`tests/smoke-rust.sh`) in Hull sessions on x86_64 and on aarch64 and records both runs in
`release-smoke.json`, committing only that file on the tested commit. The
release workflow publishes nothing unless that record confirms the tagged
version on both architectures with no other change since the tested commit.
Mirror smoke tests are manual checks outside this gate. The shared release
files come from hull-core; see its `docs/propagation.md`, section "Toolchain
kits".
