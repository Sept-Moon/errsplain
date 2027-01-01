"""匹配引擎：把用户贴进来的报错，匹配到最相关的词条。

设计原则：
1. 纯标准库，零依赖。
2. 分层打分：原文精确包含 > 高信息量模式命中 > 模糊相似度。
3. 可解释：返回每条命中的得分与理由，方便调试词条质量。
4. 快：词条的归一化结果缓存起来，查询时不做重复计算；
   关键词零重合时跳过昂贵的序列比对。
"""

from __future__ import annotations

import math
import re
from difflib import SequenceMatcher
from functools import lru_cache
from typing import NamedTuple

from .models import Entry, normalize

# 这些词在报错里几乎人人都有，区分度低，降权处理。
_STOPWORDS = frozenset(
    "error err fail failed failure exception warning warn fatal info the a an to of in on "
    "for from at by is are was were be been being with and or not no it its this that "
    "file line code command process exit status".split()
)

# 报错里常见的「噪声」：路径、时间戳、十六进制地址、数字 ID。
# 匹配前保留它们无妨，但对模糊比对会拉低分数，这里选择性剥离用于相似度计算。
_NOISE_RE = re.compile(
    r"(?:"
    r"/[^\s:'\"()]+|"          # unix 路径
    r"[A-Za-z]:\\[^\s:'\"()]+|"  # windows 路径
    r"\b0x[0-9a-fA-F]+\b|"     # 十六进制地址
    r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}[^\s]*|"  # 时间戳
    r"\b\d+\b"                 # 纯数字
    r")"
)

# 中日韩统一表意文字。中文没有空格分词，`_tokens` 的 [a-z0-9_]+ 一个也抓不到，
# 所以这里单独按「双字组（bigram）」切分，专门用于中文查询。
_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+")

# 中文双字组的重合度换算成得分的基准：jaccard 达到 0.5 即视为满分信号。
_CJK_FULL_JACCARD = 0.5
_CJK_MAX_BONUS = 0.55

# 短查询的标签覆盖补偿：查询的双字组不超过这个数、并且全部落在词条的 tags 上时，
# 额外给一档分（见 `_score_entry` 里 2b 的注释）。权重不到 1，是为了让它低于
# 真正的原文命中（0.62）——标签覆盖只是"这词条确实把这件事当关键词写着"，
# 不是"这词条就是答案"。
_CJK_COVER_MAX_TOKENS = 3
_CJK_COVER_WEIGHT = 0.8

# 中文泛词：几乎每条词条的标题里都会出现，留住它们只会让所有条目一起涨分。
# 这份表是按基准用例（20 条中文查询）调出来的，加词之前请先跑 tests/test_cjk.py。
_CJK_STOPWORDS = frozenset(
    {
        "报错", "错误", "失败", "问题", "无法", "不能", "导致",
        "出现", "一个", "这个", "什么", "怎么", "解决",
    }
)

# 原文命中的长度加权：同一行报错里，专用长 pattern 应当压过通用短 pattern。
# 典型场景：`OutOfMemoryError` 是 `java.lang.OutOfMemoryError: Java heap space`
# 的前缀，短 pattern 对每种变体都命中，只有带上冒号后缀的长 pattern 才说明
# 它真的认出了这一种。12 字以内视为通用前缀不给分，40 字封顶。
# 只作用于原文精确/紧凑命中，模糊相似度不参与，避免抬高召回造成误命中。
_SPEC_MIN_LEN = 12
_SPEC_FULL_LEN = 40
_SPEC_MAX_BONUS = 0.10

# 上下文加成分：当前目录的技术栈和词条分类对得上时给的额外分数。
# 只在「已经通过门槛」的候选之间调序用，所以故意给得很小——它压不过一次原文
# 命中（0.62），只在两条本来就差不多的时候把更贴合项目的那条推上去。
_CONTEXT_BONUS = 0.06
_CONTEXT_REASON = "贴合当前目录的技术栈"

