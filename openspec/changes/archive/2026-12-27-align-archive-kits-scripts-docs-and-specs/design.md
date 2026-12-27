# Design

## Context

The state at `main` `886ed12`:

- `build.sh` line 25 sets `WRAPPERS='hull-core, hull-amber, hull-jade, hull-slate, hull-quartz or hull-cobalt'`, and `build.ps1` line 50 sets `$Wrappers` to the same text. Both print it in "Register the toolchain... with any sandbox wrapper (...)". `README.md` line 18 lists seven wrappers, `hull-opal` included. No test reads the printed list: the README tests check `README.md` only.
- `README.md`:
  - line 18 says that every wrapper shares one host toolchain library (`~/.local/share/hull-toolchains`) and one host mirror library (`~/.local/share/hull-mirrors`). That holds on native Linux and standalone WSL2 only.
  - Lines 160 (Windows) and 196 (macOS) say: "If you recreate the Podman Machine, its toolchain and mirror libraries are removed: rerun `--hull-install` / `--hull-setup`, then register `rust` and (optionally) `crates-io` again" and "...: rerun `--hull-install` / `--hull-setup`, then register `rust` and (optionally) `crates-io` again".
  - Line 114 (Windows prerequisites) ends with "(behind a TLS-intercepting proxy, enable host CA trust in `--hull-setup` and run `podman machine stop`, `podman machine set --import-native-ca`, `podman machine start` once)".
- hull-core `docs/windows.md` ("Library locations & recovery", "Lost machine recovery") and `docs/macos.md` ("Host persistence"):
  - mirror profiles live on the host in `%USERPROFILE%\.config\hull\shared\mirrors\` or `~/.config/hull/shared/mirrors/`, and survive the machine;
  - normalized recipe snapshots live in `...\shared\toolchains\` or `.../shared/toolchains/`;
  - after `--hull-setup` recreates the machine, it offers to restore the missing toolchains, and `hull-core --hull-toolchain restore` does the same at any time;
  - on Windows, enabling host CA trust in `--hull-install` / `--hull-setup` configures `--import-native-ca` on the `hull` machine.
- hull-core `docs/mirrors.md` line 12 gives the native Linux mirror library as `${XDG_DATA_HOME:-~/.local/share}/hull-mirrors`, and `docs/toolchains.md` line 6 the toolchain library as `${XDG_DATA_HOME:-~/.local/share}/hull-toolchains`.
- `openspec validate --all --strict` fails on two requirements of `openspec/specs/rust-toolchain/spec.md` over 500 characters. The spec also differs from hull-core:
  - "Document operator workflows across host platforms" asks for "the Hull release it needs ... without naming a `hull-ref-N` tag" and for smoke tests, while hull-core `toolchain-kit-storage` "Kits state the minimum Hull" now asks for the published release, which the README names (`v1.2.0`), and `toolchain-releases` "Operators install kits from verified releases" keeps smoke tests and host unit tests in the maintainer section.
  - It has no requirement for the installation from verified releases (`toolchain-releases`), the relocation refusal ("A kit outside a subdirectory stops with relocation guidance"), the read-only Windows recipe (`toolchain-kit-windows-recipes`) or the wrapper list.
- The scripts and tests already implement and check the relocation refusal (`test_kit_in_home_without_tests_directory_is_refused`, the PowerShell case "Kit placed directly under home without tests directory is refused before writing") and the read-only publication (`Write-AtomicFile ... -ReadOnly`, the PowerShell case "Windows recipes are published read-only, also over a read-only recipe", whose attribute checks run on Windows only). `test_readme_installs_the_release_of_version` checks the release installation and keeps `git clone`, `git pull`, `tests/` and `unittest` out of the operator sections.

## Goals / Non-Goals

**Goals:**

- Both build scripts name the seven wrappers in the order of `README.md`, and both test suites fail when one is missing.
- The README describes the libraries and the recovery after a recreated Podman Machine as hull-core does, and names the `hull` machine in its Windows commands.
- Every requirement of the kit spec is at most 500 characters, and `openspec validate --all --strict` passes after archive with 0 errors and 0 warnings.
- The spec states what the README, scripts and tests already do, as hull-core's kit specs require.

**Non-Goals:**

- Changing `VERSION`, `## [1.1.0]` or earlier changelog sections, `recipes/`, `mirrors/`, the `.github/` reference copies, `release.json`, `release-smoke.json` or `tests/smoke-*.sh`, or anything in the scripts beyond the wrapper list.
- A kit release.
- Automated tests for the Windows-only read-only cases on a Linux host: `Write-AtomicFile` sets the attribute only when the path separator is `\`.

## Decisions

### D1. The wrapper list in both scripts and both suites

`build.sh` and `build.ps1` set the list to `hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate`, the order of `README.md` line 18 and of `bbrelay-toolchain`. The scripts print it unchanged.

`tests/test_build_sh.py` gains a module constant after `MAINTAINERS`:

```python
# The Hull wrappers that the registration hint of both build scripts names.
WRAPPERS = 'hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate'
```

`test_default_install_creates_0700_dir_and_separate_registration_hints` asserts `self.assertIn(f'any sandbox wrapper ({WRAPPERS})', result.stdout)` right after its exit code check.

`tests/build_ps1_tests.ps1` gains, after `$buildScript`:

```powershell
# The Hull wrappers that the registration hint names, as in build.sh and README.md.
$expectedWrappers = 'hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate'
```

The case "Default install writes exact recipe and mirror files and separate commands" asserts `$r.Stdout.Contains('any sandbox wrapper (' + $expectedWrappers + ')')`, with the message "registration hint does not name all seven Hull wrappers".

A full-string check fails on a missing, extra or reordered wrapper, and both scripts print the same text after "any sandbox wrapper (", so one string serves both suites. Alternative: check each name separately. Rejected, because it would not catch the order that the spec states.

### D2. Library locations in the README

Line 18 becomes:

```markdown
Every sandbox wrapper (`hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz`, or `hull-slate`) shares one toolchain library and one mirror library. On native Linux and standalone WSL2, both are on the host, in `~/.local/share/hull-toolchains` and `~/.local/share/hull-mirrors`. Through the Windows or macOS Podman Machine, the extracted toolchains are inside the machine, while mirror profiles and recipe snapshots stay on the host, under `%USERPROFILE%\.config\hull\shared\` on Windows and `~/.config/hull/shared/` on macOS.
```

