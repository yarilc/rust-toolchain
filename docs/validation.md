# Validation record

## align-node-rocky9-rust-kits-docs (2026-12-31)

Maintenance documentation, comment and validation-record alignment on branch
`align-node-rocky9-rust-kits-docs`. No OpenSpec change, pin, recipe, mirror
profile, `VERSION` (`1.1.0`) or release archive file list changed.

### Environment

- Linux `aarch64`, Python 3.11.2, rootless Podman without network for the
  test containers.
- Host unit tests ran in a fresh private `0700` directory under the workspace
  `.scratch/<topic>/`, with `TMPDIR`, `HULL_TEST_TMPDIR`, the kit's
  `*_TOOLCHAIN_TEST_TMPDIR` variable, and `HULL_REFERENCE_DIR=<workspace>/hull`.
- PowerShell tests ran offline in `localhost/powershell:1.1.0` (PowerShell
  7.6.11, non-root `ubuntu` user, read-only kit, private `0700` tmpfs subdir);
  PSScriptAnalyzer 1.25.0 ran through `hull/tools/powershell.sh` with
  `HULL_POWERSHELL_IMAGE=localhost/powershell:1.1.0`.
- The test suites ran from prepared scripts that each wrote their own log;
  every result below was checked directly against its log.

### Changes

- `build.sh`: `check_trusted_dir` docstring names `hull/setup/common.py:trusted()`.
- `README.md`: lead names the seven Hull products (where applicable); macOS
  and Windows wording replaces Podman Desktop with Homebrew `podman` and
  `podman.exe` on `PATH` with WSL; Windows-only `--hull-install` removed from
  macOS prerequisites; macOS CA wording states that `--hull-setup` imports
  macOS CAs into `hull`; machine prerequisites no longer ask for a running
  machine; `### Releases` explains the `v1.1.0` archive (`1.100.1`) vs. `main` (`1.101.0`) split, `build.ps1` parameter summary includes `-Arch`, `HULL_REFERENCE_DIR` documented, and `tests\build_ps1_tests.ps1` on both Windows test lines (with a `pwsh` note for Linux/macOS).
- `CHANGELOG.md`: two new `### Changed` and two new `### Fixed` bullets under `## [Unreleased]` (keeping the existing Rust `1.101.0` and three `### Fixed` bullets).
- `docs/validation.md`: this section, the `kit-ref-9` adoption section (noting
  `kit-ref-7` and `kit-ref-8`), `Release v1.1.0 (2026-12-21)` publication facts,
  closed follow-ups, and sections ordered newest first.

### Verification

| Check | Result |
| --- | --- |
| Unit suite (`unittest discover -s tests -v`) | `Ran 30 tests in 2.435s`, `OK`, temp dir empty. |
| `tests/build_ps1_tests.ps1` offline in `localhost/powershell:1.1.0` | Pass: `Summary: 11 passed, 0 failed`. |
| PSScriptAnalyzer 1.25.0 (`hull/tools/powershell.sh`) | Pass: exit 0, no findings. |
| `bash -n build.sh tests/smoke-*.sh` | Pass: exit 0; smoke scripts remain executable. |
| `package_kit.py --check-version`, `--check-tag v1.1.0`, dry run + `sha256sum -c` | Pass: `rust-toolchain 1.1.0`, `v1.1.0`, 9 files, both archives `OK`. |
| `legacy-names.py .`, `parity.py check block`, `update-check.py inventory` | Pass: exit 0; no legacy names; `block: aligned` and `claude: aligned`; empty "Inventory gaps" and "Copies that differ". |
| `git diff --check main` and scope check | Pass: exit 0; protected files untouched; `1.1.0` changelog notes unchanged. |
| `privacy.py staged` and `privacy.py check --ref HEAD` | Pass: exit 0 before and after committing. |
| Record privacy check | No workstation path, personal detail or model name. |

### Unavailable in this session

- **ShellCheck image:** the pinned ShellCheck 0.12.0 image is not cached
  locally and tests ran offline; `bash -n build.sh tests/smoke-*.sh` passed
  instead.
