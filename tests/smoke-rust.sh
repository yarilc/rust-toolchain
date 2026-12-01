#!/usr/bin/env bash
# Offline smoke test for the Rust sandbox toolchain inside a sandbox session.
#
# Run inside an offline sandbox session from a writable workspace directory:
#   bash tests/smoke-rust.sh
set -Eeuo pipefail

fail() {
    printf 'rust-toolchain smoke test: %s\n' "$*" >&2
    exit 1
}

work=''
cleanup() {
    local status=$?
    if [[ -n "$work" && -e "$work" ]]; then
        chmod -R u+w -- "$work" 2>/dev/null || true
        rm -rf -- "$work"
    fi
    if (( status == 0 )); then
        printf 'Rust offline smoke test passed (rust %s).\n' \
            "${expected_version:-unknown}"
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

project_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
toolchains_root=${SANDBOX_TOOLCHAINS_MOUNT:-/toolchains}
rust_env=$toolchains_root/rust/env.sh

if [[ ! -r "$rust_env" ]]; then
    fail "rust toolchain is unavailable ($rust_env not found). Register rust-<version>.json with --container-toolchain add on the host (see README.md)."
fi

arch_raw=$(uname -m)
case "$arch_raw" in
    x86_64|amd64) arch='x86_64' ;;
    aarch64|arm64) arch='aarch64' ;;
    *) arch='x86_64' ;;
esac

recipe=$project_root/recipes/rust.$arch.json
[[ -f "$recipe" ]] || recipe=$project_root/recipes/rust.x86_64.json
[[ -f "$recipe" ]] || fail "Could not find kit recipe file under $project_root/recipes."

expected_version=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["version"])' "$recipe") \
    || fail "Could not read expected Rust version from $recipe."

# shellcheck source=/dev/null
. "$rust_env"

for cmd in rustc cargo rust-lld; do
    command -v "$cmd" >/dev/null 2>&1 || fail "$cmd is not on PATH after sourcing $rust_env."
done

[[ "${CARGO_HOME:-}" == '/tmp/cargo' ]] \
    || fail "Expected CARGO_HOME=/tmp/cargo, got: ${CARGO_HOME:-<unset>}"
[[ "${CARGO_BUILD_TARGET:-}" == 'x86_64-unknown-linux-musl' ]] \
    || fail "Expected CARGO_BUILD_TARGET=x86_64-unknown-linux-musl, got: ${CARGO_BUILD_TARGET:-<unset>}"
[[ "${CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER:-}" == 'rust-lld' ]] \
    || fail "Expected CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld, got: ${CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER:-<unset>}"

rustc_out=$(rustc --version 2>&1) || fail "rustc --version failed."
case "$rustc_out" in
    *"rustc $expected_version"*) ;;
    *) fail "Expected rustc $expected_version from $recipe, got: $rustc_out" ;;
esac

cargo_out=$(cargo --version 2>&1) || fail "cargo --version failed."
case "$cargo_out" in
    *"cargo $expected_version"*) ;;
    *) fail "Expected cargo $expected_version from $recipe, got: $cargo_out" ;;
esac

work=$(mktemp -d "$PWD/.rust-smoke.XXXXXX") || fail "Could not create a temporary directory in $PWD."
cargo new --vcs none --quiet "$work/hello" || fail "cargo new failed offline."

(cd -- "$work/hello" && cargo build --offline --quiet) || fail "cargo build --offline failed."

bin="$work/hello/target/$CARGO_BUILD_TARGET/debug/hello"
[[ -x "$bin" ]] || fail "Expected compiled musl binary at $bin."
run_out=$("$bin") || fail "Compiled musl binary failed to execute."
[[ "$run_out" == 'Hello, world!' ]] || fail "Unexpected binary output: $run_out"