It keeps the seven names, which the README tests of three kits assert (`hull-opal`), and both Linux paths.

### D3. Recovery after a recreated Podman Machine

Line 160 (Windows) becomes:

```markdown
If you recreate the Podman Machine, the extracted toolchains inside it are removed, but your mirror profiles stay on the host in `%USERPROFILE%\.config\hull\shared\mirrors\` and your recipe snapshots in `%USERPROFILE%\.config\hull\shared\toolchains\`. Rerun `--hull-setup` and accept its prompt to restore the saved toolchains, or run `hull-core --hull-toolchain restore`; you do not add the recipe or the mirror profile again.
```

Line 196 (macOS) becomes:

```markdown
If you recreate the Podman Machine, the extracted toolchains inside it are removed, but your mirror profiles stay on the Mac in `~/.config/hull/shared/mirrors/` and your recipe snapshots in `~/.config/hull/shared/toolchains/`. Rerun `--hull-setup` and accept its prompt to restore the saved toolchains, or run `hull-core --hull-toolchain restore`; you do not add the recipe or the mirror profile again.
```

Both follow hull-core `docs/windows.md` lines 21 and 165-167 and `docs/macos.md` lines 27, 39 and 41. The macOS note names `--hull-setup` only, because `--hull-install` is the Windows entry's command. The `/hull-cache` sentence of "Using ... inside a sandbox session", "(on Windows and macOS, until the Podman Machine is recreated)", stays: guest caches do not survive the machine.

### D4. The Windows host CA commands name the `hull` machine

Line 114 ends with:

```markdown
(behind a TLS-intercepting proxy, enable host CA trust in `--hull-install` / `--hull-setup`, which imports the Windows CAs into the `hull` machine with Podman 6.0+, or run `podman machine stop hull`, `podman machine set hull --import-native-ca` and `podman machine start hull` once while no sandbox session is running).
```

Enabling host CA trust in setup is the primary route: setup configures `--import-native-ca` on `hull` and records the choice in `machine.json` (hull-core `docs/windows.md`, "Trusting a Host CA on Windows"). The manual commands stay as the brief asks, now with the machine name. "while no sandbox session is running" follows hull-core: stopping the machine ends its sessions.

### D5. README tests

`ReadmeTests` gains two tests before `test_readme_installs_the_release_of_version`. Both read the operator part of the README, before "Maintainers: working from a clone".