# 锚定 pattern 的前缀：`^端口被占用` 表示「整句就是这五个字」才命中，
# 而不是「句子里出现过这五个字」。用来收「只说结果、没说平台」的说法——
# 裸的『端口被占用』该给跨平台排查思路，不能因为某条 Windows 词条写了这几个字
# 就把 Windows 的命令塞给所有人；而『Spring 端口被占用』这种带上下文的句子
# 仍然交给 Spring 那条。子串匹配做不到这个区分，只能整句锚定。
_ANCHOR = "^"
_ANCHOR_BONUS = 0.06


# 置信度展示映射（与排序/门槛使用的原始 score 解耦）：
# 原始 score 里原文精确命中会同时叠加模糊相似与关键词分，导致 12 字以内的短
# pattern（甚至错误码/口语别名）也大面积越过 0.75；反过来，长 pattern 的纯原文
# 精确命中原始分最高只有 0.62 + 0.10 = 0.72，卡在高置信度线下方。
# 因此置信度只按「是否存在原文精确命中 + pattern 具体度」给出：
#   - 原文精确命中且 pattern_len > _SPEC_MIN_LEN（12 字）：视为长而具体，进入高置信度；
#     13 字给 0.78 起步，40 字及以上 0.96 封顶；
#   - 短 pattern 精确命中、口语别名命中：中置信度，0.56（别名/零长度）~0.74（12 字）；
#   - 非精确（关键词/标签/模糊）候选：沿用原始 score，但封顶 0.74，保留低/中分档。
# 该映射只影响 confidence / confidence_score 的展示，不参与匹配、门槛、排序和 miss guard。
_CONFIDENCE_HIGH = 0.75
_CONFIDENCE_MID = 0.45
_CONFIDENCE_MEDIUM_CAP = 0.74
_CONFIDENCE_SHORT_BASE = 0.56
_CONFIDENCE_SHORT_SPAN = 0.18
_CONFIDENCE_SPEC_FLOOR = 0.78
_CONFIDENCE_SPEC_SPAN = 0.18


def _calibrated_confidence_score(score: float, exact: bool, pattern_len: int) -> float:
    """把原始排序分换算为置信度展示分，规则见上方常量注释。"""
    if exact and pattern_len > _SPEC_MIN_LEN:
        span = (min(pattern_len, _SPEC_FULL_LEN) - _SPEC_MIN_LEN) / (
            _SPEC_FULL_LEN - _SPEC_MIN_LEN
        )
        return min(1.0, _CONFIDENCE_SPEC_FLOOR + _CONFIDENCE_SPEC_SPAN * span)
    if exact:
        span = min(pattern_len, _SPEC_MIN_LEN) / _SPEC_MIN_LEN
        return min(
            _CONFIDENCE_MEDIUM_CAP,
            _CONFIDENCE_SHORT_BASE + _CONFIDENCE_SHORT_SPAN * span,
        )
    return min(max(score, 0.0), _CONFIDENCE_MEDIUM_CAP)


class Match(NamedTuple):
    """一次匹配结果。"""

    entry: Entry
    score: float
    reasons: tuple[str, ...]
    # 是否命中了词条的原文片段（含 `.*` 通配）。命中的结果不受阈值过滤，
    # 因为它已经是比分数更硬的证据。由 `_score_entry` 在打分时顺手记下，
    # 避免调用方为了这一位信息把全部 pattern 再遍历一遍。
    exact: bool = False
    # 中文双字组里，命中的那几个有多少落在 tags 上（而不是标题上）。
    # 同分时用它排序：tags 是人工维护的关键词，标题是会偶然撞词的叙述句。
    tag_hits: int = 0
    # 命中得最狠的那条 pattern 有多少字符。同分时用它排序：
    # `undefined reference to` 与 `undefined reference to `_sbrk'` 都会被判成
    # 完整命中而拿到同一个原文分，但后者把整行都解释干净了，更该排在前面。
    pattern_len: int = 0
    # 这条是不是靠「当前目录的技术栈」加过分。同分桶时它优先，
    # 否则 0.06 的加分偶尔会落进和对手同一个 0.01 分桶里被吞掉。
    context: bool = False

    @property
    def confidence_score(self) -> float:
        """置信度展示分（0~1）；排序仍用原始 ``score``。"""
        return _calibrated_confidence_score(self.score, self.exact, self.pattern_len)

    @property
    def confidence(self) -> str:
        conf = self.confidence_score
        if conf >= _CONFIDENCE_HIGH:
            return "高"
        if conf >= _CONFIDENCE_MID:
            return "中"
        return "低"


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9_]+", text)
    return {w for w in words if w and w not in _STOPWORDS and len(w) > 1}