- **Windows PowerShell 5.1, recreated Podman Machine on macOS/Windows, and
  hosted CI on `x86_64`:** require a Windows/macOS host or a push.

### Follow-up

- Review and merge locally into `main` when ready; push only when the
  maintainer asks.

## kit-ref-9 adoption and hull rename (2026-12-30)

Maintenance update on branch `adopt-kit-ref-9-and-sync-hull-rename` (edit
commit `c20e69b`, merged into `main` as `734029c` on
2026-12-30). It follows the monorepo's rename from `hull-core` to `hull`.
Earlier shared-file updates were `kit-ref-7` (commit `4090b34`,
merged into `main` as `2c31ff6` on 2026-12-22) and `kit-ref-8`
(commit `44b8b38`, 2026-12-26).

### Changes

- `kit-ref-9` (`c20e69b`, `git show --stat`: 7 files, 64 insertions, 34 deletions: `.github/scripts/package_kit.py`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `AGENTS.md`, `README.md`, `tests/test_build_sh.py` and `tests/test_reference_copy.py`):
  propagated `kit-ref-9` (`hull` commit `ca79dca2`), synced the `AGENTS.md` family workspace block, updated the `README.md` link and sibling `hull` lookups, and made `tests/test_build_sh.py` assemble `hull-core` in temporary storage for the monorepo cross-validation tests.
- `kit-ref-8` (`44b8b38`, `git show --stat`: 2 files, 5 insertions,
  3 deletions): `.github/scripts/privacy.py` and `tests/test_reference_copy.py`.
- `kit-ref-7` (`4090b34`, `git show --stat`: 2 files, 10 insertions,
  4 deletions): `.github/scripts/privacy.py` and `tests/test_reference_copy.py`.

### Verification

This record holds no check results of these adoptions. The commit message of
`c20e69b` summarizes the checks that ran for `kit-ref-9`:

- `tests/test_reference_copy.py`: `Ran 2 tests`, OK (0 skips).
- Unit suite: `Ran 30 tests`, OK.
- `package_kit.py --check-version` and `git diff --check main`: exit 0.

### Follow-up

- `hull`'s shared memory records the eleven toolchain kits pushed at
  `kit-ref-9`. This record holds no hosted CI result for those pushes.

## Rust stable update (2026-12-27)

Maintenance update on branch `update-verified-pins-2026-12-27` from `main`
`b95b033`. The family update check of 2026-12-27 (check `16:20Z`, inventory
`hull-core/tools/update-inputs.json` SHA-256
`980adb87c0008c42f965d7397d7438fc14935b00a14c8b458783588b63798a77`) admitted
Rust `1.101.0`.

| Input | Current pin | Releases after the pin (publication time, source) | Excluded (condition, source read) | Decision | Pending (candidate at) |
| --- | --- | --- | --- | --- | --- |
| Rust stable (`rust-toolchain`) | `1.100.1` | `1.101.0` (2026-12-24T14:02Z, `static.rust-lang.org` `Last-Modified`; channel date 2026-12-24) | none; `RELEASES.md` read | admit `1.101.0` | none |

### Admission and stop gate

- **Artifacts (`rust-artifacts.log`):** all eight `1.101.0` archives match the
  design table, their published `.sha256` file and
  `channel-rust-stable.toml`; the eight archives are `rustc`, `cargo` and
  `rust-std` for `x86_64`/`aarch64` `gnu` and `musl` targets.
- **Stop gate (`gate-rust.log`, `gate.md`):** every recipe extraction path
  exists in the archives, `rust-lld` exists for both architectures, the
  `aarch64` archives extracted in recipe layout under `<native>/rust/`,
  `rustc --version` and `cargo --version` printed `1.101.0`, and the offline
  musl build of a new crate produced a binary printing `Hello, world!`. No
  Rust trigger fired; the revised gate in `gate.md` records all triggers.

### Edits

