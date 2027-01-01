"""命令抽取与 commands 字段的护栏。

「一键复制」给出去的命令必须能原样跑，所以这里既防漏抽（该给命令的没给），
也防误抽（把代码片段、SQL 语句当成命令给出去）。
"""

import unittest

from errsplain import cli, models
from errsplain.database import load_entries
from errsplain.matcher import Match
from errsplain.models import Entry, extract_commands, validate_entry


def 造词条(**kw) -> Entry:
    默认 = {
        "id": "test-cmd",
        "category": "linux",
        "title": "标题",
        "patterns": ("some unique error text",),
        "meaning": "解释",
        "causes": (),
        "fixes": (),
        "tags": (),
        "note": "",
    }
    默认.update(kw)
    return Entry(**默认)


def 原始(**kw) -> dict:
    默认 = {
        "id": "test-cmd",
        "category": "linux",
        "title": "标题",
        "patterns": ["some unique error text"],
        "meaning": "解释",
    }
    默认.update(kw)
    return 默认


class TestExtractCommands(unittest.TestCase):
    def test_抽到真命令(self):
        self.assertEqual(
            extract_commands(["先看盘：`df -h`，再看 inode：`df -i`"]),
            ("df -h", "df -i"),
        )

    def test_代码与SQL不算命令(self):
        self.assertEqual(
            extract_commands(
                [
                    "判空：`if (x != null)`",
                    "查表：`SHOW TABLES`",
                    "更新：`UPDATE t SET a = 1`",
                    "声明：`let mut x = 1`",
                    "循环：`for 元素 in 列表`",
                ]
            ),
            (),
        )

    def test_光有命令名没有参数不算(self):
        self.assertEqual(extract_commands(["用 `git` 看看"]), ())

    def test_保序去重(self):
        self.assertEqual(
            extract_commands(["`mvn -v`", "再 `mvn -v`", "`mvn clean`"]),
            ("mvn -v", "mvn clean"),
        )

    def test_相对路径命令也认(self):
        self.assertEqual(
            extract_commands(["跑 `./gradlew --stop`"]), ("./gradlew --stop",)
        )

    def test_超长片段不抽(self):
        self.assertEqual(extract_commands(["`pip install " + "x" * 300 + "`"]), ())


class TestProseCommands(unittest.TestCase):
    """正文里没加反引号的裸命令：能抽的要抽到，被占位符截断的一律不给。"""

    def test_正文里的裸命令也抽(self):
        self.assertEqual(extract_commands(["查看占用：df -h 看磁盘"]), ("df -h",))

    def test_句读粘在词尾会剥掉(self):
        self.assertEqual(extract_commands(["先看盘：df -h, 再看 inode"]), ("df -h",))

    def test_点号是参数不是句号(self):
        self.assertEqual(extract_commands(["直接格式化：black ."]), ("black .",))

    def test_被中文占位符截断的一律拒收(self):
        for 文本 in (
            "看端口：netstat -ano | findstr 端口号",
            "装包：pip install 包名",
            "加权限：chmod +x 文件",
            "改属主：chown www-data 目录",
            "跑测试：go test -run 用例名",
            "查网页：curl -v 网址",
            '看配置：git config --global user.name "名字"',
            "带路径：java -cp ...",
        ):
            with self.subTest(文本=文本):
                self.assertEqual(extract_commands([文本]), ())

    def test_含加号的编译器命令也抽(self):
        # g++ / clang++ 命令头里的 + 是字面字符；拼进正则时必须转义，
        # 否则在 Python 3.9 的正则引擎里会被当成重复量词（multiple repeat）。
        self.assertEqual(
            extract_commands(["编译：g++ main.cpp -o main 运行"]),
            ("g++ main.cpp -o main",),
        )
        self.assertEqual(
            extract_commands(["编译：clang++ app.cpp -std=c++17"]),
            ("clang++ app.cpp -std=c++17",),
        )

    def test_赋值语句不是命令(self):
        self.assertEqual(extract_commands(["用 df = df.reset_index(drop=True) 去重"]), ())

    def test_占位符词拒收(self):
        self.assertEqual(extract_commands(["curl -i URL 看响应"]), ())

    def test_h开关按命令区分(self):
        # df 的 -h 是「人类可读」，不吃参数；psql 的 -h 是主机名，后面被吃掉就是残缺命令
        self.assertEqual(extract_commands(["看盘：df -h 看磁盘"]), ("df -h",))
        self.assertEqual(extract_commands(["连库：psql -h 主机名"]), ())

    def test_反引号里的中文占位不抽(self):
        # 反引号片段以前原样收，结果把 `pip install 包名` 这种跑不通的占位当命令给出
        for 文本 in (
            "装包：`pip install 包名`",
            "装指定版本：`pip install <包名>==<版本号>`",
            "装插件：`npm install -D eslint-plugin-xxx`",
            "改远端：`git remote set-url origin <仓库地址>`",
            "克隆：`git clone <仓库地址> 新文件夹名`",
            "看脚本：`dos2unix 脚本.sh`",
        ):
            with self.subTest(文本=文本):
                self.assertEqual(extract_commands([文本]), ())

    def test_合法比较参数与尾斜杠不被误杀(self):
        self.assertEqual(
            extract_commands(["装旧版：`pip install \"xlrd<2\"`"]),
            ('pip install "xlrd<2"',),
        )
        self.assertEqual(
            extract_commands(["装依赖：`conda install 'pkg>=1.2'`"]),
            ("conda install 'pkg>=1.2'",),
        )
        self.assertEqual(
            extract_commands(["重挂根目录：`mount -o remount,rw /`"]),
            ("mount -o remount,rw /",),
        )

    def test_行首终端提示符被剥离(self):
        self.assertEqual(
            extract_commands(["在终端执行：`$ pip install requests`"]),
            ("pip install requests",),
        )
        self.assertEqual(
            extract_commands(["管理员执行：`# apt update`"]),
            ("apt update",),
        )

    def test_模式里的_NUL_被拒绝(self):
        bad = 原始()
        bad["patterns"] = ["bad\x00pattern"]
        self.assertIn("patterns 中不能有空字符串", validate_entry(bad))