def _strip_noise(text: str) -> str:
    return _NOISE_RE.sub(" ", text)


def _cjk_tokens(text: str) -> set[str]:
    """按双字组切分中文片段，得到可与英文关键词同样比对的特征集合。

    选择 bigram 而不是单字：单字（"内""存""权""限"）在任何中文句子里都极易撞上，
    会让所有词条都微弱命中；双字组（"内存""权限""占用"）才具备区分度。
    单字成段时保留该字，避免"我"这类单字查询被直接丢弃。
    """
    tokens: set[str] = set()
    for segment in _CJK_RE.findall(text):
        if len(segment) == 1:
            tokens.add(segment)
            continue
        for i in range(len(segment) - 1):
            tokens.add(segment[i : i + 2])
    return tokens


# ------------------------------------------------------------------ 词条缓存
# Entry 是 frozen dataclass（可哈希），所以可以安全地按词条缓存预处理结果。
# 这样每次查询只需归一化用户输入，不再重复归一化全部词条。


@lru_cache(maxsize=4096)
def _pattern_regex(pn: str) -> re.Pattern[str] | None:
    """把含 `.*` 通配的 pattern 编译成正则；纯字面 pattern 返回 None。

    词库里写 `Swap file .* already exists` 这类带通配的片段更自然，
    若按字面匹配则永远命中不了。这里把 `.*` 当作「任意字符（限长）」处理，
    其余字符全部转义，避免用户写的正则元字符引发意外或 ReDoS。
    """
    if ".*" not in pn:
        return None
    body = ".{0,80}".join(re.escape(part) for part in pn.split(".*"))
    try:
        return re.compile(body)
    except re.error:  # 理论上不会发生（已全转义），保险起见
        return None


@lru_cache(maxsize=4096)
def _patterns_index(
    entry: Entry,
) -> tuple[tuple[str, str, str, re.Pattern[str] | None, bool], ...]:
    """把词条的所有 pattern 预处理一次，匹配时不再重复归一化/查 lru_cache。

    每项是 (归一化文本, 锚定比较目标, 去空格紧凑版, 通配正则或 None, 是否锚定)。
    """
    out: list[tuple[str, str, str, re.Pattern[str] | None, bool]] = []
    for raw in entry.patterns:
        pn = normalize(raw)
        if not pn:
            continue
        if pn.startswith(_ANCHOR):
            out.append((pn, pn[len(_ANCHOR):], "", None, True))
        else:
            out.append((pn, "", pn.replace(" ", ""), _pattern_regex(pn), False))
    return tuple(out)


# 口语别名（entry.aliases）：2~3 个字的中文说法，短于 pattern 的长度下限
# （词库要求 pattern 归一化后 ≥4 字符），但学生就是这么打的——"段错误""死循环"
# "空指针"。别名按原文命中给分，但只在查询几乎就是这条别名时才生效：多带上下文
# 的长查询（"Scanner 死循环"）交给 pattern 和标签，免得通用别名把具体问题接管。
# 允许的余量：查询比别名多出不超过 2 个字符（"段错误了""报段错误"也算）。
_ALIAS_SLACK = 2


@lru_cache(maxsize=4096)
def _norm_aliases(entry: Entry) -> tuple[str, ...]:
    return tuple(a for a in (normalize(x) for x in entry.aliases) if a)


