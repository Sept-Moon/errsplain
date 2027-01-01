"""项目元数据一致性测试：pyproject、包内版本、CLI 入口与许可证。"""

import pathlib
import unittest

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.9/3.10 无 tomllib；CI 主测 3.11+，旧版跳过
    tomllib = None

ROOT = pathlib.Path(__file__).resolve().parents[1]


@unittest.skipUnless(tomllib is not None, "需要 Python 3.11+ 的 tomllib")
class TestProjectMetadata(unittest.TestCase):
    def setUp(self):
        with (ROOT / "pyproject.toml").open("rb") as fh:
            self.meta = tomllib.load(fh)
        self.project = self.meta["project"]

    def test_version_matches_package(self):
        import errsplain

        self.assertEqual(self.project["version"], errsplain.__version__)

    def test_python_classifiers_cover_runtime_floor(self):
        classifiers = self.project["classifiers"]
        self.assertIn("Programming Language :: Python :: 3.14", classifiers)
        self.assertIn("Programming Language :: Python :: 3.9", classifiers)
        self.assertIn("Operating System :: OS Independent", classifiers)

    def test_console_scripts(self):
        scripts = self.project["scripts"]
        self.assertEqual(scripts["errsplain"], "errsplain.cli:main")
        self.assertEqual(scripts["es"], "errsplain.cli:main")

    def test_readme_and_license_exist(self):
        self.assertTrue((ROOT / self.project["readme"]).is_file())
        self.assertEqual(self.project["license"], "MIT")
        self.assertTrue((ROOT / "LICENSE").is_file())

    def test_package_data_keeps_entries_and_typing_marker(self):
        self.assertIn("data/*.json", self.meta["tool"]["setuptools"]["package-data"]["errsplain"])
        self.assertTrue((ROOT / "errsplain" / "data" / "entries.json").is_file())


if __name__ == "__main__":
    unittest.main()
