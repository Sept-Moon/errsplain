"""词库加载与用户词库环境变量覆盖测试。"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from errsplain import database


class TestUserDataOverride(unittest.TestCase):
    def test_env_points_to_custom_user_entries(self):
        raw = {
            "entries": [
                {
                    "id": "custom-demo-error",
                    "category": "general",
                    "title": "自定义报错",
                    "patterns": ["custom demo error"],
                    "meaning": "这是用户词库里的示例词条。",
                }
            ]
        }
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "entries.json"
            path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            with patch.dict(os.environ, {"ERRSPLAIN_USER_DATA": str(path)}, clear=False):
                entries, overrides = database.load_entries_with_overrides(
                    validate_builtin=False
                )
        ids = {e.id for e in entries}
        self.assertIn("custom-demo-error", ids)
        self.assertEqual(overrides, [])

    def test_blank_env_falls_back_to_default_path(self):
        with patch.dict(os.environ, {"ERRSPLAIN_USER_DATA": "   "}, clear=False):
            self.assertEqual(database._user_data_path(), database._USER_DATA)

    def test_no_user_data_env_disables_user_entries(self):
        raw = {
            "entries": [
                {
                    "id": "custom-disabled-error",
                    "category": "general",
                    "title": "自定义报错",
                    "patterns": ["custom disabled error"],
                    "meaning": "这条不应该被加载。",
                }
            ]
        }
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "entries.json"
            path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            with patch.dict(
                os.environ,
                {"ERRSPLAIN_USER_DATA": str(path), "ERRSPLAIN_NO_USER_DATA": "1"},
                clear=False,
            ):
                entries, overrides = database.load_entries_with_overrides(
                    validate_builtin=False
                )
        ids = {e.id for e in entries}
        self.assertNotIn("custom-disabled-error", ids)
        self.assertEqual(overrides, [])

    def test_invalid_utf8_user_entries_raise_dataset_error(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "entries.json"
            path.write_bytes(b"\xff\xfe\x80\x81 not utf8")
            with patch.dict(os.environ, {"ERRSPLAIN_USER_DATA": str(path)}, clear=False):
                with self.assertRaises(database.DatasetError) as ctx:
                    database.load_entries_with_overrides(validate_builtin=False)
        self.assertIn("UTF-8", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
