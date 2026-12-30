"""Host unit tests for rust-toolchain recipe, mirror profile, and build.sh."""

import atexit
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
KIT = 'rust-toolchain'
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
# The variables of a Hull session that provides the guest cache and scratch.
SESSION = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'),
           'HULL_CACHE_DIR': '/hull-cache', 'HULL_SCRATCH_DIR': '/hull-scratch'}
MAINTAINERS = '\n## Maintainers: working from a clone\n'
# The Hull wrappers that the registration hint of both build scripts names.
WRAPPERS = 'hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate'
BUILD_SH = ROOT / 'build.sh'
RUST_RECIPE = ROOT / 'recipes/rust.x86_64.json'
RUST_ARM64_RECIPE = ROOT / 'recipes/rust.aarch64.json'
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
    for var in ('RUST_TOOLCHAIN_TEST_TMPDIR', 'HULL_TEST_TMPDIR'):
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


_ASSEMBLED_REFERENCES = {}


def _resolve_reference_tree(checkout):
    """Return an assembled hull-core tree when checkout is the hull monorepo."""
    if (checkout / 'agent' / 'profile.json').is_file():
        return checkout
    if not (
        (checkout / 'tools' / 'assemble.py').is_file()
        and (checkout / 'products' / 'hull-core' / 'agent' / 'profile.json').is_file()
    ):
        return checkout
    key = str(checkout.resolve())
    cached = _ASSEMBLED_REFERENCES.get(key)
    if cached is not None and (cached / 'agent' / 'profile.json').is_file():
        return cached
    dest = Path(tempfile.mkdtemp(prefix='hull-ref-'))
    os.chmod(dest, 0o700)
    atexit.register(shutil.rmtree, dest, True)
    subprocess.run(
        [sys.executable, '-I', str(checkout / 'tools' / 'assemble.py'), 'build', 'hull-core', '--output', str(dest)],
        check=True,
        capture_output=True,
        text=True,
    )
    tree = dest / 'hull-core'
    _ASSEMBLED_REFERENCES[key] = tree
    return tree


def find_sandbox_container():
    """Locate sibling hull checkout for real cross-validation, if present."""
    override = os.environ.get('HULL_REFERENCE_DIR', '').strip()
    candidates = [Path(override)] if override else []
    candidates.append(ROOT.parent / 'hull')
    for candidate in candidates:
        if (candidate / 'setup/toolchains.py').is_file() and (candidate / 'setup/mirrors.py').is_file():
            return _resolve_reference_tree(candidate)
    return None