@lru_cache(maxsize=4096)
def _clean_patterns(entry: Entry) -> tuple[str, ...]:
    # 锚定 pattern（`^` 开头，见 `_ANCHOR`）只做整句比较，不参与模糊比对：
    # 拿「端口被占用」这类短语去和别的词条做序列比对，会凭空造出一堆相似分。
    # 判断必须用 normalize 之后的文本，和 `_patterns_index` 保持一致：词库里
    # 若有带前导空白的「 ^短语」，归一化后同样应按锚定处理，不能漏进模糊比对。
    out: list[str] = []
    for p in entry.patterns:
        pn = normalize(_strip_noise(p))
        if pn and not pn.startswith(_ANCHOR):
            out.append(pn)
    return tuple(out)


@lru_cache(maxsize=4096)
def _entry_tokens(entry: Entry) -> frozenset[str]:
    return frozenset(_tokens(entry.searchable_text()))


@lru_cache(maxsize=4096)
def _entry_cjk(entry: Entry) -> frozenset[str]:
    """词条的中文特征：tags + title，并剔除到处都有的泛词双字组。

    只用 tags 不够——188 条词条的 tags 里一个中文词都没有，中文查询会全部落空
    （实测基准只有 9/20 命中）。title 是中文写的一句话说明，覆盖面最广。

    但 title 里也混着"错误""失败""无法"这类在任何条目里都成立的词，直接切进来
    会让分母膨胀、区分度塌陷。所以维护一张泛词表按双字组剔除。

    meaning 仍然排除：它是整段中文解释，长度是 title 的五六倍，噪声远大于信息。
    """
    raw = " ".join(entry.tags) + " " + entry.title
    return frozenset(t for t in _cjk_tokens(raw) if t not in _CJK_STOPWORDS)


@lru_cache(maxsize=4096)
def _entry_cjk_tags(entry: Entry) -> frozenset[str]:
    """只要 tags 里的中文特征，用于同分时的次序判断（见 `Match.tag_hits`）。"""
    raw = " ".join(entry.tags)
    return frozenset(t for t in _cjk_tokens(raw) if t not in _CJK_STOPWORDS)


