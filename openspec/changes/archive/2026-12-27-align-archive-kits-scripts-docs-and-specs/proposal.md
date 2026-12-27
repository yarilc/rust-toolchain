# Proposal

## Why

The registration hint of `build.sh` and `build.ps1` names six Hull wrappers and omits `hull-opal`, which `README.md` lists with the other six. The README says that recreating the Windows or macOS Podman Machine removes the toolchain and mirror libraries and asks for a new registration, while hull-core keeps mirror profiles and recipe snapshots on the host and restores toolchains through `--hull-setup` or `--hull-toolchain restore`. Its Windows host CA commands omit the `hull` machine name. `openspec validate --all --strict` fails on two requirements over 500 characters, and the spec has drifted from hull-core: it states no minimum Hull release, puts smoke tests in the operator workflows, and omits the release installation, the relocation refusal, the read-only Windows recipe and the wrapper list.

## What Changes

- `build.sh` and `build.ps1` name all seven wrappers, `hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate`, and both test suites check the printed list.
- `README.md` gives the libraries' locations on each platform. Its Windows and macOS sections say that a recreated Podman Machine keeps mirror profiles and recipe snapshots on the host, so the `--hull-setup` restore prompt or `hull-core --hull-toolchain restore` replaces a new registration. Its Windows host CA commands name the `hull` machine. Two new README tests check these texts and the minimum Hull of each platform section.
- The `rust-toolchain` spec stays under 500 characters per requirement, names Hull `v1.2.0`, keeps smoke tests and host unit tests in the maintainer section, and states the release installation, the relocation refusal, the read-only Windows recipe and the wrapper list.
- `CHANGELOG.md` gets `### Fixed` entries under `## [Unreleased]`, and `docs/validation.md` gets a record.
- `VERSION`, the `## [1.1.0]` and earlier changelog sections, `recipes/`, `mirrors/`, the `.github/` reference copies, `release.json`, `release-smoke.json` and `tests/smoke-*.sh` do not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `rust-toolchain`:
  - adds "Registration hint names every Hull wrapper", "A kit outside a subdirectory stops with relocation guidance" and "Windows recipes are published read-only";
  - adds "Operators install the kit from verified releases", "README states the minimum Hull" and "README describes the libraries and Podman Machine recovery";
  - modifies "Document operator workflows across host platforms", "Verify Rust offline and Cargo mirror in a session", each under 500 characters with its scenarios kept.

## Impact

- Scripts: the wrapper list of `build.sh` (line 25) and `build.ps1` (line 50). Nothing else in either script changes.
- Tests: `tests/test_build_sh.py` and `tests/build_ps1_tests.ps1`. No test is removed or weakened.
- Docs: `README.md`, `CHANGELOG.md`, `docs/validation.md`, and `openspec/specs/rust-toolchain/spec.md` at archive.
- The same change, with the same name, plans the same fixes in `go-toolchain`, `jvm-toolchain`, `node-toolchain`, `python-toolchain` and `rust-toolchain`. Each repository's change stands alone.