class RecipeAndMirrorTests(unittest.TestCase):
    def test_rust_recipe_is_pinned_schema_2_with_five_sources(self):
        recipe = json.loads(RUST_RECIPE.read_text(encoding='utf-8'))
        self.assertEqual(recipe['schema'], 2)
        self.assertEqual(recipe['name'], 'rust')
        self.assertEqual(recipe['version'], '1.101.0')
        self.assertIs(recipe['default'], True)
        self.assertEqual(recipe['path'], ['bin', 'lib/rustlib/x86_64-unknown-linux-gnu/bin'])
        self.assertEqual(recipe['env'], {
            'CARGO_HOME': {'value': '/hull-cache/cargo'},
            'CARGO_BUILD_TARGET': {'value': 'x86_64-unknown-linux-musl'},
            'CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER': {'value': 'rust-lld'},
        })
        self.assertEqual(recipe['registries'], ['crates-io'])
        self.assertEqual(recipe['check'], ['cargo', '--version'])
        self.assertEqual(len(recipe['sources']), 5)
        unique_archives = {(s['url'], s['sha256']) for s in recipe['sources']}
        self.assertEqual(unique_archives, {
            (
                'https://static.rust-lang.org/dist/rustc-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                'e4b015cbd2cc8abd44ab79e97f813e9f6053069ef1cb3093829d2f25e1a6baed',
            ),
            (
                'https://static.rust-lang.org/dist/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                '3e345d27736d3fd84da125f6d9023c493bceaa3a8a6d5007cb3988a28fbca20e',
            ),
            (
                'https://static.rust-lang.org/dist/rust-std-1.101.0-x86_64-unknown-linux-gnu.tar.xz',
                '6114df92459b012144a6cdefd7779549344a115cb145d55541a51cba7719b3b4',
            ),
            (
                'https://static.rust-lang.org/dist/rust-std-1.101.0-x86_64-unknown-linux-musl.tar.xz',
                '51845309afbdfe1f5b4139f82c9843ad848ad3f909a54feb7ed5f5d28f60d368',
            ),
        })
        self.assertTrue(all(0 < len(note) <= 300 for note in recipe['notes']))
        self.assertTrue(any('rust-lld' in note and 'musl' in note for note in recipe['notes']))
        self.assertTrue(any('--hull-mirror add <file>' in note for note in recipe['notes']))

    def test_recipes_keep_data_off_memory_and_home_storage(self):
        # toolchain-kit-storage: caches go to /hull-cache, executed data to /hull-scratch.
        for path in (RUST_RECIPE, RUST_ARM64_RECIPE):
            recipe = json.loads(path.read_text(encoding='utf-8'))
            self.assertNotIn('TMPDIR', recipe['env'], f'{path.name} sets TMPDIR')
            for name, item in recipe['env'].items():
                with self.subTest(recipe=path.name, variable=name):
                    self.assertNotRegex(item.get('value', ''), r'(^|[\s=:])(/tmp|/var/tmp|/hull-home)(/|:|\s|$)',
                                        f'{path.name}: {name} names /tmp, /var/tmp or /hull-home')

    def test_rust_aarch64_recipe_is_pinned_schema_2_with_five_sources(self):
        recipe = json.loads(RUST_ARM64_RECIPE.read_text(encoding='utf-8'))
        self.assertEqual(recipe['schema'], 2)
        self.assertEqual(recipe['name'], 'rust')
        self.assertEqual(recipe['version'], '1.101.0')
        self.assertIs(recipe['default'], True)
        self.assertEqual(recipe['path'], ['bin', 'lib/rustlib/aarch64-unknown-linux-gnu/bin'])
        self.assertEqual(recipe['env'], {
            'CARGO_HOME': {'value': '/hull-cache/cargo'},
            'CARGO_BUILD_TARGET': {'value': 'aarch64-unknown-linux-musl'},
            'CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER': {'value': 'rust-lld'},
        })
        self.assertEqual(recipe['registries'], ['crates-io'])
        self.assertEqual(recipe['check'], ['cargo', '--version'])
        self.assertEqual(len(recipe['sources']), 5)
        unique_archives = {(s['url'], s['sha256']) for s in recipe['sources']}
        self.assertEqual(unique_archives, {
            (
                'https://static.rust-lang.org/dist/rustc-1.101.0-aarch64-unknown-linux-gnu.tar.xz',
                'accc191a7172350b5e14938f3469e56eabd61be07633546dbd7d8191d226a16a',
            ),
            (
                'https://static.rust-lang.org/dist/cargo-1.101.0-aarch64-unknown-linux-gnu.tar.xz',
                '4fcfeadf7d1bf075a53fc34f2aa9bbecb8e31eb67b94703238b7c74ce6583dd8',
            ),
            (
                'https://static.rust-lang.org/dist/rust-std-1.101.0-aarch64-unknown-linux-gnu.tar.xz',
                'dab6c2ead08407a4c2ab2b28939811caa30d52d5119ef514f38cbef621748926',
            ),
            (
                'https://static.rust-lang.org/dist/rust-std-1.101.0-aarch64-unknown-linux-musl.tar.xz',
                '3202ef1435128e17bfea24abbd542467c1028b9769682b9868f0142b37c85b74',
            ),
        })
        self.assertTrue(all(0 < len(note) <= 300 for note in recipe['notes']))
        self.assertTrue(any('rust-lld' in note and 'musl' in note for note in recipe['notes']))
        self.assertTrue(any('--hull-mirror add <file>' in note for note in recipe['notes']))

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
        self.assertIn(f'any sandbox wrapper ({WRAPPERS})', result.stdout)

        out_dir = home / '.config/rust-toolchain'
        recipe_out = out_dir / 'rust-1.101.0.json'
        mirror_out = out_dir / 'crates-io-mirror-1.json'
        self.assertTrue(out_dir.is_dir())
        self.assertEqual(stat.S_IMODE(out_dir.stat().st_mode), 0o700)
        self.assertEqual(recipe_out.read_bytes(), RUST_RECIPE.read_bytes())
        self.assertEqual(mirror_out.read_bytes(), MIRROR_PROFILE.read_bytes())
        self.assertEqual(
            sorted(p.name for p in out_dir.iterdir()),
            ['crates-io-mirror-1.json', 'rust-1.101.0.json'],
        )
        tc_idx = result.stdout.find('--hull-toolchain add ' + str(recipe_out))
        mirror_idx = result.stdout.find('--hull-mirror add ' + str(mirror_out))
        self.assertGreater(tc_idx, -1)
        self.assertGreater(mirror_idx, tc_idx)
        self.assertIn('hull-core --hull-mirror verify crates-io', result.stdout)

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
        self.assertTrue((xdg / 'rust-toolchain/rust-1.101.0.json').is_file())
        self.assertTrue((xdg / 'rust-toolchain/crates-io-mirror-1.json').is_file())

        spaced = work / "operator's rust dir"
        result = self.run_build('--arch', 'x64', '--recipe-dir', str(spaced), env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("operator'\"'\"'s rust dir/rust-1.101.0.json", result.stdout)
        self.assertIn("operator'\"'\"'s rust dir/crates-io-mirror-1.json", result.stdout)

    def test_atomic_reinstall_replaces_both_files(self):
        work = self.require_trusted_work()
        out_dir = work / 'out'
        out_dir.mkdir(mode=0o700)
        for name in ('rust-1.101.0.json', 'crates-io-mirror-1.json'):
            (out_dir / name).write_text('{"stale": true}\n', encoding='utf-8')
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(out_dir), env=self.base_env(work))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((out_dir / 'rust-1.101.0.json').read_bytes(), RUST_RECIPE.read_bytes())
        self.assertEqual((out_dir / 'crates-io-mirror-1.json').read_bytes(), MIRROR_PROFILE.read_bytes())
        self.assertEqual(len(list(out_dir.iterdir())), 2)

    def test_aarch64_and_arm64_install_exact_aarch64_recipe(self):
        work = self.require_trusted_work()
        for requested in ('aarch64', 'arm64'):
            with self.subTest(arch=requested):
                out_dir = work / f'out-{requested}'
                result = self.run_build('--arch', requested, '--recipe-dir', str(out_dir), env=self.base_env(work))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((out_dir / 'rust-1.101.0.json').read_bytes(), RUST_ARM64_RECIPE.read_bytes())
                self.assertEqual((out_dir / 'crates-io-mirror-1.json').read_bytes(), MIRROR_PROFILE.read_bytes())
                self.assertIn('; aarch64;', result.stdout)
                self.assertEqual(len(list(out_dir.iterdir())), 2)

    def test_unsupported_architecture_fails_without_writing(self):
        work = self.require_trusted_work()
        out_dir = work / 'arch-out'
        for bad_arch in ('riscv64', 'ppc64le'):
            with self.subTest(arch=bad_arch):
                result = self.run_build('--arch', bad_arch, '--recipe-dir', str(out_dir), env=self.base_env(work))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('x86_64', result.stderr)
                self.assertIn('aarch64', result.stderr)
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
        self.assertIn(expected_cd + 'hull-core --hull-toolchain add', result.stdout)
        self.assertIn(expected_cd + 'hull-core --hull-mirror add', result.stdout)

    def test_kit_in_home_without_tests_directory_is_refused(self):
        work = self.require_trusted_work()
        home = work / 'home'
        home.mkdir(mode=0o700)
        kit_copy = home / f'{KIT}-v{VERSION}'
        (kit_copy / 'recipes').mkdir(parents=True)
        (kit_copy / 'mirrors').mkdir(parents=True)
        shutil.copy2(BUILD_SH, kit_copy / 'build.sh')
        shutil.copy2(RUST_RECIPE, kit_copy / 'recipes/rust.x86_64.json')
        shutil.copy2(MIRROR_PROFILE, kit_copy / 'mirrors/crates-io.json')
        result = self.run_build('--arch', 'x86_64', script=kit_copy / 'build.sh', env=self.base_env(home))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'the kit has no tests directory ({kit_copy / "tests"}); move the kit into a subdirectory '
                      'such as ~/kits/ and run the build again', result.stderr)
        self.assertEqual(sorted(path.name for path in home.iterdir()), [kit_copy.name])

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
        self.assertNotIn('--hull-toolchain add', result.stdout)
        self.assertNotIn('--hull-mirror add', result.stdout)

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
            self.skipTest('Sibling hull checkout not found; set HULL_REFERENCE_DIR to cross-validate')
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
            shutil.copy2(RUST_ARM64_RECIPE, kit_copy / 'recipes/rust.aarch64.json')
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

            arm_out_dir = home / '.config/rust-toolchain-aarch64'
            arm_res = subprocess.run(
                ['bash', str(kit_copy / 'build.sh'), '--arch', 'aarch64',
                 '--recipe-dir', str(arm_out_dir), '--no-register-hint'],
                cwd=str(kit_copy),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(arm_res.returncode, 0, arm_res.stderr)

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
            recipe_out = out_dir / 'rust-1.101.0.json'
            arm_recipe_out = arm_out_dir / 'rust-1.101.0.json'
            mirror_out = out_dir / 'crates-io-mirror-1.json'
            custom_mirror_out = out_dir / 'corporate-crates-mirror-1.json'

            checker = """
import os, sys
from pathlib import Path

sandbox = Path(sys.argv[1])
recipe_path = Path(sys.argv[2])
arm_recipe_path = Path(sys.argv[3])
mirror_path = Path(sys.argv[4])
custom_mirror_path = Path(sys.argv[5])
client_dir = Path(sys.argv[6])

sys.path.insert(0, str(sandbox / 'setup'))
sys.path.insert(0, str(sandbox / 'network'))

import toolchains
import mirrors
import mirror_settings

for path, expected_target in (
    (recipe_path, 'x86_64-unknown-linux-musl'),
    (arm_recipe_path, 'aarch64-unknown-linux-musl'),
):
    toolchains.check_recipe_location(path, os.environ)
    recipe = toolchains.load_recipe(path)
    assert recipe['name'] == 'rust' and recipe['default'] is True and len(recipe['sources']) == 5
    assert recipe['env']['CARGO_BUILD_TARGET']['value'] == expected_target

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
assert 'replace-with = "hull-mirror"' in cargo_toml
assert 'registry = "sparse+http://127.0.0.1:18081/mirror/crates-io/crates/"' in cargo_toml
"""
            xval = subprocess.run(
                [sys.executable, '-I', '-c', checker,
                 str(sandbox_root), str(recipe_out), str(arm_recipe_out),
                 str(mirror_out), str(custom_mirror_out), str(work / 'client')],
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

    def make_fake_toolchain(self, arch='x86_64'):
        tc_root = self.work / f'toolchains-{arch}'
        rust_bin = tc_root / 'rust/bin'
        lld_bin = tc_root / f'rust/lib/rustlib/{arch}-unknown-linux-gnu/bin'
        rust_bin.mkdir(parents=True)
        lld_bin.mkdir(parents=True)
        target = f'{arch}-unknown-linux-musl'
        linker_var = f'CARGO_TARGET_{arch.upper()}_UNKNOWN_LINUX_MUSL_LINKER'

        fake_rustc = rust_bin / 'rustc'
        fake_rustc.write_text(
            '#!/usr/bin/env bash\n'
            'if [ "${1:-}" = "--version" ]; then echo "rustc 1.101.0 (test)"; exit 0; fi\n'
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
            'if [ "${1:-}" = "--version" ]; then echo "cargo 1.101.0 (test)"; exit 0; fi\n'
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
            "export CARGO_HOME='/hull-cache/cargo'\n"
            f"export CARGO_BUILD_TARGET='{target}'\n"
            f"export {linker_var}='rust-lld'\n"
            f"export PATH='{rust_bin}:{lld_bin}':\"$PATH\"\n",
            encoding='utf-8',
        )
        return tc_root

    def test_smoke_rust_reports_missing_toolchain_with_no_leftovers(self):
        workspace = self.work / 'ws-missing'
        workspace.mkdir()
        env = {**SESSION, 'HULL_TOOLCHAINS_MOUNT': str(self.work / 'missing')}
        result = subprocess.run(['bash', str(ROOT / 'tests/smoke-rust.sh')], cwd=str(workspace),
                                env=env, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('rust', result.stderr)
        self.assertIn('README.md', result.stderr)
        self.assertEqual(list(workspace.iterdir()), [])

    def test_smoke_rust_passes_with_fake_toolchain_and_cleans_up(self):
        for arch in ('x86_64', 'aarch64'):
            with self.subTest(arch=arch):
                tc_root = self.make_fake_toolchain(arch)
                fake_bin = self.work / f'fake-uname-{arch}'
                fake_bin.mkdir()
                fake_uname = fake_bin / 'uname'
                fake_uname.write_text(f'#!/bin/sh\necho {arch}\n', encoding='utf-8')
                os.chmod(fake_uname, 0o755)
                workspace = self.work / f'ws-ok-{arch}'
                workspace.mkdir()
                env = {
                    **SESSION,
                    'PATH': f"{fake_bin}:{os.environ.get('PATH', '/usr/bin:/bin')}",
                    'HULL_TOOLCHAINS_MOUNT': str(tc_root),
                }
                result = subprocess.run(['bash', str(ROOT / 'tests/smoke-rust.sh')], cwd=str(workspace),
                                        env=env, capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('Rust offline smoke test passed (rust 1.101.0).', result.stdout)
                self.assertEqual(list(workspace.iterdir()), [])

    def test_smoke_tests_require_hull_cache_and_scratch(self):
        tc_root = self.make_fake_toolchain()
        workspace = self.work / 'ws-guard'
        workspace.mkdir()
        for script in ('tests/smoke-rust.sh', 'tests/smoke-cargo-mirror.sh'):
            for missing in ('HULL_CACHE_DIR', 'HULL_SCRATCH_DIR'):
                with self.subTest(script=script, missing=missing):
                    env = {**SESSION, 'HULL_TOOLCHAINS_MOUNT': str(tc_root)}
                    del env[missing]
                    result = subprocess.run(['bash', str(ROOT / script)], cwd=str(workspace),
                                            env=env, capture_output=True, text=True, timeout=30)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('HULL_CACHE_DIR=/hull-cache and HULL_SCRATCH_DIR=/hull-scratch', result.stderr)
                    self.assertIn('README prerequisites', result.stderr)
                    self.assertEqual(list(workspace.iterdir()), [])

    def test_smoke_cargo_mirror_checks_config_and_cleans_up(self):
        tc_root = self.make_fake_toolchain()
        workspace = self.work / 'ws-mirror'
        workspace.mkdir()
        cargo_cfg = self.work / 'cargo.toml'
        cargo_cfg.write_text(
            '[source.crates-io]\n'
            'replace-with = "hull-mirror"\n'
            '[source.hull-mirror]\n'
            'registry = "sparse+http://127.0.0.1:18081/mirror/crates-io/crates/"\n',
            encoding='utf-8',
        )
        base = {
            **SESSION,
            'HULL_TOOLCHAINS_MOUNT': str(tc_root),
        }

        missing_cfg = subprocess.run(
            ['bash', str(ROOT / 'tests/smoke-cargo-mirror.sh')], cwd=str(workspace),
            env={**base, 'HULL_CARGO_CONFIG': str(self.work / 'absent.toml')},
            capture_output=True, text=True, timeout=30,
        )
        self.assertNotEqual(missing_cfg.returncode, 0)
        self.assertIn('absent.toml', missing_cfg.stderr)

        bad_spec = subprocess.run(
            ['bash', str(ROOT / 'tests/smoke-cargo-mirror.sh'), 'invalid-spec'], cwd=str(workspace),
            env={**base, 'HULL_CARGO_CONFIG': str(cargo_cfg)},
            capture_output=True, text=True, timeout=30,
        )
        self.assertNotEqual(bad_spec.returncode, 0)
        self.assertIn('crate@version', bad_spec.stderr)

        ok = subprocess.run(
            ['bash', str(ROOT / 'tests/smoke-cargo-mirror.sh')], cwd=str(workspace),
            env={**base, 'HULL_CARGO_CONFIG': str(cargo_cfg)},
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
            'recipes/rust.aarch64.json',
            'mirrors/crates-io.json',
            'aarch64',
            'hull-opal',
            'podman machine ssh',
            './build.sh',
            '.\\build.ps1',
            '--arch',
            '--recipe-dir',
            '--mirror-name',
            '--mirror-default',
            '--no-register-hint',
            '--hull-toolchain add',
            '--hull-toolchain remove rust',
            '--hull-mirror add',
            '--hull-mirror verify crates-io',
            '--hull-mirror remove crates-io',
            '/toolchains/rust/env.sh',
            'x86_64-unknown-linux-musl',
            'aarch64-unknown-linux-musl',
            'rust-lld',
            'build.rs',
            'procedural macros',
            'CARGO_HOME=/hull-cache/cargo',
            '/opt/hull-egress/client/cargo.toml',
            'cargo --config /opt/hull-egress/client/cargo.toml',
            'static.rust-lang.org',
            'host CA trust',
            'tests/smoke-rust.sh',
            'tests/smoke-cargo-mirror.sh',
            'tests\\build_ps1_tests.ps1',
            'RUST_TOOLCHAIN_TEST_TMPDIR',
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertNotIn('hull-ref-', text)
        self.assertNotIn('cd ~ &&', text)
        self.assertNotIn('cd "$HOME" &&', text)


    def test_readme_describes_libraries_and_podman_machine_recreation(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')

        def section(heading):
            start = text.index(heading + '\n')
            match = re.search(r'^(?:##|###) ', text[start + len(heading) + 1:], re.M)
            end = start + len(heading) + 1 + match.start() if match else len(text)
            return text[start:end]

        operators = section('## Operators')
        windows = section('### Windows (Podman Machine)')
        macos = section('### macOS (Apple Silicon Podman Machine)')
        for expected in (
            '~/.local/share/hull-toolchains',
            '~/.local/share/hull-mirrors',
            'standalone WSL2',
            '%USERPROFILE%\\.config\\hull\\shared\\',
            '~/.config/hull/shared/',
        ):
            with self.subTest(section='Operators', expected=expected):
                self.assertIn(expected, operators)
        for expected in (
            '%USERPROFILE%\\.config\\hull\\shared\\mirrors\\',
            '%USERPROFILE%\\.config\\hull\\shared\\toolchains\\',
            'hull-core --hull-toolchain restore',
            'podman machine stop hull',
            'podman machine set hull --import-native-ca',
            'podman machine start hull',
        ):
            with self.subTest(section='Windows', expected=expected):
                self.assertIn(expected, windows)
        for expected in (
            '~/.config/hull/shared/mirrors/',
            '~/.config/hull/shared/toolchains/',
            'hull-core --hull-toolchain restore',
        ):
            with self.subTest(section='macOS', expected=expected):
                self.assertIn(expected, macos)
        with self.subTest(section='README'):
            self.assertNotIn('its toolchain and mirror libraries are removed', text)
            self.assertNotRegex(text, r'podman machine (?:stop|start|set)(?! hull\b)')

    def test_readme_names_the_minimum_hull_in_every_platform_section(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        for title in ('### Linux and WSL2', '### Windows (Podman Machine)',
                      '### macOS (Apple Silicon Podman Machine)'):
            start = text.index(title + '\n')
            match = re.search(r'^(?:##|###) ', text[start + len(title) + 1:], re.M)
            end = start + len(title) + 1 + match.start() if match else len(text)
            section = text[start:end]
            for expected in ('**a Hull release at `v1.2.0` or later**',
                             'HULL_CACHE_DIR=/hull-cache',
                             'HULL_SCRATCH_DIR=/hull-scratch',
                             'echo "$HULL_CACHE_DIR $HULL_SCRATCH_DIR"'):
                with self.subTest(section=title, expected=expected):
                    self.assertIn(expected, section)

    def test_readme_installs_the_release_of_version(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        operator, heading, maintainers = text.partition(MAINTAINERS)
        self.assertTrue(heading, 'missing maintainer section')
        for repo_only in ('git clone', 'git pull', 'tests/', 'tests\\', 'unittest', 'this checkout'):
            with self.subTest(repo_only=repo_only):
                self.assertNotIn(repo_only, operator)
        self.assertIn(f'git clone https://github.com/yarilc/{KIT}.git', maintainers)
        self.assertIn('git pull', maintainers)
        download = f'https://github.com/yarilc/{KIT}/releases/download/v{VERSION}/'
        attestation = f'--signer-workflow yarilc/{KIT}/.github/workflows/release.yml'
        sections = {
            '### Linux and WSL2': (f'{download}{KIT}-v{VERSION}.tar.gz', f"grep ' {KIT}-v{VERSION}.tar.gz$' SHA256SUMS | sha256sum -c -",
                                   f'tar -xzf {KIT}-v{VERSION}.tar.gz', f'cd ~/kits/{KIT}-v{VERSION}'),
            '### Windows (Podman Machine)': (f'{download}{KIT}-v{VERSION}.zip', 'Get-FileHash', 'Unblock-File',
                                             f'Expand-Archive -LiteralPath {KIT}-v{VERSION}.zip -DestinationPath C:\\Kits',
                                             f'Set-Location -LiteralPath C:\\Kits\\{KIT}-v{VERSION}'),
            '### macOS (Apple Silicon Podman Machine)': (f'{download}{KIT}-v{VERSION}.tar.gz',
                                                         f"grep ' {KIT}-v{VERSION}.tar.gz$' SHA256SUMS | shasum -a 256 -c -",
                                                         f'cd ~/kits/{KIT}-v{VERSION}'),
        }
        headings = list(sections)
        for index, title in enumerate(headings):
            start = operator.index(title + '\n')
            end = operator.index('\n## ', start)
            if index + 1 < len(headings):
                end = min(end, operator.index(headings[index + 1] + '\n'))
            section = operator[start:end]
            for expected in ('#### Install from a release', f'{download}SHA256SUMS', 'gh attestation verify',
                             attestation, *sections[title]):
                with self.subTest(section=title, expected=expected):
                    self.assertIn(expected, section)
        for expected in (f'cd /home/me/kits/{KIT}-v{VERSION} && hull-core --hull-toolchain add',
                         f"Set-Location -LiteralPath 'C:\\Kits\\{KIT}-v{VERSION}'",
                         'does not prove where the archive came from', '## Upgrading and rolling back',
                         'hull-core --hull-toolchain verify rust'):
            with self.subTest(expected=expected):
                self.assertIn(expected, operator)


if __name__ == '__main__':
    unittest.main()