- `recipes/rust.x86_64.json` and `recipes/rust.aarch64.json`: version
  `1.101.0`, all URLs, SHA-256 values and extraction paths.
- `tests/test_build_sh.py` and `tests/build_ps1_tests.ps1`: version assertions
  and the eight checksums.
- `README.md`: the nine `1.101.0` version references; `v1.1.0` download links
  and `VERSION` (`1.1.0`) unchanged.
- `openspec/specs/rust-toolchain/spec.md` lines 5, 9, 10, 12, 16, 36, 40, 44
  and 93 edited in place from `1.100.1` to `1.101.0`.
- `CHANGELOG.md`: `[Unreleased]` `### Changed` entry naming Rust `1.101.0`
  (previously `1.100.1`) and `rust-1.101.0.json`.

### Checks

| Check | Result |
| --- | --- |
| `rust-unit-checks.log`: `python3 -I -B -m unittest discover -s tests -v` with `TMPDIR`, `HULL_TEST_TMPDIR` and `RUST_TOOLCHAIN_TEST_TMPDIR` on one private `0700` directory under `<scratch>`, and absolute `HULL_REFERENCE_DIR=<workspace>/hull-core` | Passed: `Ran 30 tests`, `OK`, 0 skips (`SandboxCrossValidationTests` included). |
| `rust-powershell-check.log`: `tests/build_ps1_tests.ps1` offline in `localhost/powershell:1.1.0` (`--network=none --pull=never --user 1000:1000`, read-only checkout, `/work` tmpfs) | Passed: `Summary: 11 passed, 0 failed`, exit 0. |
| `rust-powershell-check.log`: `bash ../hull-core/tools/powershell.sh .` | Passed, exit 0, no PSScriptAnalyzer finding. |
| `rust-unit-checks.log`: `bash -n build.sh` | Passed, exit 0. |
| `rust-unit-checks.log`: `./build.sh --arch x86_64 --recipe-dir <scratch>/rust-recipes-x86_64` and `--arch aarch64 --recipe-dir <scratch>/rust-recipes-aarch64`, with `cmp` against the recipes and mirror profile | Both passed; generated `rust-1.101.0.json` and `crates-io-mirror-1.json` are byte-identical to the tracked files. |
| `rust-unit-checks.log`: `package_kit.py --check-version`, `--check-tag v1.1.0`, `--report-smoke` | `--check-version` printed `rust-toolchain 1.1.0`; `--check-tag v1.1.0` printed `rust-toolchain v1.1.0`; `--report-smoke` exited 0 and noted the existing smoke record predates changed files (next release follow-up). |
| `rust-unit-checks.log`: `package_kit.py --output-dir <scratch>/dist-rust/` and `sha256sum -c SHA256SUMS` | Packaged `rust-toolchain-v1.1.0.tar.gz` and `rust-toolchain-v1.1.0.zip` (9 files); both checksums `OK`. |
| `rust-unit-checks.log`: `openspec validate --all --strict`, `legacy-names.py .`, `git diff --check main HEAD` | `openspec validate --all --strict`: `Totals: 1 passed, 0 failed (1 items)`, no errors or warnings; legacy-name scan exited 0; diff check exited 0. |
| Branch privacy check | `python3 -I .github/scripts/privacy.py check --ref refs/heads/update-verified-pins-2026-12-27` passed on the final branch commit. |

Committed on the branch: `890cdba72a463df30a0e80349557588a7c8bc363`
("Pin Rust 1.101.0") and the record commit.

**Unavailable in this session:** ShellCheck (pinned image absent);
`tests/smoke-rust.sh` in a live Hull session with `rust-1.101.0.json`
registered; `tests/build_ps1_tests.ps1` on Windows PowerShell 5.1.