class TestEntryCommands(unittest.TestCase):
    def test_显式_commands_优先(self):
        e = 造词条(fixes=("用 `df -h` 看盘",), commands=("pip install -e .",))
        self.assertEqual(e.runnable_commands(), ("pip install -e .",))

    def test_没写_commands_就抽(self):
        self.assertEqual(造词条(fixes=("用 `df -h` 看盘",)).runnable_commands(), ("df -h",))

    def test_抽不到就空(self):
        self.assertEqual(造词条(fixes=("改配置文件",)).runnable_commands(), ())

    def test_from_dict_读_commands(self):
        e = Entry.from_dict(原始(commands=["pip install -e ."]))
        self.assertEqual(e.commands, ("pip install -e .",))

    def test_from_dict_缺_commands_也合法(self):
        self.assertEqual(Entry.from_dict(原始()).commands, ())


class TestValidateCommands(unittest.TestCase):
    def test_合法(self):
        self.assertEqual(validate_entry(原始(commands=["df -h"])), [])

    def test_非数组(self):
        self.assertIn("commands 必须是数组", validate_entry(原始(commands="df -h")))

    def test_空字符串(self):
        self.assertIn(
            "commands 的元素必须是非空字符串", validate_entry(原始(commands=["  "]))
        )

    def test_非字符串(self):
        self.assertIn(
            "commands 的元素必须是非空字符串", validate_entry(原始(commands=[1]))
        )


class TestBuiltinDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.by_id = {e.id: e for e in load_entries(include_user=False)}

    def test_已知词条能抽到命令(self):
        self.assertIn("df -h", self.by_id["linux-no-space-left"].runnable_commands())

    def test_不该给命令的词条保持为空(self):
        self.assertEqual(self.by_id["sql-update-same-table"].runnable_commands(), ())

    def test_抽出来的命令不带中文标点(self):
        坏 = [
            (e.id, c)
            for e in self.by_id.values()
            for c in e.runnable_commands()
            if any(ch in c for ch in "，。；：、")
        ]
        self.assertEqual(坏, [], f"命令里混进了中文标点，复制出去跑不通: {坏}")

    def test_每条命令至少两个词(self):
        坏 = [
            (e.id, c)
            for e in self.by_id.values()
            for c in e.runnable_commands()
            if len(c.split()) < 2
        ]
        self.assertEqual(坏, [], f"这些不是完整命令: {坏}")

    def test_抽出来的命令没有残缺尾巴(self):
        允许 = {"su -"}  # 切到 root 的登录 shell，结尾那个横杠是命令的一部分
        坏 = [
            (e.id, c)
            for e in self.by_id.values()
            for c in e.runnable_commands()
            if c not in 允许
            and (
                c.endswith(("...", "…", ",", ";", ":", "=", "-", "|", "&", "(", "[", "{"))
                or c.count('"') % 2
                or c.count("'") % 2
            )
        ]
        self.assertEqual(坏, [], f"这些命令的尾巴是残缺的，复制出去跑不通: {坏}")

    def test_命令里没有中文占位或尖括号占位(self):
        import re

        坏 = [
            (e.id, c)
            for e in self.by_id.values()
            for c in e.runnable_commands()
            if re.search(r"[\u4e00-\u9fff]", c)
            or re.search(r"<[^<>\s]*>", c)
            or "xxx" in c.lower()
        ]
        self.assertEqual(坏, [], f"命令里还有占位符，复制出去跑不通: {坏}")

    def test_显式_commands_都是具体示例(self):
        self.assertEqual(
            self.by_id["mysql-no-database-selected"].runnable_commands(),
            ("SHOW DATABASES", "USE demo"),
        )
        self.assertEqual(
            self.by_id["mysql-field-no-default"].runnable_commands(),
            ("DESC users",),
        )
        self.assertEqual(
            self.by_id["sql-duplicate-column"].runnable_commands(),
            ("SHOW COLUMNS FROM users",),
        )
        self.assertIn(
            "git remote set-url origin https://github.com/user/repo.git",
            self.by_id["git-remote-origin-exists"].runnable_commands(),
        )


