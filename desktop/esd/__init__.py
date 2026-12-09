"""报错翻译 桌面版。

一个纯离线的 Windows 小工具：把 IDE、终端、网页里的报错翻成人话。
词库与匹配引擎直接复用 errsplain（命令行版），两边判断完全一致。
"""

from errsplain import __version__ as __version__
