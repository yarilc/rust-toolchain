# Tasks

Work on the branch `align-archive-kits-scripts-docs-and-specs` from `main` `886ed12`, in the live checkout beside `hull-core`. Every suite run uses the environment of design D8:

- a new private `0700` directory under the workspace's `.scratch/<topic>/`, given as `TMPDIR`, `HULL_TEST_TMPDIR` and `RUST_TOOLCHAIN_TEST_TMPDIR`;
- `HULL_REFERENCE_DIR` set to the absolute path of `hull-core`;
- `python3 -I -B -m unittest discover -s tests -v`.

Remove the directory once the results are recorded. Do not change `VERSION`, `## [1.1.0]` or earlier sections of `CHANGELOG.md`, `recipes/`, `mirrors/`, `.github/`, `release.json`, `release-smoke.json` or `tests/smoke-*.sh`. Run `python3 -I .github/scripts/privacy.py staged` before each commit.

## 1. Wrapper list in both build scripts

- [ ] 1.1 Red: add the `WRAPPERS` constant and the assertion of design D1 to `test_default_install_creates_0700_dir_and_separate_registration_hints` in `tests/test_build_sh.py`, and `$expectedWrappers` with its assertion to the case "Default install writes exact recipe and mirror files and separate commands" in `tests/build_ps1_tests.ps1`. Verify that the Python test fails on the missing list, and that the PowerShell run reports `Summary: 10 passed, 1 failed` with "registration hint does not name all seven Hull wrappers", as in spike S2.
- [ ] 1.2 Green: set `WRAPPERS` in `build.sh` (line 25) and `$Wrappers` in `build.ps1` (line 50) to `hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate`. Verify that both tests pass, and that `grep -c 'hull-opal' build.sh build.ps1` reports 1 for each file. `git diff main -- build.sh build.ps1` must change those two lines only.

## 2. README: libraries, machine recovery and Windows CA commands

- [ ] 2.1 Red: add `import re`, `test_readme_describes_libraries_and_podman_machine_recreation` and `test_readme_names_the_minimum_hull_in_every_platform_section` of design D5 to `ReadmeTests`. Verify that the first fails with the 12 failures of spike S2, and that the second passes.
- [ ] 2.2 Green: replace README line 18 (design D2), the Windows prerequisite ending of line 114 (design D4), and the recreation notes of lines 160 and 196 (design D3) with the texts of the design. Verify that every test of `ReadmeTests` passes, including the existing ones, and that `grep -n 'its toolchain and mirror libraries are removed' README.md` finds nothing.
- [ ] 2.3 Add the `### Fixed` section of design D7 under `## [Unreleased]` in `CHANGELOG.md`. Verify that `tests/test_release.py` passes, and that `git diff main -- CHANGELOG.md` adds lines between `## [Unreleased]` and `## [1.1.0]` only.

## 3. Behavior that the spec now states

- [ ] 3.1 Check that existing tests cover each added requirement, and record the mapping in the record of task 4.10:
  - "A kit outside a subdirectory stops with relocation guidance": `test_kit_in_home_without_tests_directory_is_refused` and `test_kit_cloned_in_home_uses_tests_as_register_dir`, and the PowerShell cases "Kit placed directly under home without tests directory is refused before writing" and "Kit cloned directly under home parent uses tests directory for registration".
  - "Windows recipes are published read-only": the PowerShell case "Windows recipes are published read-only, also over a read-only recipe". It checks the replacement here, and the attribute only on Windows. The failed-rebuild and attribute cases have no automated test: they move to the follow-up.
  - "Operators install the kit from verified releases": `test_readme_installs_the_release_of_version`.
  - "Registration hint names every Hull wrapper", "README states the minimum Hull" and "README describes the libraries and Podman Machine recovery": the tests of groups 1 and 2.

  Verify that every named test exists and passes.

## 4. Integration checks and validation record

