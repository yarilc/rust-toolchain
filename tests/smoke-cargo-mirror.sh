#!/usr/bin/env bash
# Mirror-mode smoke test for crates.io dependency resolution and musl
# compilation inside a sandbox session configured with mirror or provider
# networking.
#
# Usage (inside a sandbox session):
#   bash tests/smoke-cargo-mirror.sh [crate@version]
#
# Default crate:
#   cfg-if@1.0.0
set -Eeuo pipefail

fail() {
    printf 'rust-toolchain mirror smoke test: %s\n' "$*" >&2
    exit 1
}

crate_spec=${1:-cfg-if@1.0.0}
IFS='@' read -r crate_name crate_version extra <<< "$crate_spec"
if [[ -z "$crate_name" || -z "$crate_version" || -n "${extra:-}" ]] \
        || [[ ! "$crate_name" =~ ^[A-Za-z][A-Za-z0-9_-]*$ ]] \
        || [[ ! "$crate_version" =~ ^[A-Za-z0-9._+-]+$ ]]; then
    fail "Crate specification must be crate@version (got: $crate_spec)."
fi

work=''
cleanup() {
    local status=$?
    if [[ -n "$work" && -e "$work" ]]; then
        chmod -R u+w -- "$work" 2>/dev/null || true
        rm -rf -- "$work"
    fi
    if (( status == 0 )); then
        printf 'Cargo mirror smoke test passed (%s).\n' "$crate_spec"
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# The recipe keeps CARGO_HOME in /hull-cache, which Hull sessions provide, with
# /hull-scratch, from the release that added them.
if [[ "${HULL_CACHE_DIR:-}" != /hull-cache || "${HULL_SCRATCH_DIR:-}" != /hull-scratch ]]; then
    fail 'requires a Hull release whose sessions set HULL_CACHE_DIR=/hull-cache and HULL_SCRATCH_DIR=/hull-scratch; see the README prerequisites'
fi

toolchains_root=${HULL_TOOLCHAINS_MOUNT:-/toolchains}
rust_env=$toolchains_root/rust/env.sh

if [[ ! -r "$rust_env" ]]; then
    fail "rust toolchain is unavailable ($rust_env not found). Register rust-<version>.json on the host (see README.md)."
fi

# shellcheck source=/dev/null
. "$rust_env"

command -v cargo >/dev/null 2>&1 || fail "cargo is not on PATH after sourcing $rust_env."

cargo_config=${HULL_CARGO_CONFIG:-/opt/hull-egress/client/cargo.toml}
if [[ ! -r "$cargo_config" ]]; then
    fail "Cargo mirror config is missing or unreadable: $cargo_config. Start a mirror or provider session with an active crates.io mirror profile (see README.md)."
fi
grep -q 'replace-with = "hull-mirror"' "$cargo_config" \
    || fail "$cargo_config does not replace crates-io with hull-mirror."
grep -q 'registry = "sparse+http://127\.0\.0\.1:18081/mirror/' "$cargo_config" \
    || fail "$cargo_config does not point at the local sandbox sparse mirror."

# A fresh CARGO_HOME (below), so that crates already in the persistent /hull-cache
# registry cannot satisfy the fetch without the mirror.
work=$(mktemp -d "$PWD/.cargo-mirror-smoke.XXXXXX") || fail "Could not create a temporary directory in $PWD."
mkdir -p -- "$work/cargo-home" "$work/app/src"

cat > "$work/app/Cargo.toml" <<EOF
[package]
name = "cargo-mirror-smoke"
version = "0.1.0"
edition = "2021"

[dependencies]
${crate_name} = "${crate_version}"
EOF

cat > "$work/app/src/main.rs" <<'EOF'
fn main() {
    println!("cargo-mirror-smoke-ok");
}
EOF

if ! (cd -- "$work/app" && CARGO_HOME="$work/cargo-home" cargo --config "$cargo_config" fetch); then
    fail "cargo fetch failed resolving $crate_spec through $cargo_config."
fi

grep -Fq "name = \"$crate_name\"" "$work/app/Cargo.lock" \
    || fail "Cargo.lock does not record fetched crate $crate_name."

if ! (cd -- "$work/app" && CARGO_HOME="$work/cargo-home" cargo --config "$cargo_config" build --offline --quiet); then
    fail "cargo build --offline failed after fetching $crate_spec."
fi

default_target='x86_64-unknown-linux-musl'
case "$(uname -m)" in
    aarch64|arm64) default_target='aarch64-unknown-linux-musl' ;;
esac
target=${CARGO_BUILD_TARGET:-$default_target}
bin="$work/app/target/$target/debug/cargo-mirror-smoke"
[[ -x "$bin" ]] || fail "Expected compiled musl binary at $bin."
run_out=$("$bin") || fail "Compiled musl binary failed to execute."
[[ "$run_out" == 'cargo-mirror-smoke-ok' ]] || fail "Unexpected binary output: $run_out"