def _score_entry(
    query_norm: str,
    query_compact: str,
    query_clean: str,
    query_tokens: set[str],
    query_cjk: set[str],
    entry: Entry,
    fuzzy_matcher: SequenceMatcher,
) -> Match | None:
    """对单条词条打分。返回 None 表示完全不相关。"""
    reasons: list[str] = []
    score = 0.0

    # 1) 原文片段精确命中 —— 最强的信号
    #    这里不 break，要把命中的最长 pattern 长度一并记下来给同分排序用：
    #    一行 `undefined reference to `_sbrk'` 同时命中通用词条的前缀 pattern
    #    和专用词条的整行 pattern，两者原文分相同，但后者才解释得干净。
    best_pattern = 0.0
    best_len = 0
    anchored = False
    for pn, target, compact, rx, is_anchor in _patterns_index(entry):
        # 锚定 pattern：只有整句等于它才算命中（见 `_ANCHOR`）
        if is_anchor:
            if query_norm == target:
                best_pattern = 1.0
                best_len = max(best_len, len(target))
                anchored = True
            continue
        if pn in query_norm:
            best_pattern = 1.0
            best_len = max(best_len, len(pn))
            continue
        if compact in query_compact:
            best_pattern = max(best_pattern, 0.92)
            best_len = max(best_len, len(pn))
            continue
        # 带 .* 通配的 pattern（如 "Swap file .* already exists"）
        if rx is not None and rx.search(query_norm):
            best_pattern = max(best_pattern, 0.95)
            best_len = max(best_len, len(pn))
    if best_pattern:
        score += 0.62 * best_pattern
        reasons.append("报错原文命中")
        # 命中的 pattern 越长，说明它描述的越不是一个大类，而是这一种具体报错。
        if best_pattern == 1.0 and best_len > _SPEC_MIN_LEN:
            span = min(best_len, _SPEC_FULL_LEN) - _SPEC_MIN_LEN
            score += _SPEC_MAX_BONUS * span / (_SPEC_FULL_LEN - _SPEC_MIN_LEN)
        # 整句锚定比「句子里出现过」更硬：这句话就是冲着这条词条写的。
        # 给一档小分，压过中文标签撞出来的零星重合（0.02~0.05），
        # 又不足以撼动真正的长 pattern。
        if anchored:
            score += _ANCHOR_BONUS
            reasons.append("整句就是这条说法")

    # 1b) 口语别名命中。和原文命中同分，但只认「查询几乎就是这条别名」的情况，
    #     长查询留给 pattern 与标签（规则见 `_ALIAS_SLACK` 上方的注释）。
    best_alias = False
    for an in _norm_aliases(entry):
        if an in query_norm and len(query_compact) <= len(an.replace(" ", "")) + _ALIAS_SLACK:
            best_alias = True
            break
    if best_alias:
        score += 0.62
        reasons.append("口语说法命中")

    # 2) 关键词重叠（Jaccard），带停用词过滤
    entry_tokens = _entry_tokens(entry)
    overlap = 0
    if entry_tokens and query_tokens:
        overlap = len(query_tokens & entry_tokens)
        if overlap:
            jaccard = overlap / len(query_tokens | entry_tokens)
            score += 0.24 * jaccard
            if jaccard >= 0.12:
                reasons.append(f"{overlap} 个关键词吻合")

    # 2b) 中文特征重叠。中文查询没有英文 token 可用，这里用双字组与标签比对。
    #     换算方式：jaccard 到 0.5 就算满信号（0.55 分），再往上不再加分，
    #     免得"端口被占用"这类短句因为标签少而虚高。
    #     试过 Dice 系数，它对一侧极小的集合过于宽容——"文件被占用"会被
    #     "端口被占用"抢走，基准 Top1 从 17/20 掉到 13/20，所以保留 Jaccard。
    #     也试过把命中标签的双字组按两次计入分子，能修好"认证失败"，但
    #     "文件被占用"被推到 nginx、"权限被拒绝"让位给 win-access-denied，
    #     基准 Top1 跌到 15/20，故放弃；标签命中只用于同分排序。
    #     已知取舍：裸短语"认证失败"首选是标题恰含该词的 k8s-x509-cert（0.44），
    #     不是 mongo-auth-failed（0.37）。改过 k8s 那条的标题措辞，结果
    #     "HTTP 407 代理认证失败"顶上来、连"kubectl 认证失败"都被 407 接管，
    #     更差，因此维持原样；根治要补通用词条，但会把"mongo 认证失败"这类
    #     精确查询抢走，不作处理。
    cjk_overlap = 0
    tag_hits = 0
    if query_cjk:
        entry_cjk = _entry_cjk(entry)
        if entry_cjk:
            cjk_overlap = len(query_cjk & entry_cjk)
            if cjk_overlap:
                tag_hits = len(query_cjk & _entry_cjk_tags(entry))
                cjk_jaccard = cjk_overlap / len(query_cjk | entry_cjk)
                信号 = cjk_jaccard / _CJK_FULL_JACCARD
                # 短查询的标签覆盖补偿：查询只有一两个双字组时，jaccard 的分母被词条
                # 庞大的特征集撑大——"段错误"整句都落在词条里，却只有 0.28 分。
                # 只有当查询的双字组**全部**落在人工维护的 tags 上（而不是撞上叙述性
                # 的标题）才补这一档，并且只对短查询生效：长查询覆盖率高不代表认得
                # 准。权重不到 1，是为了让它低于真正的原文命中（0.62）。
                # 查询侧的泛词在这里现剔（词条侧的特征已经剔过）：不剔的话
                # "段错误"会因为"错误"这个泛词对不上标签而拿不到补偿。
                有效 = {t for t in query_cjk if t not in _CJK_STOPWORDS}
                if (
                    有效
                    and len(query_cjk) <= _CJK_COVER_MAX_TOKENS
                    and tag_hits == len(有效)
                ):
                    信号 = max(信号, _CJK_COVER_WEIGHT)
                score += _CJK_MAX_BONUS * min(1.0, 信号)
                if cjk_jaccard >= 0.12:
                    reasons.append(f"{cjk_overlap} 个中文关键词吻合")

    # 3) 模糊相似度：对每个 pattern 与 query 做序列比对，取最高。
    #    这是最贵的一步——没有任何原文命中、且关键词零重合时直接跳过，
    #    这类输入即便算模糊分也基本不可能过阈值，跳过不影响召回。
    if best_pattern or overlap or cjk_overlap:
        fuzzy = 0.0
        if query_clean:
            qlen = len(query_clean)
            # 复用同一个 SequenceMatcher：set_seq2 只做一次，b2j 索引建一次，
            # 后面每条 pattern 只 set_seq1。原先每个 pattern 都新建实例，
            # 同一份 query 的索引被重复构建了上千次。
            for pn in _clean_patterns(entry):
                plen = len(pn)
                if not plen:
                    continue
                # 严格长度上界预筛：ratio 不可能超过 2*min/(len+len)，
                # contained/len(pn) 不可能超过 min/plen。两者都够不到阈值时
                # 这次序列比对注定不会改变结果，直接跳过，语义完全等价。
                shorter = min(plen, qlen)
                ratio_ub = 2.0 * shorter / (plen + qlen)
                local_ub = shorter / plen
                if max(ratio_ub, local_ub * 0.95) < 0.55:
                    continue
                fuzzy_matcher.set_seq1(pn)
                # 字符多重集重合上界（quick_ratio）比长度上界更紧：公共字符总数
                # 记为 T，则 ratio ≤ qr、最长公共块 ≤ T，两者都够不到 0.55 就跳过。
                qr = fuzzy_matcher.quick_ratio()
                common = qr * (plen + qlen) / 2.0
                if max(qr, (common / plen) * 0.95) < 0.55:
                    continue
                # ratio() 与 find_longest_match() 各自都要跑一遍匹配，
                # 而 get_matching_blocks() 一次就能同时得出两者：
                # ratio = 2*matches/(la+lb)，最长块就是 find_longest_match 的结果。
                blocks = fuzzy_matcher.get_matching_blocks()
                matched = 0
                longest = 0
                for blk in blocks:
                    matched += blk.size
                    if blk.size > longest:
                        longest = blk.size
                ratio = 2.0 * matched / (plen + qlen)
                local = longest / plen
                fuzzy = max(fuzzy, ratio, local * 0.95)
        if fuzzy >= 0.55:
            score += 0.14 * fuzzy
            reasons.append("措辞高度相似")

    # 完全没理由就不返回
    if not reasons:
        return None

    # 得分上限保护
    return Match(
        entry=entry,
        score=min(score, 1.0),
        reasons=tuple(reasons),
        exact=best_pattern >= 0.95 or best_alias,
        tag_hits=tag_hits,
        pattern_len=best_len,
    )