**Follow-up after closure:** at the next `rust-toolchain` release, run
`tests/smoke-rust.sh` on `x86_64` and `aarch64` in a Hull session with
`rust-1.101.0.json` registered, ShellCheck with the pinned image, and
`tests/build_ps1_tests.ps1` on Windows PowerShell 5.1; check hosted CI after
the user pushes. The `README.md` trade-off stays: on `main` it names
`rust-1.101.0.json` while its `v1.1.0` download links still download the
`v1.1.0` archive, which installs `rust-1.100.1.json`; the packager requires
those links until `VERSION` moves, the `v1.1.0` archive carries its own
README, `build.sh` prints the installed file, and the next kit release closes
the gap.

## align-archive-kits-scripts-docs-and-specs (2026-12-27)

### Environment

- Linux `aarch64`, Python 3.11.2, OpenSpec 2.4.1.
- Unit tests ran in a fresh private `0700` directory under the workspace
  `.scratch/<topic>/`, given as `TMPDIR`, `HULL_TEST_TMPDIR` and
  `RUST_TOOLCHAIN_TEST_TMPDIR`, with `HULL_REFERENCE_DIR=<hull-core>`.
- PowerShell checks ran offline in `localhost/powershell:1.1.0`
  (`--network=none --pull=never --user 1000:1000`, read-only checkout,
  `/work` tmpfs): PowerShell 7.6.11, PSScriptAnalyzer 1.25.0.

### Verification

| Check | Result |
| --- | --- |
| Task 1.1 red: wrapper-list assertions | Python suite: `Ran 28 tests`, `FAILED (failures=1)` on `test_default_install_creates_0700_dir_and_separate_registration_hints` (missing `any sandbox wrapper (hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate)`); PowerShell: `Summary: 10 passed, 1 failed` with `registration hint does not name all seven Hull wrappers`. |
| Task 1.2 green: wrapper list in `build.sh` and `build.ps1` | Python suite: `Ran 28 tests`, `OK`; PowerShell: `Summary: 11 passed, 0 failed`; `grep -c 'hull-opal' build.sh build.ps1` reported 1 for each file; `git diff main -- build.sh build.ps1` changed only those two lines. |
| Task 2.1 red: README library and recovery tests | `Ran 30 tests`, `FAILED (failures=12)` in `test_readme_describes_libraries_and_podman_machine_recreation` (2 Operators, 6 Windows, 3 macOS checks and the obsolete-sentence check); `test_readme_names_the_minimum_hull_in_every_platform_section` passed. |
| Task 2.2 green: README library locations, recovery and CA commands | `Ran 30 tests`, `OK`; all 4 `ReadmeTests` passed; `grep -n 'its toolchain and mirror libraries are removed' README.md` found nothing. |
| Task 2.3: `CHANGELOG.md` `### Fixed` entries | `tests/test_release.py`: `Ran 1 test`, `OK`; `git diff main -- CHANGELOG.md` adds lines only between `## [Unreleased]` and `## [1.1.0]`; the `1.1.0` and earlier sections are unchanged. |
| Task 3.1: requirement-to-test coverage | Every named Python test and PowerShell case exists and passed (mapping below), checked against the full suite and offline PowerShell runs. |
| Task 4.1: `python3 -I -B -m unittest discover -s tests -v` | Passed: `Ran 30 tests in 1.734s`, `OK`, 0 skips, exit 0; the private temporary directory was empty afterwards. |
| Task 4.2: `tests/build_ps1_tests.ps1` offline and PSScriptAnalyzer 1.25.0 via hull-core `tools/powershell.sh` | Passed: `Summary: 11 passed, 0 failed`, exit 0; PSScriptAnalyzer exit 0 with no findings. |
| Task 4.3: `bash -n build.sh` and ShellCheck | `bash -n build.sh` exit 0; ShellCheck unavailable (recorded below). |
| Task 4.4: `package_kit.py` checks and dry run | `--check-version` printed `rust-toolchain 1.1.0`; `--check-tag v1.1.0` printed `rust-toolchain v1.1.0`; `--extract-notes 1.1.0` matched the unchanged `1.1.0` section; dry run printed `Packaged rust-toolchain-v1.1.0.tar.gz and rust-toolchain-v1.1.0.zip (9 files)` and `sha256sum -c SHA256SUMS` reported both `OK`. Dry-run digests (not release digests): tar `f3794b2301aeb6231286482ea88c0b64c82d55e007cbf9dc2ff47b950eb0e1f0`, zip `f8b612dbf8eb376a6f1b2392bea5fe5ee021a942e59cfffdd22dc70628f3bd4f`. |
| Task 4.5: `hull-core/tools/update-check.py inventory` | Passed: exit 0; `Inventory gaps` and `Copies that differ` empty; no gap or differing copy for `rust-toolchain`. |
| Task 4.6: text checks | `git diff --check main` exit 0; no CRLF or UTF-8 BOM in changed files; Markdown link, anchor and GFM table-cell check on `README.md`, `CHANGELOG.md`, `AGENTS.md` and `docs/validation.md`: `checked 4 files; problems 0`; no unescaped pipe in a table code span needed a fix. |
| Task 4.7: scope | `git diff --exit-code main -- VERSION recipes/ mirrors/ .github/ release.json release-smoke.json tests/smoke-*.sh` exit 0; `git diff main --stat` lists only `build.sh`, `build.ps1`, `README.md`, `CHANGELOG.md`, `docs/validation.md`, `tests/test_build_sh.py`, `tests/build_ps1_tests.ps1` and `openspec/changes/align-archive-kits-scripts-docs-and-specs/`; `CHANGELOG.md` `1.1.0` unchanged. |
| Task 4.8: OpenSpec validation and archive simulation | `openspec validate align-archive-kits-scripts-docs-and-specs --strict` reported the change valid (exit 0); pre-archive `openspec validate --all --strict` listed only the 2 pre-archive `>500`-character `spec/rust-toolchain` warnings and no errors (strict exit 1); on a scratch copy, `openspec archive align-archive-kits-scripts-docs-and-specs --yes` applied `+ 6 added, ~ 2 modified` and post-archive `openspec validate --all --strict` reported `Totals: 1 passed, 0 failed (1 items)` with 0 errors and 0 warnings. |
| Task 4.9: no workstation path, personal detail or AI model | Scan of added lines reported 0 findings. |
| Task 4.11: privacy checks | `python3 -I .github/scripts/privacy.py staged` exited 0 before each commit; `python3 -I .github/scripts/privacy.py check --ref refs/heads/align-archive-kits-scripts-docs-and-specs` exited 0 on implementation commit `2ca7b72d247bad7a602ae1f07a142ed859fcf81d` and on the final record commit. |