- [ ] 4.1 Run the full suite. Verify `Ran 30 tests`, `OK`, 0 skips, and an empty temporary directory, as in spike S3.
- [ ] 4.2 Run `tests/build_ps1_tests.ps1` offline in `localhost/powershell:1.1.0` as design D8 describes, and PSScriptAnalyzer 1.25.0 through hull-core `tools/powershell.sh`. Verify `Summary: 11 passed, 0 failed` and no findings.
- [ ] 4.3 Run `bash -n build.sh`. Run the pinned ShellCheck through hull-core `tools/shellcheck.sh` if `podman image exists` finds its image; otherwise record it as unavailable, with that reason.
- [ ] 4.4 Run `.github/scripts/package_kit.py`:
  - `--check-version`, which must print `rust-toolchain 1.1.0`;
  - `--check-tag v1.1.0`, which must print `rust-toolchain v1.1.0`;
  - `--extract-notes 1.1.0`, which must print the unchanged `1.1.0` section;
  - `--tag v1.1.0 --output-dir <private>`, which must print `Packaged rust-toolchain-v1.1.0.tar.gz and rust-toolchain-v1.1.0.zip (9 files)`, followed by `sha256sum -c SHA256SUMS`.

  Verify both archives `OK`. The dry-run digests differ from the published assets, because the README and the changelog changed.
- [ ] 4.5 Run `python3 -I ../hull-core/tools/update-check.py inventory`. Verify exit 0 and no inventory gap or differing copy for this kit.
- [ ] 4.6 Check the text files:
  - `git diff --check main`;
  - no CRLF and no UTF-8 BOM in the changed files;
  - the relative links, anchors and GFM table cell counts of `README.md`, `CHANGELOG.md`, `AGENTS.md` and `docs/validation.md`.

  Escape any unescaped `|` inside a table code span as `\|`; spike S6 found none. Verify that the check reports no error.
- [ ] 4.7 Verify the scope: `git diff --exit-code main -- VERSION recipes/ mirrors/ .github/ release.json release-smoke.json tests/smoke-*.sh` exits 0, and `git diff main --stat` lists only `build.sh`, `build.ps1`, `README.md`, `CHANGELOG.md`, `docs/validation.md`, `tests/test_build_sh.py`, `tests/build_ps1_tests.ps1` and the change directory.
- [ ] 4.8 Run `openspec validate align-archive-kits-scripts-docs-and-specs --strict`, which must report the change valid with no issue. Run `openspec validate --all --strict`, which must report only the main spec's two pre-archive warnings of design D6. Archive a copy of `openspec/` in the scratch with `openspec archive align-archive-kits-scripts-docs-and-specs --yes`, and verify that `openspec validate --all --strict` then reports 0 errors and 0 warnings, as in spike S5.
- [ ] 4.9 Check that no changed file names a workstation path, a personal detail or an AI model.
- [ ] 4.10 Add the record of design D7 to `docs/validation.md`:
  - the environment: Linux `aarch64` with Python 3.11.2, OpenSpec 2.4.1, the temporary directory of design D8, `localhost/powershell:1.1.0` offline (PowerShell 7.6.11, PSScriptAnalyzer 1.25.0), and `HULL_REFERENCE_DIR=<hull-core>`;
  - one row per check of tasks 1.1-4.9, with the mapping of task 3.1;
  - the unavailable checks of design D8, with their reasons.

  Verify the record with the check of task 4.6.
- [ ] 4.11 Commit, then run `python3 -I .github/scripts/privacy.py check --ref refs/heads/align-archive-kits-scripts-docs-and-specs` on the final commit. Verify that it passes, and record the result in the row for it. If recording it needs a new commit, run the check again on that commit.

## Workflow follow-up

- The verifier checks the branch against these artifacts. The archiver syncs the `rust-toolchain` spec, archives the change, checks `openspec validate --all --strict` for 0 errors and 0 warnings, and merges into `main` with `--no-ff`. Nobody pushes until the maintainer asks.

## Follow-up after closure

- On Windows, run `tests\build_ps1_tests.ps1` with Windows PowerShell 5.1 and PowerShell 7. Check the read-only attribute after a first build and a rebuild, and that a failed replacement keeps the earlier recipe read-only.
- On Windows and on macOS, recreate the `hull` Podman Machine with the recipe and the mirror profile registered. Rerun `--hull-setup`, accept the restore prompt, and check that `--hull-toolchain list` and `--hull-mirror list` show them with no new `add`.
- ShellCheck with the pinned image, hosted CI, and the session smoke tests of the next kit release.