- `test_readme_describes_libraries_and_podman_machine_recreation` slices a section from its heading to the next `### ` or `## ` heading.
  - The `## Operators` introduction must name `~/.local/share/hull-toolchains`, `~/.local/share/hull-mirrors`, "standalone WSL2", `%USERPROFILE%\.config\hull\shared\` and `~/.config/hull/shared/`.
  - The Windows section must name the `mirrors` and `toolchains` host directories, `hull-core --hull-toolchain restore`, and `podman machine stop hull`, `podman machine set hull --import-native-ca` and `podman machine start hull`.
  - The macOS section must name `~/.config/hull/shared/mirrors/`, `~/.config/hull/shared/toolchains/` and `hull-core --hull-toolchain restore`.
  - The whole README must not contain "its toolchain and mirror libraries are removed", and must not match `podman machine (?:stop|start|set)(?! hull\b)`.
- `test_readme_names_the_minimum_hull_in_every_platform_section` checks the Linux and WSL2, Windows and macOS sections for "**a Hull release at `v1.2.0` or later**", `HULL_CACHE_DIR=/hull-cache`, `HULL_SCRATCH_DIR=/hull-scratch` and `echo "$HULL_CACHE_DIR $HULL_SCRATCH_DIR"`. It passes on `main` already and guards "README states the minimum Hull".

`tests/test_build_sh.py` imports `re` for the first test.

### D6. Spec deltas

Requirement texts after this change, in characters:

| Modified requirement | Before | After |
| --- | --- | --- |
| "Document operator workflows across host platforms" | 603 | 447 |
| "Verify Rust offline and Cargo mirror in a session" | 567 | 466 |

| Added requirement | Length |
| --- | --- |
| "Registration hint names every Hull wrapper" | 252 |
| "A kit outside a subdirectory stops with relocation guidance" | 413 |
| "Windows recipes are published read-only" | 407 |
| "Operators install the kit from verified releases" | 467 |
| "README states the minimum Hull" | 289 |
| "README describes the libraries and Podman Machine recovery" | 479 |

Each MODIFIED block keeps every scenario heading of the main spec.

- "Document operator workflows across host platforms" (603 characters) keeps the platforms, the build scripts, the registration and the kit's own usage topics. The minimum Hull moves to the added "README states the minimum Hull", and names `v1.2.0`, the published Hull release that the README already names, as hull-core `toolchain-kit-storage` asks once that release exists. The smoke tests move to the added "Operators install the kit from verified releases", which keeps them in the maintainer section. Scenario changes: the Linux scenario checks the installation with `--hull-toolchain verify rust` and `--hull-mirror verify crates-io` instead of the session smoke tests, and the macOS scenario says that the `--hull-setup` restore prompt or `hull-core --hull-toolchain restore` restores `rust` while the `crates-io` profile stays registered, instead of re-registering both.
- "Verify Rust offline and Cargo mirror in a session" keeps both scripts, the session check of the two directories and all four scenarios. The details of each check stay in the scenarios.

The added requirements follow hull-core's wording, for this kit: `toolchain-releases` "Operators install kits from verified releases" and "A kit outside a subdirectory stops with relocation guidance", and `toolchain-kit-windows-recipes` "Windows recipes are published read-only" for the `rust` recipe. The mirror profile is written without the attribute, as today. "Registration hint names every Hull wrapper" states D1. "README describes the libraries and Podman Machine recovery" states D2-D4.

Reviewed, with no change: the recipe, mirror profile, installation and registration requirements match the scripts and tests. `toolchain-kit-storage` "Smoke tests refuse an older Hull" is already the scenario "Smoke test in a session of an older Hull".

Before the archive, `openspec validate --all --strict` still reports the main spec's two warnings, because the main spec changes only at archive. The archive simulation (S5) is the check that the result has 0 errors and 0 warnings.

### D7. Changelog and validation record

Under `## [Unreleased]` in `CHANGELOG.md`:

```markdown
### Fixed

- The registration hint of `build.sh` and `build.ps1` names every Hull
  wrapper, `hull-opal` included, in the order of `README.md`.
- `README.md` says where the toolchain and mirror libraries live on each
  platform. Recreating the Windows or macOS Podman Machine keeps mirror
  profiles and recipe snapshots on the host: accept the restore prompt of
  `--hull-setup`, or run `hull-core --hull-toolchain restore`, instead of
  registering the recipe and the mirror profile again.
- The Windows host CA commands in `README.md` name the dedicated `hull`
  Podman Machine.
```

`docs/validation.md` gets a section `## align-archive-kits-scripts-docs-and-specs (<date>)` right after `# Validation record`. Like the earlier records, it has `### Environment`, `### Verification` (one row per check of tasks group 4), `### Unavailable in this session` (each check with its reason) and `### Follow-up`. It names no workstation path or AI model.

### D8. Check environment

