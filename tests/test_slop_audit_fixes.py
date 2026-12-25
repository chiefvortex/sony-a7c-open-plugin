"""Offline regression tests for the four High-severity fixes and the slop-audit cleanup.

No camera or USB access: the deployers run against an in-memory fake camera.

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import struct
import subprocess
import sys
import tempfile
import unittest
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
        elif cmd.startswith("ls -la "):
            path = cmd[len("ls -la ") :].removesuffix(" 2>&1")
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
        self.assertEqual(camera.files[sd.PRELOAD_PATH], f"{OTHER_HOOK}\n".encode())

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


if __name__ == "__main__":
    unittest.main()
