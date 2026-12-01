"""Host unit tests for rust-toolchain recipe, mirror profile, and build.sh."""

import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILD_SH = ROOT / 'build.sh'
RUST_RECIPE = ROOT / 'recipes/rust.x86_64.json'
MIRROR_PROFILE = ROOT / 'mirrors/crates-io.json'


def path_is_trusted(path):
    """Return True when path and every existing ancestor satisfy sandbox trusted()."""
    uid = os.getuid()
    resolved = path.resolve(strict=False)
    for candidate in (path, *path.parents, resolved, *resolved.parents):
        if not os.path.lexists(candidate):
            continue
        info = os.stat(candidate)
        if info.st_uid not in (0, uid) or (info.st_mode & 0o022):
            return False
    return True


def trusted_temp_root():
    """Find a writable directory with trusted ancestors, or return None."""
    candidates = []
    for var in ('RUST_TOOLCHAIN_TEST_TMPDIR', 'SANDBOX_TEST_TMPDIR'):
        value = os.environ.get(var, '').strip()
        if value:
            candidates.append(Path(value))
    home = Path.home()
    candidates.extend([home / '.cache', home, Path(tempfile.gettempdir())])
    for candidate in candidates:
        try:
            candidate.mkdir(mode=0o700, parents=True, exist_ok=True)
        except OSError:
            continue
        if candidate.is_dir() and os.access(candidate, os.W_OK | os.X_OK) and path_is_trusted(candidate):
            return candidate
    return None


def find_sandbox_container():
    """Locate sibling sandbox-container checkout for real cross-validation, if present."""
    override = os.environ.get('SANDBOX_CONTAINER_DIR', '').strip()
    candidates = [Path(override)] if override else []
    candidates.append(ROOT.parent / 'sandbox-container')
    for candidate in candidates:
        if (candidate / 'setup/toolchains.py').is_file() and (candidate / 'setup/mirrors.py').is_file():
            return candidate
    return None


class RecipeAndMirrorTests(unittest.TestCase):
    def test_rust_recipe_is_pinned_schema_2_with_five_sources(self):
        recipe = json.loads(RUST_RECIPE.read_text(encoding='utf-8'))
        self.assertEqual(recipe['schema'], 2)
        self.assertEqual(recipe['name'], 'rust')
        self.assertEqual(recipe['version'], '1.100.0')
        self.assertIs(recipe['default'], True)
        self.assertEqual(recipe['path'], ['bin', 'lib/rustlib/x86_64-unknown-linux-gnu/bin'])
        self.assertEqual(recipe['env'], {
            'CARGO_HOME': {'value': '/tmp/cargo'},
            'CARGO_BUILD_TARGET': {'value': 'x86_64-unknown-linux-musl'},
            'CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER': {'value': 'rust-lld'},
        })
        self.assertEqual(recipe['registries'], ['crates-io'])
        self.assertEqual(recipe['check'], ['cargo', '--version'])
        self.assertEqual(len(recipe['sources']), 5)
        unique_archives = {(s['url'], s['sha256']) for s in recipe['sources']}
        self.assertEqual(unique_archives, {
            (
                'https://static.rust-lang.org/dist/rustc-1.100.0-x86_64-unknown-linux-gnu.tar.xz',
                'f1d0b1dec81dab6f523cd098507763487b0d4bd7fd2c87582f154128719be03b',
            ),
            (
                'https://static.rust-lang.org/dist/cargo-1.100.0-x86_64-unknown-linux-gnu.tar.xz',
                '7e29ce07d7c6e92d1826870575ba27d57fff6cb3e754aa57d99099cb88fab35d',
            ),
            (
                'https://static.rust-lang.org/dist/rust-std-1.100.0-x86_64-unknown-linux-gnu.tar.xz',
                '4591b6486594ded52ecd6135db95bf9355bbd3ca7a380888b141528bbcf9a5d4',
            ),
            (
                'https://static.rust-lang.org/dist/rust-std-1.100.0-x86_64-unknown-linux-musl.tar.xz',
                '9d5211bc7b40195f9700a6f9133831832a32f50d0e2a2c0ae8af801e7656de5c',
            ),
        })
        self.assertTrue(all(0 < len(note) <= 300 for note in recipe['notes']))
        self.assertTrue(any('rust-lld' in note and 'musl' in note for note in recipe['notes']))
        self.assertTrue(any('--container-mirror add <file>' in note for note in recipe['notes']))

    def test_crates_io_mirror_profile_is_reviewed_public_schema_1(self):
        profile = json.loads(MIRROR_PROFILE.read_text(encoding='utf-8'))
        self.assertEqual(profile, {
            'schema': 1,
            'name': 'crates-io',
            'revision': '1',
            'default': False,
            'upstreams': [{
                'id': 'crates',
                'ecosystem': 'cargo',
                'base_url': 'https://index.crates.io/',
                'artifact_bases': [{
                    'base_url': 'https://static.crates.io/crates/',
                }],
            }],
        })

    def test_repo_text_files_use_lf_and_no_bom(self):
        patterns = ('.gitignore', '.gitattributes', 'build.sh', 'build.ps1', 'README.md',
                    'recipes/*.json', 'mirrors/*.json', 'tests/*.py', 'tests/*.sh', 'tests/*.ps1')
        checked = 0
        for pattern in patterns:
            for path in sorted(ROOT.glob(pattern)):
                if not path.is_file():
                    continue
                checked += 1
                raw = path.read_bytes()
                self.assertNotIn(b'\r', raw, f'CRLF found in {path.relative_to(ROOT)}')
                self.assertFalse(raw.startswith(b'\xef\xbb\xbf'), f'UTF-8 BOM found in {path.relative_to(ROOT)}')
        self.assertGreaterEqual(checked, 5)