**Requirement-to-test mapping (task 3.1).**

- **A kit outside a subdirectory stops with relocation guidance:** Python
  tests `test_kit_in_home_without_tests_directory_is_refused` and
  `test_kit_cloned_in_home_uses_tests_as_register_dir`; PowerShell cases
  "Kit placed directly under home without tests directory is refused before
  writing" and "Kit cloned directly under home parent uses tests directory
  for registration".
- **Windows recipes are published read-only:** PowerShell case "Windows
  recipes are published read-only, also over a read-only recipe"; it checks
  the replacement here and the attribute only on Windows. The failed-rebuild
  and attribute cases have no automated test and move to the follow-up.
- **Operators install the kit from verified releases:** Python test
  `test_readme_installs_the_release_of_version`.
- **Registration hint names every Hull wrapper, README states the minimum
  Hull and README describes the libraries and Podman Machine recovery:** the
  tests of groups 1 and 2: `test_default_install_creates_0700_dir_and_separate_registration_hints`,
  `test_readme_describes_libraries_and_podman_machine_recreation` and
  `test_readme_names_the_minimum_hull_in_every_platform_section`.

### Unavailable in this session

- **ShellCheck (task 4.3):** the pinned ShellCheck image
  (`docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514`)
  is not in the session's engine (`podman image exists` exited 1); `bash -n
  build.sh` ran instead.
- **markdownlint (task 4.6):** markdownlint is not installed in this session;
  the relative-link, anchor and GFM table-cell check replaced it and reported
  no error.
- **Live Hull session smoke tests:** no live Hull session with a registered
  kit is available in this session; `recipes/` and `tests/smoke-*.sh` did not
  change.
- **Windows PowerShell 5.1, Windows-only read-only cases, and recreated
  Podman Machine on Windows and macOS:** these checks need a Windows host and
  those hosts; the Linux run covers the replacement path of the read-only
  case only.

### Follow-up

Done since this section was written: the change was archived (`ce4eedd`), merged locally into `main` (`b95b033`) on 2026-12-27, and pushed with `kit-ref-9` (see "kit-ref-9 adoption and hull rename"). The bullets below were open when this section was written.

- On Windows, run `tests\build_ps1_tests.ps1` with Windows PowerShell 5.1 and
  PowerShell 7. Check the read-only attribute after a first build and a
  rebuild, and that a failed replacement keeps the earlier recipe read-only.
- On Windows and on macOS, recreate the `hull` Podman Machine with the recipe
  and the mirror profile registered. Rerun `--hull-setup`, accept the restore
  prompt, and check that `--hull-toolchain list` and `--hull-mirror list` show
  them with no new `add`.
- ShellCheck with the pinned image, hosted CI, and the session smoke tests of
  the next kit release.

## Release v1.1.0 (2026-12-21)

Release candidate preparation on branch `prepare-v1.1.0` (edit commit
`b8ecac5`). The previous documentation update on `main` (`9ba5d053f9e1`)
passed hosted GitHub Actions `ci.yml` (`verify`, run `50848702661`, attempt 1).

### Changes

- Bumped `VERSION` from `1.0.0` to `1.1.0`, promoted `## [Unreleased]` in
  `CHANGELOG.md` to `## [1.1.0] - 2026-12-21` with pinned components, and
  updated `README.md` and `tests/build_ps1_tests.ps1` to `1.1.0`.