- **Temporary directory:** a new private `0700` directory under the workspace's `.scratch/<topic>/`, given as `TMPDIR`, `HULL_TEST_TMPDIR` and `RUST_TOOLCHAIN_TEST_TMPDIR`, and removed afterwards. In the planning session, `/tmp` was `noexec`, which breaks the stubs and fake toolchains of `tests/test_build_sh.py`. On `/hull-scratch`, `shutil.copy2` of workspace files failed with `EACCES` from `os.setxattr`.
- **Reference:** `tests/test_build_sh.py` also reads `HULL_REFERENCE_DIR` for its hull-core container validation test; pass it as an absolute path. The suite runs in the live checkout on the change branch, beside `hull-core`.
- **PowerShell:** `tests/build_ps1_tests.ps1` runs in `localhost/powershell:1.1.0` with `--network=none --pull=never --user 1000:1000`, the checkout mounted read-only at its own path, and `HULL_TEST_TMPDIR=/work` on a `/work` tmpfs (`rw,exec,mode=1777`). PSScriptAnalyzer runs through `HULL_POWERSHELL_IMAGE=localhost/powershell:1.1.0 bash ../hull-core/tools/powershell.sh .`.
- **Unavailable:**
  - the pinned ShellCheck image `docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514` is not in the session's engine, and `bash -n build.sh` runs instead;
  - markdownlint is not installed, and the link, anchor and GFM table check replaces it;
  - no live Hull session can run the smoke tests, and neither the recipes nor the smoke scripts change;
  - Windows PowerShell 5.1, the Windows-only read-only cases, and a recreated Podman Machine on Windows and macOS need those hosts.

## Spikes

The spikes ran in disposable clones of `main` at `886ed12` in the workspace scratch, with `hull-core` linked beside them. The host was Linux `aarch64` with Python 3.11.2. The suites ran with `python3 -I -B -m unittest discover -s tests -v`, with the environment of D8.

The trees:

- `base` is `main` unchanged;
- `red` adds only the tests of D1 and D5;
- `spike` applies D1-D5 and the changelog entries of D7.

- **S1. Does `main` pass?** `base`: `Ran 28 tests`, `OK`, 0 skips. PowerShell: `Summary: 11 passed, 0 failed`.
- **S2. Do the new tests fail on `main`?** `red`: `Ran 30 tests`, `FAILED (failures=13)`. The failures are `test_default_install_creates_0700_dir_and_separate_registration_hints` (the wrapper list), and `test_readme_describes_libraries_and_podman_machine_recreation` with 12 failures:
  - 2 host directories of the introduction;
  - 6 checks of the Windows section;
  - 3 checks of the macOS section;
  - the removed sentence.

  `test_readme_names_the_minimum_hull_in_every_platform_section` passes. PowerShell: `Summary: 10 passed, 1 failed`, the case "Default install writes exact recipe and mirror files and separate commands" with "registration hint does not name all seven Hull wrappers".
- **S3. Do the planned edits pass?** `spike`: `Ran 30 tests`, `OK`, 0 skips, and no file left in the temporary directory. PowerShell: `Summary: 11 passed, 0 failed`. PSScriptAnalyzer 1.25.0: no findings, exit 0.
- **S4. Do the release tools accept the edited tree?**
  - `package_kit.py --check-version` printed `rust-toolchain 1.1.0`, and `--check-tag v1.1.0` printed `rust-toolchain v1.1.0`.
  - `--extract-notes 1.1.0` printed the unchanged `1.1.0` section.
  - `--tag v1.1.0 --output-dir <private>` printed `Packaged rust-toolchain-v1.1.0.tar.gz and rust-toolchain-v1.1.0.zip (9 files)`, and `sha256sum -c SHA256SUMS` reported both `OK`.
  - `bash -n build.sh` and `git diff --check` exited 0, with no CRLF or BOM in the edited files.
  - On the live checkouts, `python3 -I ../hull-core/tools/update-check.py inventory` exited 0, with no inventory gap or differing copy for this kit.
- **S5. Does the spec pass after archive?** `openspec validate align-archive-kits-scripts-docs-and-specs --strict`: valid, no issues. `openspec archive align-archive-kits-scripts-docs-and-specs --yes` on a copy of `openspec/` applied `+ 6, ~ 2`, and `openspec validate --all --strict` then passed with 0 errors and 0 warnings: 12 requirements, none over 500 characters.
- **S6. Does the Markdown pass?** The relative link, anchor and GFM table cell check of `README.md`, `CHANGELOG.md`, `AGENTS.md` and `docs/validation.md` reported no error on `base` and on `spike`. No pre-existing unescaped `|` in a table code span needs a fix.

## Risks / Trade-offs

- [A Windows operator runs the manual `podman machine set hull --import-native-ca` instead of setup] → `machine.json` keeps setup's choice, and a recreated machine gets that choice. The README names setup first.
- [README tests check exact phrases] → They pin the facts that hull-core documents, and a later wording change updates the test in the same commit, as for the existing README tests.
- [Five repositories carry the same change] → Each change validates, archives and merges on its own. The texts are the same apart from each kit's names, so the verifier can compare them.

## Open Questions

- None blocks this change.
- The macOS prerequisites also ask for "a configured macOS sandbox wrapper (`--hull-install` / `--hull-setup`)", although `--hull-install` is the Windows entry's command (hull-core `docs/macos.md` names only `--hull-setup`). The brief limits the README fixes to the recreation notes, the library locations and the Windows machine name, so this change leaves that line. A later change can drop `--hull-install` from it; nothing in this plan depends on it.