class BuildShTests(unittest.TestCase):
    def setUp(self):
        self.trusted_root = trusted_temp_root()
        if self.trusted_root is not None:
            self.tmp = tempfile.TemporaryDirectory(prefix='rust-tc-test-', dir=str(self.trusted_root))
            self.addCleanup(self.tmp.cleanup)
            self.work = Path(self.tmp.name)
            os.chmod(self.work, 0o700)
        else:
            self.work = None

    def require_trusted_work(self):
        if self.work is None:
            self.skipTest('No private trusted temp root found; set RUST_TOOLCHAIN_TEST_TMPDIR to a 0700 directory')
        return self.work

    def run_build(self, *args, script=BUILD_SH, env=None, cwd=None):
        run_env = dict(os.environ) if env is None else dict(env)
        return subprocess.run(
            ['bash', str(script), *args],
            cwd=str(cwd or script.parent),
            env=run_env,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def base_env(self, home):
        return {
            'PATH': os.environ.get('PATH', '/usr/bin:/bin'),
            'HOME': str(home),
        }

    def test_help_exits_zero(self):
        result = self.run_build('--help')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--arch', result.stdout)
        self.assertIn('--mirror-name', result.stdout)
        self.assertIn('--mirror-default', result.stdout)

    def test_default_install_creates_0700_dir_and_separate_registration_hints(self):
        work = self.require_trusted_work()
        home = work / 'home'
        home.mkdir(mode=0o700)
        result = self.run_build('--arch', 'x86_64', env=self.base_env(home))
        self.assertEqual(result.returncode, 0, result.stderr)

        out_dir = home / '.config/rust-toolchain'
        recipe_out = out_dir / 'rust-1.100.0.json'
        mirror_out = out_dir / 'crates-io-mirror-1.json'
        self.assertTrue(out_dir.is_dir())
        self.assertEqual(stat.S_IMODE(out_dir.stat().st_mode), 0o700)
        self.assertEqual(recipe_out.read_bytes(), RUST_RECIPE.read_bytes())
        self.assertEqual(mirror_out.read_bytes(), MIRROR_PROFILE.read_bytes())
        self.assertEqual(
            sorted(p.name for p in out_dir.iterdir()),
            ['crates-io-mirror-1.json', 'rust-1.100.0.json'],
        )
        tc_idx = result.stdout.find('--container-toolchain add ' + str(recipe_out))
        mirror_idx = result.stdout.find('--container-mirror add ' + str(mirror_out))
        self.assertGreater(tc_idx, -1)
        self.assertGreater(mirror_idx, tc_idx)
        self.assertIn('sandbox-container --container-mirror verify crates-io', result.stdout)

    def test_xdg_config_home_arch_normalization_and_special_chars(self):
        work = self.require_trusted_work()
        home = work / 'home'
        xdg = work / 'xdg'
        home.mkdir(mode=0o700)
        xdg.mkdir(mode=0o700)
        env = self.base_env(home)
        env['XDG_CONFIG_HOME'] = str(xdg)
        result = self.run_build('--arch', 'amd64', env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((xdg / 'rust-toolchain/rust-1.100.0.json').is_file())
        self.assertTrue((xdg / 'rust-toolchain/crates-io-mirror-1.json').is_file())

        spaced = work / "operator's rust dir"
        result = self.run_build('--arch', 'x64', '--recipe-dir', str(spaced), env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("operator'\"'\"'s rust dir/rust-1.100.0.json", result.stdout)
        self.assertIn("operator'\"'\"'s rust dir/crates-io-mirror-1.json", result.stdout)

    def test_atomic_reinstall_replaces_both_files(self):
        work = self.require_trusted_work()
        out_dir = work / 'out'
        out_dir.mkdir(mode=0o700)
        for name in ('rust-1.100.0.json', 'crates-io-mirror-1.json'):
            (out_dir / name).write_text('{"stale": true}\n', encoding='utf-8')
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(out_dir), env=self.base_env(work))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((out_dir / 'rust-1.100.0.json').read_bytes(), RUST_RECIPE.read_bytes())
        self.assertEqual((out_dir / 'crates-io-mirror-1.json').read_bytes(), MIRROR_PROFILE.read_bytes())
        self.assertEqual(len(list(out_dir.iterdir())), 2)

    def test_unsupported_architecture_fails_without_writing(self):
        work = self.require_trusted_work()
        out_dir = work / 'arch-out'
        for bad_arch in ('aarch64', 'arm64', 'riscv64'):
            with self.subTest(arch=bad_arch):
                result = self.run_build('--arch', bad_arch, '--recipe-dir', str(out_dir), env=self.base_env(work))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('x86_64', result.stderr)
                self.assertFalse(out_dir.exists())

    def test_refuses_root_user(self):
        work = self.require_trusted_work()
        fake_bin = work / 'fake-bin'
        fake_bin.mkdir(mode=0o700)
        fake_id = fake_bin / 'id'
        fake_id.write_text('#!/bin/sh\necho 0\n', encoding='utf-8')
        os.chmod(fake_id, 0o755)
        out_dir = work / 'root-out'
        env = self.base_env(work)
        env['PATH'] = f"{fake_bin}:{env['PATH']}"
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(out_dir), env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('root', result.stderr.lower())
        self.assertFalse(out_dir.exists())

    def test_refuses_recipe_dir_inside_kit(self):
        for target in (ROOT, ROOT / 'nested-recipes'):
            with self.subTest(target=target):
                result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(target))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('inside the kit', result.stderr)

    def test_refuses_untrusted_ancestor_and_symlink_recipe_dir(self):
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', '/tmp/rust-toolchain-untrusted-test')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unsafe directory permissions', result.stderr)

        work = self.require_trusted_work()
        gw = work / 'gw-parent'
        gw.mkdir(mode=0o700)
        os.chmod(gw, 0o775)
        target = gw / 'out'
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(target), env=self.base_env(work))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('chmod 700', result.stderr)
        self.assertFalse(target.exists())

        real_dir = work / 'real-out'
        real_dir.mkdir(mode=0o700)
        link_dir = work / 'link-out'
        link_dir.symlink_to(real_dir)
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(link_dir), env=self.base_env(work))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('symlink', result.stderr)

    def test_kit_cloned_in_home_uses_tests_as_register_dir(self):
        work = self.require_trusted_work()
        home = work / 'home'
        home.mkdir(mode=0o700)
        kit_copy = home / 'rust-toolchain'
        (kit_copy / 'recipes').mkdir(parents=True)
        (kit_copy / 'mirrors').mkdir(parents=True)
        (kit_copy / 'tests').mkdir(parents=True)
        shutil.copy2(BUILD_SH, kit_copy / 'build.sh')
        shutil.copy2(RUST_RECIPE, kit_copy / 'recipes/rust.x86_64.json')
        shutil.copy2(MIRROR_PROFILE, kit_copy / 'mirrors/crates-io.json')
        result = self.run_build('--arch', 'x86_64', script=kit_copy / 'build.sh', env=self.base_env(home))
        self.assertEqual(result.returncode, 0, result.stderr)
        expected_cd = f'cd {kit_copy / "tests"} && '
        self.assertIn(expected_cd + 'sandbox-container --container-toolchain add', result.stdout)
        self.assertIn(expected_cd + 'sandbox-container --container-mirror add', result.stdout)

    def test_custom_mirror_name_default_preserves_artifact_bases_and_no_register_hint(self):
        work = self.require_trusted_work()
        out_dir = work / 'custom-mirror'
        result = self.run_build(
            '--arch', 'x86_64',
            '--recipe-dir', str(out_dir),
            '--mirror-name', 'corporate-crates',
            '--mirror-default',
            '--no-register-hint',
            env=self.base_env(work),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        mirror_out = out_dir / 'corporate-crates-mirror-1.json'
        raw = mirror_out.read_bytes()
        self.assertNotIn(b'\r', raw)
        self.assertFalse(raw.startswith(b'\xef\xbb\xbf'))
        data = json.loads(raw.decode('utf-8'))
        self.assertEqual(data['name'], 'corporate-crates')
        self.assertIs(data['default'], True)
        self.assertEqual(data['upstreams'], [{
            'id': 'crates',
            'ecosystem': 'cargo',
            'base_url': 'https://index.crates.io/',
            'artifact_bases': [{'base_url': 'https://static.crates.io/crates/'}],
        }])
        self.assertNotIn('--container-toolchain add', result.stdout)
        self.assertNotIn('--container-mirror add', result.stdout)

    def test_rejects_invalid_mirror_name_without_writing(self):
        work = self.require_trusted_work()
        out_dir = work / 'bad-mirror'
        for bad in ('BadName', '', '../escape', 'my crates'):
            with self.subTest(bad=bad):
                result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(out_dir),
                                        '--mirror-name', bad, env=self.base_env(work))
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(out_dir.exists())