# 超长输入的截断上限。日志动辄几十上百 KB，而真正要看的报错通常在末尾；
# 截断既保住了准确性，也把最坏情况的耗时压在毫秒级。
_MAX_QUERY_CHARS = 20_000


def _is_finite_number(value: object) -> bool:
    """阈值参数必须是真正的有限数字（排除 bool / NaN / ±inf / 字符串）。"""
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
    )


def match(
    query: str,
    entries: list[Entry],
    *,
    category: str | None = None,
    top_k: int = 3,
    threshold: float = 0.22,
    boost_categories: frozenset[str] | set[str] | None = None,
) -> list[Match]:
    """返回按相关度排序的匹配结果。

    threshold 过滤掉弱相关；若一字不差命中原文，则强制保留。

    ``boost_categories`` 是上下文感知（见 ``context.detect_stack``）：命中词条的
    分类在这个集合里就加 ``_CONTEXT_BONUS``。它只影响已经过门槛的候选之间的
    先后，不参与门槛判定，所以既不会凭空造出答案，也不会把弱相关抬成命中。
    """
    if not query or not query.strip():
        return []
    # bool 是 int 子类；True/False 或浮点数误传时切片/比较行为会出人意料，
    # 这里统一按「没有合法条数」返回空列表，不把异常抛给上层。
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
        return []
    if not _is_finite_number(threshold):
        # NaN 比较恒假会放行所有弱候选，±inf 也让门槛失去意义；bool 是 int
        # 子类却没有任何阈值语义。直接拒绝而不是静默返回错误结果。
        raise ValueError("threshold 必须是有限数字")

    # 超长输入只保留尾部：报错几乎总在日志最后，而头部往往是噪声
    if len(query) > _MAX_QUERY_CHARS:
        query = query[-_MAX_QUERY_CHARS:]

    query_norm = normalize(query)
    query_compact = query_norm.replace(" ", "")
    query_clean = normalize(_strip_noise(query_norm))
    query_tokens = _tokens(query_norm)
    query_cjk = _cjk_tokens(query_norm)
    if category:
        entries = [e for e in entries if e.category == category]

    # 模糊比对共用一个实例：query 作为 seq2 只索引一次，各 pattern 轮流当 seq1。
    fuzzy_matcher = SequenceMatcher(None)
    if query_clean:
        fuzzy_matcher.set_seq2(query_clean)

    matches: list[Match] = []
    has_error_signal = bool(_ERROR_LINE_RE.search(query))
    # 查询本身不带错误信号时，弱相关命中（一两个重合词）不算数：
    # 实测成功 / 进度短句最高 0.33，而真·中文短语最低 0.367，取 0.35 当分界。
    nosignal_floor = max(threshold, _NOSIGNAL_FLOOR)
    for entry in entries:
        m = _score_entry(
            query_norm,
            query_compact,
            query_clean,
            query_tokens,
            query_cjk,
            entry,
            fuzzy_matcher,
        )
        if m is None:
            continue
        if m.exact:
            # 原文精确命中是硬证据，直接保留，不受门槛影响。
            pass
        elif has_error_signal:
            if m.score < threshold:
                continue
        elif m.score < nosignal_floor:
            continue
        if boost_categories and entry.category in boost_categories:
            # 上下文加分只在这里加：门槛判定已经过了，不会改变「算不算命中」。
            m = m._replace(
                score=min(1.0, m.score + _CONTEXT_BONUS),
                reasons=m.reasons + (_CONTEXT_REASON,),
                context=True,
            )
        matches.append(m)

    # 同分时的次序：先把得分按 0.01 分桶，桶内先看有没有上下文加分（更贴合
    # 当前项目），再看命中的 pattern 有多长（更长的 pattern 意味着它把这行解释得
    # 更具体），再看有多少个中文词命中的是 tags（人工维护）而不是标题（叙述句，
    # 容易偶然撞词），最后按 id 兜底，保证结果稳定可复现。
    matches.sort(
        key=lambda m: (
            -round(m.score, 2),
            -int(m.context),
            -m.pattern_len,
            -m.tag_hits,
            m.entry.id,
        )
    )
    return matches[:top_k]


