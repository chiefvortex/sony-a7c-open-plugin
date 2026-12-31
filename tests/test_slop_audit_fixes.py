"""Offline regression tests for the four High-severity fixes and the slop-audit cleanup.

No camera or USB access: the deployers run against an in-memory fake camera.

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
SD_DIR = ROOT / "release" / "v0.3-sd-boot"
BETA_DIR = ROOT / "release" / "beta-stage1-ram"
WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"

sys.dont_write_bytecode = True


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sd = _load("deploy_a7c_sd_boot_under_test", SD_DIR / "deploy_a7c_sd_boot.py")
beta = _load("deploy_a7c_beta_under_test", BETA_DIR / "deploy_a7c_beta.py")

OTHER_HOOK = "/setting/other/hook.so"
ENOENT = "No such file or directory"

# (status, data) pairs a FileControl READ can return without having read the file.
FAILED_READS = {
    "status-128": (128, b""),
    "status-0-empty": (0, b""),
    "status-0-none": (0, None),
    "status-1-none": (1, None),
}


class FakeCamera:
    """In-memory camera: FileControl READ/WRITE plus the few shell commands the deployers issue."""

    def __init__(self, files: dict[str, bytes], failed_read=None, fail_from_preload_read: int = 1):
        self.files = dict(files)
        self.failed_read = failed_read
        self.fail_from_preload_read = fail_from_preload_read
        self.preload_reads = 0
        self.commands: list[str] = []
        self.writes: list[str] = []
        self.ls_override: dict[str, tuple[int, str]] = {}
        self.dev = self
        self.driver = mock.MagicMock()

    def sendSenserPacket(self, pfunc, payload, sink=None):
        _cmd, size = struct.unpack("<HH", payload[:4])
        path = payload[4 : 4 + size].rstrip(b"\x00").decode("ascii")
        if path == "/version.txt":
            return 1, b"39119_05.2021111501\n"
        if path == sd.PRELOAD_PATH:
            self.preload_reads += 1
            if self.failed_read is not None and self.preload_reads >= self.fail_from_preload_read:
                return self.failed_read
        if path in self.files:
            return 1, self.files[path]
        return 128, b""

    def writeFile(self, path, data):
        self.writes.append(path)
        self.files[path] = bytes(data)

    def setTerminalEnable(self, enable):
        pass

    def shell(self, dev, tag, cmd, timeout):
        self.commands.append(cmd)
        rc, out = 0, ""
        if cmd == "busybox cat /proc/version":
            out = "Linux version 3.0.27_nl-rt106"
        elif cmd == "busybox cat /proc/mounts":
            out = "tmpfs /tmp_bt tmpfs rw,relatime 0 0\n"
        elif cmd.startswith(("ls -la ", "ls -ld ")):
            path = cmd[7:].removesuffix(" 2>&1")
            if path in self.ls_override:
                rc, out = self.ls_override[path]
            else:
                hits = [p for p in self.files if p == path or p.startswith(path + "/")]
                rc, out = (0, "\n".join(hits)) if hits else (1, f"ls: {path}: {ENOENT}")
        elif cmd.startswith("busybox rm "):
            for target in cmd.split()[3:]:
                for name in [p for p in self.files if p == target or p.startswith(target + "/")]:
                    del self.files[name]
        elif cmd.startswith("pidof "):
            out = "123\n"
        elif cmd == "busybox cat /proc/123/maps":
            out = "/usr/lib/viewUnified2.so /usr/lib/libObj.so /usr/lib/libtestcmd.so"
        return {"tag": tag, "cmd": cmd, "exit_code": rc, "output": out}


@contextlib.contextmanager
def fake_session(module, camera: FakeCamera):
    def senser_shell_command(driverName, complete):
        complete(camera)

    with mock.patch.object(module, "_import_usb_transport", return_value=(senser_shell_command, mock.MagicMock())), \
         mock.patch.object(module, "configure_libusb", return_value="fake"), \
         mock.patch.object(module, "_drain_terminal", return_value=b""), \
         mock.patch.object(module, "_exec_framed_shell", side_effect=camera.shell), \
         mock.patch.object(module.time, "sleep"), \
         contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        yield


def run_sd(mode: str, camera: FakeCamera) -> int:
    with fake_session(sd, camera):
        return sd.run_session(
            mode=mode, usb_backend="auto", sd_dir="", confirm_install=True, out_log=None
        )


SD_MODES = ("check-only", "install", "status", "uninstall")


class PreloadFailClosedTests(unittest.TestCase):
    """H-07 / H-08: a failed /etc/ld.so.preload read must never be treated as 'file absent'."""

    def test_failed_read_of_existing_file_aborts_every_mode(self):
        original = f"{OTHER_HOOK}\n{sd.PRELOAD_LINE}\n".encode()
        for label, failed in FAILED_READS.items():
            for mode in SD_MODES:
                with self.subTest(read=label, mode=mode):
                    camera = FakeCamera({sd.PRELOAD_PATH: original}, failed_read=failed)
                    with self.assertRaisesRegex(RuntimeError, "absence is not proven"):
                        run_sd(mode, camera)
                    self.assertEqual(camera.files[sd.PRELOAD_PATH], original)
                    self.assertEqual(camera.writes, [])
                    self.assertFalse([c for c in camera.commands if " rm " in c])

    def test_ls_failure_without_enoent_is_not_proof_of_absence(self):
        camera = FakeCamera({}, failed_read=(128, b""))
        camera.ls_override[sd.PRELOAD_PATH] = (1, "ls: /etc/ld.so.preload: Input/output error")
        with self.assertRaisesRegex(RuntimeError, "absence is not proven"):
            run_sd("uninstall", camera)
        self.assertFalse([c for c in camera.commands if " rm " in c])

    def test_unrelated_shell_enoent_is_not_proof_of_absence(self):
        camera = FakeCamera({}, failed_read=(128, b""))
        camera.ls_override[sd.PRELOAD_PATH] = (1, "sh: ls: No such file or directory")
        with self.assertRaisesRegex(RuntimeError, "absence is not proven"):
            run_sd("check-only", camera)
        zvc_camera = FakeCamera({})
        zvc_camera.ls_override[sd.ZVC_BOOT_PATH] = (1, "sh: ls: No such file or directory")
        with self.assertRaisesRegex(RuntimeError, "Cannot verify absence"):
            run_sd("install", zvc_camera)
        zvc_perm = FakeCamera({})
        zvc_perm.ls_override[sd.ZVC_BOOT_PATH] = (1, f"ls: {sd.ZVC_BOOT_PATH}: Permission denied")
        with self.assertRaisesRegex(RuntimeError, "Cannot verify absence"):
            run_sd("check-only", zvc_perm)

    def test_genuinely_absent_file_passes_every_mode(self):
        for mode in SD_MODES:
            with self.subTest(mode=mode):
                camera = FakeCamera({})
                self.assertEqual(run_sd(mode, camera), 0)
                self.assertNotIn(f"busybox rm -f {sd.PRELOAD_PATH}", camera.commands)
                if mode == "install":
                    self.assertEqual(camera.files[sd.PRELOAD_PATH], f"{sd.PRELOAD_LINE}\n".encode())

    def test_third_party_line_blocks_install(self):
        original = f"{OTHER_HOOK}\n".encode()
        camera = FakeCamera({sd.PRELOAD_PATH: original})
        self.assertEqual(run_sd("install", camera), 3)
        self.assertEqual(camera.files[sd.PRELOAD_PATH], original)
        self.assertEqual(camera.writes, [])

    def test_uninstall_preserves_third_party_line(self):
        camera = FakeCamera({sd.PRELOAD_PATH: f"{OTHER_HOOK}\r\n{sd.PRELOAD_LINE}\r\n".encode()})
        self.assertEqual(run_sd("uninstall", camera), 0)
        self.assertEqual(camera.files[sd.PRELOAD_PATH], f"{OTHER_HOOK}\r\n".encode())

    def test_uninstall_leaves_foreign_only_binary_preload_untouched(self):
        foreign = b"/vendor/\xff/hook.so\r\n"
        camera = FakeCamera({sd.PRELOAD_PATH: foreign})
        self.assertEqual(run_sd("uninstall", camera), 0)
        self.assertEqual(camera.files[sd.PRELOAD_PATH], foreign)
        self.assertEqual(camera.writes, [])
        self.assertFalse([c for c in camera.commands if " rm_preload" in c or f"rm -f {sd.PRELOAD_PATH}" in c])

    def test_uninstall_preserves_raw_bytes_when_removing_our_line(self):
        prefix = b"/vendor/\xff/hook.so\r\n\r\n"
        camera = FakeCamera({sd.PRELOAD_PATH: prefix + sd.PRELOAD_LINE.encode() + b"\r\n"})
        self.assertEqual(run_sd("uninstall", camera), 0)
        self.assertEqual(camera.files[sd.PRELOAD_PATH], prefix)

    def test_post_uninstall_boot_dir_failure_or_stray_file_aborts(self):
        for override in (
            (1, f"ls: {sd.BOOT_DIR}: Permission denied"),
            (0, f"{sd.BOOT_DIR}/stray.bin"),
        ):
            with self.subTest(override=override):
                camera = FakeCamera({sd.PRELOAD_PATH: f"{sd.PRELOAD_LINE}\n".encode()})
                camera.ls_override[sd.BOOT_DIR] = override
                with self.assertRaisesRegex(RuntimeError, "absence not proven"):
                    run_sd("uninstall", camera)

    def test_uninstall_removes_file_that_only_held_our_line(self):
        camera = FakeCamera({sd.PRELOAD_PATH: f"{sd.PRELOAD_LINE}\n".encode()})
        self.assertEqual(run_sd("uninstall", camera), 0)
        self.assertNotIn(sd.PRELOAD_PATH, camera.files)

    def test_post_uninstall_read_failure_is_not_a_pass(self):
        for label, failed in FAILED_READS.items():
            with self.subTest(read=label):
                camera = FakeCamera(
                    {sd.PRELOAD_PATH: f"{OTHER_HOOK}\n{sd.PRELOAD_LINE}\n".encode()},
                    failed_read=failed,
                    # read 1 = preflight, read 2 = upload readback, read 3 = post-uninstall check
                    fail_from_preload_read=3,
                )
                with self.assertRaisesRegex(RuntimeError, "absence is not proven"):
                    run_sd("uninstall", camera)


class BetaPersistentHookTests(unittest.TestCase):
    """H-09: each persistent hook path is probed on its own."""

    def _run(self, files, ls_override=None) -> int:
        camera = FakeCamera(files)
        camera.ls_override.update(ls_override or {})
        with fake_session(beta, camera):
            return beta.run_session("check-only", "auto", None)

    def test_blocks_on_each_hook(self):
        cases = {
            "only-preload": {"/etc/ld.so.preload": b"x"},
            "only-zvc": {"/setting/zvc/zvc-boot.sh": b"x"},
            "both": {"/etc/ld.so.preload": b"x", "/setting/zvc/zvc-boot.sh": b"x"},
        }
        for label, files in cases.items():
            with self.subTest(label), self.assertRaisesRegex(RuntimeError, "Unexpected persistent hook"):
                self._run(files)

    def test_blocks_when_ls_fails_without_enoent(self):
        for path in ("/etc/ld.so.preload", "/setting/zvc"):
            with self.subTest(path), self.assertRaisesRegex(RuntimeError, "Unexpected persistent hook"):
                self._run({}, {path: (1, f"ls: {path}: Permission denied")})

    def test_blocks_on_unrelated_shell_enoent(self):
        for path in ("/etc/ld.so.preload", "/setting/zvc"):
            with self.subTest(path), self.assertRaisesRegex(RuntimeError, "Unexpected persistent hook"):
                self._run({}, {path: (1, "sh: ls: No such file or directory")})

    def test_passes_only_when_both_are_absent(self):
        self.assertEqual(self._run({}), 0)


class ReleaseWorkflowRefTests(unittest.TestCase):
    """H-10: a manual run must build the tag it publishes."""

    @classmethod
    def setUpClass(cls):
        cls.job = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["build-and-release"]
        cls.steps = cls.job["steps"]

    def step(self, name: str) -> dict:
        return next(s for s in self.steps if s["name"] == name)

    def test_checkout_uses_the_requested_tag(self):
        checkout = self.steps[0]
        self.assertEqual(checkout["uses"], "actions/checkout@v4")
        self.assertIn("inputs.tag", checkout["with"]["ref"])
        self.assertEqual(checkout["with"]["fetch-depth"], 0)
        self.assertEqual(self.steps[1]["name"], "Verify HEAD matches the release tag")

    def test_release_create_pins_the_built_commit(self):
        self.assertIn('--target "$(git rev-parse HEAD)"', self.step("Publish GitHub Release")["run"])

    def test_tag_check_script_fails_closed(self):
        script = self.step("Verify HEAD matches the release tag")["run"]
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                subprocess.run(
                    ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                     "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                    cwd=tmp, check=True, capture_output=True,
                )

            def check(tag):
                return subprocess.run(
                    ["bash", "-c", script], cwd=tmp, capture_output=True,
                    env={**os.environ, "RELEASE_TAG": tag},
                ).returncode

            git("init", "-q")
            git("commit", "-q", "--allow-empty", "-m", "one")
            git("tag", "v-old")
            git("commit", "-q", "--allow-empty", "-m", "two")
            git("tag", "-a", "v-new", "-m", "annotated")
            self.assertEqual(check("v-new"), 0)
            self.assertNotEqual(check("v-old"), 0)
            self.assertNotEqual(check("v-missing"), 0)


SYNCED_DOCS = (
    "DEPLOY_FOR_AGENT.md",
    "DEPLOY_FOR_AGENT_EN.md",
    "LICENSE",
    "NOTICE",
    "THIRD_PARTY_NOTICES.md",
    "docs/LUT_IMPORT_GUIDE.md",
    "docs/MANUAL_INSTALL.md",
    "docs/UPGRADE_AND_FAQ.md",
)

# Binaries that no manifest covers.
PINNED_HASHES = {
    "experimental/soft_skin_menu_fw200/SoftSkinMenu.mod":
        "cb01b0365fe550f776161b5c57c140f173916a4b2cb8d975db6436a92ca48931",
    "experimental/open_gate_fw200/zh/OpenGate32.mod":
        "ece9dd1d58488da03de7d7191b29a6c252a349f0f43d0412cb7ebf5114674e0b",
    "experimental/open_gate_fw200/en/OpenGate32.mod":
        "0aabebf44edd8f039ca95a49df43d16df94758dd70c2f22247b1329bd8fe5fe4",
    "experimental/remote_transfer_fw200/NativeT.mod":
        "907e526c0c12eec9da272fca86107d06523558754073e22a2a95ef2ecf8ce369",
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def manifest(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return {name: digest for digest, name in (line.split() for line in lines if line.strip())}


class PinnedContentTests(unittest.TestCase):
    """The cleanup must not move a single pinned byte or split a synced doc pair."""

    def test_synced_doc_pairs_are_identical(self):
        for doc in SYNCED_DOCS:
            with self.subTest(doc):
                self.assertEqual((ROOT / doc).read_bytes(), (SD_DIR / Path(doc).name).read_bytes())

    def test_manifest_files_match(self):
        for folder, count in ((SD_DIR, 19), (BETA_DIR, 7)):
            pinned = manifest(folder / "MANIFEST.sha256")
            self.assertEqual(len(pinned), count)
            for name, digest in pinned.items():
                with self.subTest(f"{folder.name}/{name}"):
                    self.assertEqual(sha256((folder / name).read_bytes()), digest)

    def test_unmanifested_binaries_match(self):
        for name, digest in PINNED_HASHES.items():
            with self.subTest(name):
                self.assertEqual(sha256((ROOT / name).read_bytes()), digest)


class ReleaseBuildTests(unittest.TestCase):
    """Run the workflow's verify and build scripts on a copy of the tracked files."""

    TAG = "v0.0.0-test"

    @classmethod
    def setUpClass(cls):
        steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["build-and-release"]["steps"]
        run = {s["name"]: s.get("run") for s in steps}
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.tree = Path(tmp.name)
        tracked = subprocess.run(
            ["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True
        ).stdout.decode("utf-8").split("\0")
        for name in filter(None, tracked):
            target = cls.tree / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, target)
        for step in ("Verify v0.3-sd-boot payload checksums and synced docs",
                     "Build deterministic release ZIPs and SHA256SUMS.txt"):
            done = subprocess.run(
                ["bash", "-c", run[step]], cwd=cls.tree, capture_output=True, text=True,
                env={**os.environ, "RELEASE_TAG": cls.TAG},
            )
            if done.returncode:
                raise AssertionError(f"{step} failed:\n{done.stdout}\n{done.stderr}")
        cls.dist = cls.tree / "dist"

    def zip_path(self, suffix: str) -> Path:
        return self.dist / f"a7c-open-plugin-{self.TAG}-{suffix}.zip"

    def test_five_zips_with_matching_sums(self):
        suffixes = ("sd-boot", "sd-boot-en", "all-mods-zh", "all-mods-en", "optional-mods")
        self.assertEqual(sorted(self.dist.glob("*.zip")), sorted(map(self.zip_path, suffixes)))
        sums = manifest(self.dist / "SHA256SUMS.txt")
        self.assertEqual(sums, {p.name: sha256(p.read_bytes()) for p in self.dist.glob("*.zip")})
        for path in self.dist.glob("*.zip"):
            with zipfile.ZipFile(path) as zf:
                self.assertIsNone(zf.testzip())
                self.assertFalse([n for n in zf.namelist() if "__pycache__" in n], path.name)

    def test_sd_boot_zips_satisfy_their_own_manifest(self):
        for suffix in ("sd-boot", "sd-boot-en"):
            with self.subTest(suffix), zipfile.ZipFile(self.zip_path(suffix)) as zf:
                lines = zf.read("v0.3-sd-boot/MANIFEST.sha256").decode("utf-8").split("\n")
                for digest, name in (line.split() for line in lines if line):
                    self.assertEqual(sha256(zf.read(f"v0.3-sd-boot/{name}")), digest, name)

    def test_all_mods_zips_hold_every_manifest_mod(self):
        pinned = manifest(SD_DIR / "MANIFEST.sha256")
        for lang, folder in (("zh", "sd_card_files/mods/"), ("en", "sd_card_files_en/mods/")):
            with self.subTest(lang), zipfile.ZipFile(self.zip_path(f"all-mods-{lang}")) as zf:
                expected = {f"mods/{n[len(folder):]}": d for n, d in pinned.items() if n.startswith(folder)}
                self.assertEqual(len(expected), 6)
                self.assertEqual({n: sha256(zf.read(n)) for n in zf.namelist()}, expected)

    def test_zip_hashes_ignore_file_mtime(self):
        steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["build-and-release"]["steps"]
        build_script = next(s["run"] for s in steps if s["name"] == "Build deterministic release ZIPs and SHA256SUMS.txt")
        before = (self.dist / "SHA256SUMS.txt").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp2:
            tree2 = Path(tmp2)
            tracked = subprocess.run(
                ["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True
            ).stdout.decode("utf-8").split("\0")
            for name in filter(None, tracked):
                target = tree2 / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / name, target)
            doc = tree2 / "release" / "v0.3-sd-boot" / "MANUAL_INSTALL.md"
            os.utime(doc, (1700000000, 1700000000))
            done = subprocess.run(
                ["bash", "-c", build_script], cwd=tree2, capture_output=True, text=True,
                env={**os.environ, "RELEASE_TAG": self.TAG},
            )
            self.assertEqual(done.returncode, 0, done.stderr)
            after = (tree2 / "dist" / "SHA256SUMS.txt").read_text(encoding="utf-8")
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