class TestPromptPrefixes(unittest.TestCase):
    def test_multiline_or_nul_commands_rejected_by_validate(self):
        raw = {
            "id": "test-multiline-cmd",
            "category": "general",
            "title": "标题",
            "patterns": ["some unique error text"],
            "meaning": "解释",
            "commands": ["pip install a\npip install b"],
        }
        errors = validate_entry(raw)
        self.assertTrue(any("单行" in e for e in errors))
        raw["commands"] = ["pip install a\x00b"]
        self.assertTrue(any("单行" in e for e in validate_entry(raw)))

    def test_from_dict_strips_command_whitespace(self):
        entry = Entry.from_dict(
            {
                "id": "test-strip-cmd",
                "category": "general",
                "title": "标题",
                "patterns": ["some unique error text"],
                "meaning": "解释",
                "commands": ["  pip install requests  "],
            }
        )
        self.assertEqual(entry.runnable_commands(), ("pip install requests",))

    def test_looks_runnable_rejects_empty_and_whitespace_only(self):
        self.assertFalse(models._looks_runnable(""))
        self.assertFalse(models._looks_runnable("   "))
        self.assertTrue(models._looks_runnable("pip install requests"))

    def test_runnable_commands_filters_unsafe_direct_values(self):
        entry = Entry(
            id="test-direct-cmd",
            category="general",
            title="标题",
            patterns=("some unique error text",),
            meaning="解释",
            fixes=("运行 `pip install requests`",),
            commands=("pip install a", "pip install a", "  ", "a\nb", "x\x00y", " pip install b "),
        )
        self.assertEqual(entry.runnable_commands(), ("pip install a", "pip install b"))

    def test_leading_env_assignment_command_still_extracted(self):
        cmds = extract_commands(
            (
                "运行 `NODE_OPTIONS=--openssl-legacy-provider npm run build` 重新打包",
                "或者 `FOO=1 HTTPS_PROXY=http://127.0.0.1:7890 curl https://example.com`",
                "纯赋值 `FOO=1 BAR=2` 不算命令",
            )
        )
        self.assertEqual(
            cmds,
            (
                "NODE_OPTIONS=--openssl-legacy-provider npm run build",
                "FOO=1 HTTPS_PROXY=http://127.0.0.1:7890 curl https://example.com",
            ),
        )
        self.assertEqual(models._command_head(["FOO=1", "BAR=2"]), "")
        self.assertEqual(models._command_head(["FOO=1", "./npm", "run"]), "npm")

    def test_powershell_and_repl_prompts_stripped(self):
        fixes = (
            "在 PowerShell 里执行 `PS C:\\Users\\demo> python -m pip install requests`",
            "或者 `PS> pip list`",
            "REPL 里 `>>> pip install flask`",
            "CMD 里 `C:\\> python --version`",
            "Linux 里 `$ df -h`",
        )
        self.assertEqual(
            extract_commands(fixes),
            (
                "python -m pip install requests",
                "pip list",
                "pip install flask",
                "python --version",
                "df -h",
            ),
        )

    def test_drive_path_argument_without_prompt_untouched(self):
        commands = extract_commands(("直接运行 `python C:\\dir\\script.py`",))
        self.assertEqual(commands, ("python C:\\dir\\script.py",))


class TestCliRender(unittest.TestCase):
    def test_to_dict_includes_runnable_commands(self):
        m = Match(
            entry=造词条(fixes=("在终端运行 `pip install requests`",)),
            score=0.9,
            reasons=(),
        )
        self.assertEqual(cli._to_dict(m)["commands"], ["pip install requests"])
    def test_四种版式都带命令(self):
        m = Match(entry=造词条(fixes=("看盘：`df -h`",)), score=0.9, reasons=())
        for style in cli.STYLES:
            out = cli._render_match(m, cli.Palette(False), style=style)
            self.assertIn("df -h", out, f"版式 {style} 没渲染命令")
            self.assertIn("命令", out, f"版式 {style} 没有命令标签")

    def test_没命令就不渲染命令块(self):
        m = Match(entry=造词条(fixes=("改配置文件",)), score=0.9, reasons=())
        for style in cli.STYLES:
            self.assertNotIn("命令", cli._render_match(m, cli.Palette(False), style=style))


if __name__ == "__main__":
    unittest.main()