- Left `release-smoke.json` unchanged pending operator smoke runs on `x86_64`
  and `aarch64` against the merged candidate commit.

### Verification

Unit tests and metadata/packaging checks ran in a `Gemini Hydrogen` subagent
from a prepared script with its own scratch directory and log; every result
was verified directly against the log.

| Check | Result |
| --- | --- |
| `package_kit.py --check-version`, `--check-tag v1.1.0`, `--extract-notes 1.1.0`, `--report-smoke` | Pass (`rust-toolchain 1.1.0`, `v1.1.0`; `--report-smoke` notes `release-smoke.json` does not yet record `1.1.0`) |
| Reproducible packaging dry-run (`v1.1.0` x2 + `sha256sum -c` + `cmp SHA256SUMS`, 9 files) | Pass |
| Host unit tests (`test_build_sh` 25, `test_reference_copy` 2, `test_release` 1) | Pass: 28 tests, OK |
| PSScriptAnalyzer 1.25.0 (0 findings) and `tests/build_ps1_tests.ps1` (PowerShell 7.6.11 on Linux) | Pass: 11 passed, 0 failed |
| `openspec validate --all`, `legacy-names.py`, CRLF check, `git diff --check`, `privacy.py` | Pass |

### Publication

Facts of `hull`'s record "Kit release v1.1.0 (2026-12-21)" in `docs/validation/archive/hull-core.md` (on `kit-ref-6`, `cff7736`):