# 多行输入的逐行打分上限：几百行的构建日志没必要全算，报错通常在末尾附近，
# 所以只取尾部 limit 行——头部往往是 INFO/DEBUG 进度行，把误差带进挑行。
_MAX_CANDIDATE_LINES = 200

# 先按"这行像不像报错"粗筛，把 INFO/DEBUG 之类的进度行挡在打分之外。
# 不筛的话 200 行日志要 198 ms，而 hook 是在每次命令失败后跑的，这个延迟很明显；
# 筛完通常只剩个位数行，耗时降到几毫秒。一条报错标记行都没有时返回 None，
# 由调用方按整段原样处理，不拿噪声行顶替报错行。
_ERROR_LINE_RE = re.compile(
    r"error|fail|fatal|exception|traceback|panic|warn|abort|"
    r"segmentation fault|segfault|core dumped|stack overflow|"
    r"access violation|unhandled|assertion|"
    r"cannot|can't|can’t|unable|invalid|denied|refused|forbidden|"
    r"timeout|timed out|not found|no such|missing|oom|out of memory|"
    r"失败|错误|异常|无法|不能|拒绝|占用|超时|溢出|不足|找不到|不存在|崩溃|报错|非法|"
    r"段错误|空指针|越界",
    re.IGNORECASE,
)


