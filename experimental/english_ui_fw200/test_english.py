"""Regression tests using only the public v1.0 inputs and the Python standard library."""

import re
import unittest
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import build_english as ui
import labels

REVIEWED = {
    "a7c_sound_studio.html": "150bad9846f0a82c5e891354c589a220e4ba0255acf1431cfc5c7c497e4f5f55",
    "AspectCrop.mod": "82737fd2be5c9ab7d89fc94cb60b41b6a1e6b63f0efdd7ebb9f987dfa029bffd",
    "LookPicker.mod": "07705f0e56ca3c88cd99d5205d5172444013d3b9c9a42007f6cbc5e446f1e3e4",
    "MenuTouchFull.mod": "1962fdc381ca24bc5be502c3d715cf2b3fbdb7ab30c849845735e6eb04346959",
    "OpenGate32.mod": "0aabebf44edd8f039ca95a49df43d16df94758dd70c2f22247b1329bd8fe5fe4",
    "RearLcd60fps.mod": "84ad785624e4fe9ee1bd439749f483770248422f6b733694e082bc689b697398",
    "ScreenCal.mod": "e08c26cc37af17adf6a0c3932ffc1c6bcd1bb1179d30f254c728a08c6d20b193",
    "ShutterSound.mod": "b5a9a03eacce6b2dfa076821047a71abcd329d6e77f07b5c1c09e73ce2234650",
    "SoftSkinMenu.mod": "cb01b0365fe550f776161b5c57c140f173916a4b2cb8d975db6436a92ca48931",
}


class EnglishUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = ui.build()

    def test_build_matches_reviewed_files(self):
        self.assertEqual(self.files, ui.build())
        files = {
            Path(k).name: v
            for k, v in self.files.items()
            if k.endswith((".html", ".mod"))
        }
        self.assertEqual({k: sha256(v).hexdigest() for k, v in files.items()}, REVIEWED)
        self.assertEqual(sum(k.startswith("mods/") for k in self.files), 6)
        self.assertEqual(
            {k for k in self.files if k.startswith("optional/mods/")},
            {"optional/mods/OpenGate32.mod", "optional/mods/SoftSkinMenu.mod"},
        )
        for name in ("RearLcd60fps", "MenuTouchFull"):
            self.assertEqual(
                self.files[f"mods/{name}.mod"],
                (
                    ui.SOURCE / "sd_card_files_en" / "mods" / (name + ".mod")
                ).read_bytes(),
            )

    def test_manifest(self):
        entries = {}
        for line in self.files["SHA256SUMS.txt"].decode().splitlines():
            digest, name = line.split("  ", 1)
            self.assertNotIn(name, entries)
            self.assertFalse(Path(name).is_absolute() or ".." in Path(name).parts)
            entries[name] = digest
        self.assertEqual(
            entries,
            {
                p: sha256(v).hexdigest()
                for p, v in self.files.items()
                if p != "SHA256SUMS.txt"
            },
        )

    def test_only_catalogued_bytes_change(self):
        for name, fields in labels.LABELS.items():
            with self.subTest(module=name):
                original = ui.original(name).read_bytes()
                data = next(
                    v for k, v in self.files.items() if Path(k).name == name + ".mod"
                )
                self.assertEqual(len(data), len(original))
                self.assertEqual(ui.bounds(data), ui.bounds(original))
                other = bytearray(data)
                other[48:52] = original[48:52]
                for pos, width, old, new in fields:
                    self.assertTrue(new.isascii())
                    self.assertEqual(
                        data[pos : pos + width],
                        (new.encode() + b"\0").ljust(width, b"\0"),
                    )
                    other[pos : pos + width] = original[pos : pos + width]
                self.assertEqual(bytes(other), original)
                for pos, _, expected in ui.SHARED.get(name, ()):
                    self.assertEqual(data[pos:].split(b"\0", 1)[0], expected.encode())

    def test_reject_wrong_release_and_overlong_labels(self):
        name = "AspectCrop"
        data = ui.original(name).read_bytes()
        with self.assertRaisesRegex(ValueError, "v1.0 original"):
            ui.apply_fields(name, data[:-1], labels, ui.SHARED)
        pos, size, old, _ = labels.LABELS[name][0]
        for size_hint, match in ((size, "too long"), (size + 1, "unexpected text")):
            row = (pos, size_hint, old, "x" * size)
            demo = SimpleNamespace(
                INPUT_SHA256=labels.INPUT_SHA256, LABELS={name: [row]}
            )
            with self.assertRaisesRegex(ValueError, match):
                ui.apply_fields(name, data, demo, {})
        with self.assertRaisesRegex(ValueError, "shared label"):
            ui.apply_fields(name, data, labels, {name: [(25705, "/", "!")]})

    def test_shared_strings_and_filter_names(self):
        data = self.files["mods/LookPicker.mod"]
        names = [
            data[p : p + 24].split(b"\0", 1)[0].decode("ascii")
            for p in range(24756, 25188, 24)
        ]
        self.assertEqual(len(set(names)), 18)
        self.assertEqual(
            names[8:11], ["Classic Chrome", "Classic Neg.", "Nostalgic Neg."]
        )
        for pos, end in [(23909, 23923), (24502, 24513)]:
            for count in (1, 11):
                message = (
                    data[pos:].split(b"\0", 1)[0]
                    + str(count).encode()
                    + data[end:].split(b"\0", 1)[0]
                )
                self.assertEqual(
                    message,
                    (b"Packs: " if pos == 23909 else b"Loaded: ") + str(count).encode(),
                )

    def test_sound_studio(self):
        html = self.files["a7c_sound_studio.html"].decode("utf-8")
        self.assertNotRegex(html, r"[\u3400-\u9fff]")
        self.assertIn('<html lang="en">', html)
        self.assertIn('value="01_fx.bin"', html)
        self.assertIn("showNameTip();", html)
        self.assertNotIn("01_shutter.bin", html)
        source = (ui.SOURCE / "a7c_sound_studio.html").read_text(encoding="utf-8")
        self.assertEqual(
            re.findall(r' id="([^"]+)"', source),
            [k for k in re.findall(r' id="([^"]+)"', html) if k != "name-tip"],
        )
        with self.assertRaisesRegex(ValueError, "Sound Studio input"):
            ui.translate_studio(b"unrecognized")


if __name__ == "__main__":
    unittest.main()