- **Candidate:** `b9246a116abe`, the commit that the operator smoke ran on.
- **Tagged commit:** `2320a00b17c9`, the merge of `release-smoke.json`, the only file changed after the candidate.
- **Smoke:** on 2026-12-21 the operator confirmed every required offline smoke test and optional mirror smoke test of the ten updated toolchains, this kit included, on `x86_64` (Windows 11 with WSL, Podman Machine) and `aarch64` (Apple Silicon macOS, Podman Machine) under Hull `v1.2.0`.
- **Hosted CI:** `ci.yml` on the tagged commit, run `50903639268` (`verify`, attempt 1).
- **Release:** `release.yml` run `50904503853` (attempt 1) published [v1.1.0](https://github.com/yarilc/rust-toolchain/releases/tag/v1.1.0) with 9 files.
- **Published assets:** the session checked the asset names, the tag, the release notes, the checksums and a byte-identical rebuild on 2026-12-21; the operator then verified the attestation signatures with `tools/verify-published-release.py --kit v1.1.0` for all ten kits.

### Follow-up

Done on 2026-12-21: the operator smoke runs, the `release-smoke.json` record, the push, hosted CI and the `v1.1.0` tag (see "Publication"). The bullets below were open when this section was written.

- Merged locally into `main`, awaiting push and hosted CI `verify` on the
  candidate commit.
- Operator smoke runs on `x86_64` and `aarch64` (`tests/smoke-rust.sh` under
  Hull `v1.2.0`), then record only `release-smoke.json`, push, verify CI, and
  tag `v1.1.0`.
## Kit documentation update (2026-12-21)

Maintenance update on branch `refresh-kit-docs` (edit commit `7522178`).
Updated `README.md` (Linux, macOS, and Windows prerequisite sections) and
`CHANGELOG.md` to name Hull `v1.2.0` as the published minimum Hull version
providing `/hull-cache` and `/hull-scratch` (`toolchain-kit-storage`). No
upstream pin or spec file changed.

### Environment

- Hull session on Linux `aarch64` (Debian 12 runtime image), Python 3.11.2,
  OpenSpec 2.3.0.
- PowerShell checks ran offline in `localhost/powershell:1.0.0` (PowerShell
  7.6.11 LTS, PSScriptAnalyzer 1.25.0).
- ShellCheck 0.12.0 ran offline via `hull-core/tools/shellcheck.sh`
  (`docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514`,
  `linux/amd64` under emulation).

### Pin status

From "Kit update check (2026-12-21)" at `2026-12-21T16:19Z` in `hull-core`
`docs/validation.md`:

- **Rust stable (`1.100.1`):** kept. `1.100.1` (`2026-11-27`) remains the
  latest stable release in `static.rust-lang.org/dist/channel-rust-stable.toml`.

### Verification

Unit tests ran in a `Gemini Hydrogen` subagent from a prepared script with its
own scratch directory and log; the report was verified directly against the
log.

| Check | Result |
| --- | --- |
| `python3 -B -m unittest discover -v -s tests -p 'test_*.py'` | Pass: 28 tests, OK |
| `hull-core/setup/toolchains.py validate_recipe` on `recipes/rust.{x86_64,aarch64}.json` | Pass |
| `hull-core/tools/shellcheck.sh` (ShellCheck 0.12.0, warning level) | Pass: 0 findings |
| PSScriptAnalyzer 1.25.0 (warning/error) on `build.ps1` and `tests/build_ps1_tests.ps1` | Pass: 0 findings |
| `tests/build_ps1_tests.ps1` (PowerShell 7.6.11 on Linux) | Pass: 11 passed, 0 failed |
| `openspec validate --all` | Pass: 1 passed, 0 failed (only pre-existing >500-char requirement warnings unchanged from `main`) |
| Reproducible packaging dry-run (`package_kit.py` twice + `sha256sum -c` + `cmp SHA256SUMS`), `--check-version`, `--check-tag` | Pass |
| `legacy-names.py`, CRLF check, `git diff --cached --check`, `privacy.py identity`, `privacy.py staged` | Pass |

### Unavailable in this session

- **Windows PowerShell 5.1 and host `--hull-toolchain add` / offline & mirror smokes:**
  no Windows host or host wrapper CLI in the session.

### Follow-up

Done since this section was written: the update shipped in `v1.1.0` (see "Release v1.1.0"). The bullets below were open when this section was written.

- Merged locally into `main`, awaiting push by the user and confirmation of
  hosted CI `verify` on the pushed commit.
- Candidate `v1.1.0` packaging and operator smokes on `x86_64` and `aarch64`
  (covering `move-kit-caches-to-hull-cache` under Hull `v1.2.0`) when the user
  starts the next kit release.
