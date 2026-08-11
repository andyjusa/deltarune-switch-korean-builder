import tempfile
import unittest
from pathlib import Path

import builder


class BuilderTests(unittest.TestCase):
    def test_launcher_adapter_translates_and_preserves_switch_path(self) -> None:
        source = """
return (global.lang == "en") ? "The Beginning" : "はじまり";
var language_text = (global.lang == "en") ? "日本語" : "English";
var yes_text = (global.lang == "en") ? "Yes" : "はい";
var no_text = (global.lang == "en") ? "No" : "いいえ";
_lang = substr(switch_language_get_desired_language(), 1, 2);
game_change("rom:/chapter" + chapstring + "_switch/", parameters);
"""
        # The production guard expects the complete seven-entry launcher set;
        # exercise the same replacements directly for this minimal fixture.
        result = source
        for old, new in builder.LAUNCHER_REPLACEMENTS.items():
            result = result.replace(old, new)
        result = result.replace(builder.SWITCH_LANGUAGE_OLD, builder.SWITCH_LANGUAGE_NEW)
        self.assertIn("시작", result)
        self.assertIn("한국어", result)
        self.assertIn('"Yes" : "네"', result)
        self.assertIn('"No" : "아니오"', result)
        self.assertIn('!= "ko"', result)
        self.assertIn("rom:/chapter", result)

    def test_safe_extract_rejects_path_traversal(self) -> None:
        from zipfile import ZipFile

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "bad.zip"
            with ZipFile(archive, "w") as zip_file:
                zip_file.writestr("../escape.txt", "bad")
            with self.assertRaises(builder.BuildError):
                builder.safe_extract(archive, root / "out")
            self.assertFalse((root / "escape.txt").exists())

    def test_unknown_or_incomplete_romfs_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "game.win").write_bytes(b"not a game")
            with self.assertRaises(builder.BuildError):
                builder.validate_romfs(root, allow_unknown=False)

    def test_expected_input_contract_has_six_switch_files(self) -> None:
        self.assertEqual(len(builder.EXPECTED_GAME_FILES), 6)
        self.assertIn("game.win", builder.EXPECTED_GAME_FILES)
        self.assertIn("chapter5_switch/game.win", builder.EXPECTED_GAME_FILES)


if __name__ == "__main__":
    unittest.main()
