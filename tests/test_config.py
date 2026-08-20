from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from opls.config import DEFAULT_BINDINGS, ensure_config, load_config


class ConfigTests(unittest.TestCase):
    def test_writes_default_and_loads_bindings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            ensure_config(path)
            self.assertTrue(path.exists())

            config = load_config(path)
            self.assertEqual(config.bindings["save"], DEFAULT_BINDINGS["save"])
            self.assertEqual(config.editor.sidebar_width, 28)
            self.assertFalse(config.editor.zen_on_start)

    def test_overrides_bindings_and_editor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text(
                """
[editor]
sidebar_width = 40
soft_wrap = true
zen_on_start = true

[bindings]
save = "ctrl+alt+s"
quit = "ctrl+x"
unknown_action = "ctrl+z"
""".strip(),
                encoding="utf-8",
            )
            config = load_config(path)
            self.assertEqual(config.editor.sidebar_width, 40)
            self.assertTrue(config.editor.soft_wrap)
            self.assertTrue(config.editor.zen_on_start)
            self.assertEqual(config.bindings["save"], "ctrl+alt+s")
            self.assertEqual(config.bindings["quit"], "ctrl+x")
            self.assertNotIn("unknown_action", config.bindings)
            self.assertEqual(config.bindings["zen"], DEFAULT_BINDINGS["zen"])


if __name__ == "__main__":
    unittest.main()