class SandboxCrossValidationTests(unittest.TestCase):
    def test_installed_files_pass_sandbox_container_validation(self):
        sandbox_root = find_sandbox_container()
        if sandbox_root is None:
            self.skipTest('Sibling sandbox-container checkout not found; set SANDBOX_CONTAINER_DIR to cross-validate')
        trusted_root = trusted_temp_root()
        if trusted_root is None:
            self.skipTest('No private trusted temp root found; set RUST_TOOLCHAIN_TEST_TMPDIR to a 0700 directory')

        with tempfile.TemporaryDirectory(prefix='rust-tc-xval-', dir=str(trusted_root)) as raw_tmp:
            work = Path(raw_tmp)
            os.chmod(work, 0o700)
            home = work / 'home'
            home.mkdir(mode=0o700)
            xdg_data = work / 'xdg-data'
            xdg_data.mkdir(mode=0o700)

            kit_copy = home / 'rust-toolchain'
            (kit_copy / 'recipes').mkdir(parents=True)
            (kit_copy / 'mirrors').mkdir(parents=True)
            (kit_copy / 'tests').mkdir(parents=True)
            shutil.copy2(BUILD_SH, kit_copy / 'build.sh')
            shutil.copy2(RUST_RECIPE, kit_copy / 'recipes/rust.x86_64.json')
            shutil.copy2(MIRROR_PROFILE, kit_copy / 'mirrors/crates-io.json')

            env = {
                'PATH': os.environ.get('PATH', '/usr/bin:/bin'),
                'HOME': str(home),
                'XDG_DATA_HOME': str(xdg_data),
            }
            res = subprocess.run(
                ['bash', str(kit_copy / 'build.sh'), '--arch', 'x86_64'],
                cwd=str(kit_copy),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(res.returncode, 0, res.stderr)

            custom_res = subprocess.run(
                ['bash', str(kit_copy / 'build.sh'), '--arch', 'x86_64',
                 '--mirror-name', 'corporate-crates', '--mirror-default', '--no-register-hint'],
                cwd=str(kit_copy),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(custom_res.returncode, 0, custom_res.stderr)

            out_dir = home / '.config/rust-toolchain'
            recipe_out = out_dir / 'rust-1.100.0.json'
            mirror_out = out_dir / 'crates-io-mirror-1.json'
            custom_mirror_out = out_dir / 'corporate-crates-mirror-1.json'

            checker = """
import os, sys
from pathlib import Path

sandbox = Path(sys.argv[1])
recipe_path = Path(sys.argv[2])
mirror_path = Path(sys.argv[3])
custom_mirror_path = Path(sys.argv[4])
client_dir = Path(sys.argv[5])

sys.path.insert(0, str(sandbox / 'setup'))
sys.path.insert(0, str(sandbox / 'network'))

import toolchains
import mirrors
import mirror_settings

toolchains.check_recipe_location(recipe_path, os.environ)
recipe = toolchains.load_recipe(recipe_path)
assert recipe['name'] == 'rust' and recipe['default'] is True and len(recipe['sources']) == 5

assert mirrors.main(['add', str(mirror_path)], env=os.environ) == 0
assert mirrors.main(['add', str(custom_mirror_path)], env=os.environ) == 0

lib = mirrors.library_path(os.environ)
installed = mirrors.installed_profiles(lib)
assert set(installed) == {'crates-io', 'corporate-crates'}, installed
assert installed['crates-io']['default'] is False
assert installed['corporate-crates']['default'] is True

cargo_env = mirror_settings.settings(client_dir, {'crates-io': installed['crates-io']})
assert cargo_env == {}, cargo_env
cargo_toml = (client_dir / 'cargo.toml').read_text(encoding='utf-8')
assert 'replace-with = "sandbox-mirror"' in cargo_toml
assert 'registry = "sparse+http://127.0.0.1:18081/mirror/crates-io/crates/"' in cargo_toml
"""
            xval = subprocess.run(
                [sys.executable, '-I', '-c', checker,
                 str(sandbox_root), str(recipe_out), str(mirror_out),
                 str(custom_mirror_out), str(work / 'client')],
                cwd=str(kit_copy / 'tests'),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(xval.returncode, 0, xval.stdout + '\n' + xval.stderr)


class SmokeScriptTests(unittest.TestCase):
    def setUp(self):
        root = trusted_temp_root()
        self.tmp = tempfile.TemporaryDirectory(prefix='rust-tc-smoke-', dir=str(root) if root is not None else None)
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)

    def make_fake_toolchain(self):
        tc_root = self.work / 'toolchains'
        rust_bin = tc_root / 'rust/bin'
        lld_bin = tc_root / 'rust/lib/rustlib/x86_64-unknown-linux-gnu/bin'
        rust_bin.mkdir(parents=True)
        lld_bin.mkdir(parents=True)

        fake_rustc = rust_bin / 'rustc'
        fake_rustc.write_text(
            '#!/usr/bin/env bash\n'
            'if [ "${1:-}" = "--version" ]; then echo "rustc 1.100.0 (test)"; exit 0; fi\n'
            'exit 1\n',
            encoding='utf-8',
        )
        os.chmod(fake_rustc, 0o755)

        fake_lld = lld_bin / 'rust-lld'
        fake_lld.write_text('#!/usr/bin/env bash\nexit 0\n', encoding='utf-8')
        os.chmod(fake_lld, 0o755)

        fake_cargo = rust_bin / 'cargo'
        fake_cargo.write_text(
            '#!/usr/bin/env bash\n'
            'set -euo pipefail\n'
            'if [ "${1:-}" = "--version" ]; then echo "cargo 1.100.0 (test)"; exit 0; fi\n'
            'cfg=""\n'
            'if [ "${1:-}" = "--config" ]; then cfg=$2; shift 2; fi\n'
            'cmd=${1:-}\n'
            'shift || true\n'
            'case "$cmd" in\n'
            '  new)\n'
            '    dir=""\n'
            '    for arg in "$@"; do dir=$arg; done\n'
            '    mkdir -p "$dir/src"\n'
            '    printf \'[package]\\nname = "hello"\\n\' > "$dir/Cargo.toml"\n'
            '    printf \'fn main() { println!("Hello, world!"); }\\n\' > "$dir/src/main.rs"\n'
            '    exit 0\n'
            '    ;;\n'
            '  fetch)\n'
            '    [ -n "$cfg" ] && [ -r "$cfg" ] || exit 1\n'
            '    dep=$(awk -F"[ =]+" \'/^\\[dependencies\\]/{in_d=1; next} in_d && NF {print $1; exit}\' Cargo.toml)\n'
            '    [ -n "$dep" ] || exit 1\n'
            '    printf \'[[package]]\\nname = "%s"\\n\' "$dep" > Cargo.lock\n'
            '    exit 0\n'
            '    ;;\n'
            '  build)\n'
            '    target=${CARGO_BUILD_TARGET:-x86_64-unknown-linux-musl}\n'
            '    pkg=$(awk -F\'"\' \'/^name = / {print $2; exit}\' Cargo.toml)\n'
            '    out="target/$target/debug/$pkg"\n'
            '    mkdir -p "$(dirname "$out")"\n'
            '    if [ "$pkg" = "hello" ]; then\n'
            '      printf \'#!/bin/sh\\necho "Hello, world!"\\n\' > "$out"\n'
            '    else\n'
            '      printf \'#!/bin/sh\\necho "cargo-mirror-smoke-ok"\\n\' > "$out"\n'
            '    fi\n'
            '    chmod 0755 "$out"\n'
            '    exit 0\n'
            '    ;;\n'
            'esac\n'
            'exit 1\n',
            encoding='utf-8',
        )
        os.chmod(fake_cargo, 0o755)

        (tc_root / 'rust/env.sh').write_text(
            "export CARGO_HOME='/tmp/cargo'\n"
            "export CARGO_BUILD_TARGET='x86_64-unknown-linux-musl'\n"
            "export CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER='rust-lld'\n"
            f"export PATH='{rust_bin}:{lld_bin}':\"$PATH\"\n",
            encoding='utf-8',
        )
        return tc_root

    def test_smoke_rust_reports_missing_toolchain_with_no_leftovers(self):
        workspace = self.work / 'ws-missing'
        workspace.mkdir()
        env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'SANDBOX_TOOLCHAINS_MOUNT': str(self.work / 'missing')}
        result = subprocess.run(['bash', str(ROOT / 'tests/smoke-rust.sh')], cwd=str(workspace),
                                env=env, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('rust', result.stderr)
        self.assertIn('README.md', result.stderr)
        self.assertEqual(list(workspace.iterdir()), [])

    def test_smoke_rust_passes_with_fake_toolchain_and_cleans_up(self):
        tc_root = self.make_fake_toolchain()
        workspace = self.work / 'ws-ok'
        workspace.mkdir()
        env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'SANDBOX_TOOLCHAINS_MOUNT': str(tc_root)}
        result = subprocess.run(['bash', str(ROOT / 'tests/smoke-rust.sh')], cwd=str(workspace),
                                env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Rust offline smoke test passed (rust 1.100.0).', result.stdout)
        self.assertEqual(list(workspace.iterdir()), [])

    def test_smoke_cargo_mirror_checks_config_and_cleans_up(self):
        tc_root = self.make_fake_toolchain()
        workspace = self.work / 'ws-mirror'
        workspace.mkdir()
        cargo_cfg = self.work / 'cargo.toml'
        cargo_cfg.write_text(
            '[source.crates-io]\n'
            'replace-with = "sandbox-mirror"\n'
            '[source.sandbox-mirror]\n'
            'registry = "sparse+http://127.0.0.1:18081/mirror/crates-io/crates/"\n',
            encoding='utf-8',
        )
        base = {
            'PATH': os.environ.get('PATH', '/usr/bin:/bin'),
            'SANDBOX_TOOLCHAINS_MOUNT': str(tc_root),
        }

        missing_cfg = subprocess.run(
            ['bash', str(ROOT / 'tests/smoke-cargo-mirror.sh')], cwd=str(workspace),
            env={**base, 'SANDBOX_CARGO_CONFIG': str(self.work / 'absent.toml')},
            capture_output=True, text=True, timeout=30,
        )
        self.assertNotEqual(missing_cfg.returncode, 0)
        self.assertIn('absent.toml', missing_cfg.stderr)

        bad_spec = subprocess.run(
            ['bash', str(ROOT / 'tests/smoke-cargo-mirror.sh'), 'invalid-spec'], cwd=str(workspace),
            env={**base, 'SANDBOX_CARGO_CONFIG': str(cargo_cfg)},
            capture_output=True, text=True, timeout=30,
        )
        self.assertNotEqual(bad_spec.returncode, 0)
        self.assertIn('crate@version', bad_spec.stderr)

        ok = subprocess.run(
            ['bash', str(ROOT / 'tests/smoke-cargo-mirror.sh')], cwd=str(workspace),
            env={**base, 'SANDBOX_CARGO_CONFIG': str(cargo_cfg)},
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn('Cargo mirror smoke test passed (cfg-if@1.0.0).', ok.stdout)
        self.assertEqual(list(workspace.iterdir()), [])


class ReadmeTests(unittest.TestCase):
    def test_readme_covers_platforms_musl_cargo_mirror_and_smoke_tests(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        for expected in (
            'Linux and WSL2',
            'Windows (Podman Machine)',
            'macOS (Apple Silicon Podman Machine)',
            'recipes/rust.x86_64.json',
            'mirrors/crates-io.json',
            'aarch64',
            './build.sh',
            '.\\build.ps1',
            '--arch',
            '--recipe-dir',
            '--mirror-name',
            '--mirror-default',
            '--no-register-hint',
            '--container-toolchain add',
            '--container-toolchain remove rust',
            '--container-mirror add',
            '--container-mirror verify crates-io',
            '--container-mirror remove crates-io',
            '/toolchains/rust/env.sh',
            'x86_64-unknown-linux-musl',
            'rust-lld',
            'build.rs',
            'procedural macros',
            'CARGO_HOME=/tmp/cargo',
            '/opt/sandbox-egress/client/cargo.toml',
            'cargo --config /opt/sandbox-egress/client/cargo.toml',
            'static.rust-lang.org',
            'host CA trust',
            'tests/smoke-rust.sh',
            'tests/smoke-cargo-mirror.sh',
            'tests\\build_ps1_tests.ps1',
            'RUST_TOOLCHAIN_TEST_TMPDIR',
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertNotIn('cd ~ &&', text)
        self.assertNotIn('cd "$HOME" &&', text)


if __name__ == '__main__':
    unittest.main()