def pick_best_line(
    text: str,
    entries: list[Entry],
    *,
    category: str | None = None,
    limit: int = _MAX_CANDIDATE_LINES,
    min_score: float = 0.22,
    boost_categories: frozenset[str] | set[str] | None = None,
) -> str | None:
    """从整段日志里挑出最像报错的那一行；单行输入返回 None（不介入）。

    原因：整段文本直接算重合度会被噪声稀释。实测同一段三行日志，
    `端口 8080 被占用` 单独打分是 0.55，混上两行 INFO 掉到 0.33，
    而 `--hook` 的门槛是 0.45 —— 于是它判定"不值得打扰"，一句不说就退出。
    逐行打分取最高，分数回到单行水平；单行输入保持原样，行为不变。

    `min_score` 是"值得挑出来"的下限（沿用常规查询的默认阈值）：
    全是 `INFO 服务启动` 这类进度行、或没有任何报错标记行时，返回 None，
    调用方按整段原样处理，不要凭空挑一行出来。候选行只取尾部 `limit` 行。
    """
    if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        # 切片 [-(-1):] 会变成取除首行外的全部，和「只看尾部 N 行」的语义相反；
        # 非整数 limit 也提前拒绝，避免 len(lines)[-1.5:] 抛 TypeError。
        return None
    if not _is_finite_number(min_score):
        raise ValueError("min_score 必须是有限数字")
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if len(ln) >= 4][-limit:]
    if len(lines) < 2:
        return None

    candidates = [ln for ln in lines if _ERROR_LINE_RE.search(ln)]
    if not candidates:
        return None

    best_line = None
    best_score = 0.0
    for line in candidates:
        hits = match(
            line,
            entries,
            category=category,
            top_k=1,
            threshold=min_score,
            boost_categories=boost_categories,
        )
        if hits and hits[0].score > best_score:
            best_line = line
            best_score = hits[0].score
    return best_line


# 一条都没认出来时的兜底下限：比默认阈值低一档，只用来列「最接近的几条」，
# 不参与正常命中判定，避免把弱相关的东西伪装成答案。
_SUGGEST_FLOOR = 0.12

# 查询本身不带错误信号时，非精确命中必须达到的分数（弱相关短句最高 0.33，
# 真·中文短语最低 0.367，0.35 落在两者之间）。
_NOSIGNAL_FLOOR = 0.35


def suggest(
    query: str,
    entries: list[Entry],
    *,
    category: str | None = None,
    top_k: int = 3,
    floor: float = _SUGGEST_FLOOR,
    boost_categories: frozenset[str] | set[str] | None = None,
) -> list[Match]:
    """没认出任何词条时，列出最接近的几条弱候选，交给用户自己判断。

    和 `match` 只差在门槛：这里用更低的 `floor`，把「差一点」和「完全没
    收录」两种情况分开。弱候选不保证正确，调用方必须标明这是参考，不能
    当成结论展示；也不要把它们写进 JSON 的 matches，那里只放真命中。
    """
    if not query or not query.strip():
        return []
    return match(
        query,
        entries,
        category=category,
        top_k=top_k,
        threshold=floor,
        boost_categories=boost_categories,
    )


def clear_cache() -> None:
    """清空词条缓存（词库热重载/测试时用）。"""
    _patterns_index.cache_clear()
    _norm_aliases.cache_clear()
    _clean_patterns.cache_clear()
    _entry_tokens.cache_clear()
    _entry_cjk.cache_clear()
    _entry_cjk_tags.cache_clear()
    _pattern_regex.cache_clear()
