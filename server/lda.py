"""LDA topic modeling — reproduces the courseware 8-step pipeline.

Pipeline:
  1. data collection (documents from request)
  2. data cleaning (drop empty / too-short docs)
  3. Chinese tokenization (jieba)
  4. stopword removal
  5. dictionary construction (filter no_below / no_above)
  6. LDA training (gensim)
  7. result interpretation (topics, keyword weights, representative docs)
  8. model evaluation (c_v coherence)
"""
from __future__ import annotations

import os
import re
from collections import Counter
from typing import Any

import jieba
import jieba.posseg as pseg
from gensim import corpora
from gensim.models import CoherenceModel, LdaModel


# Bundled Chinese stopwords (common + a few marketing-research filler words).
_STOPWORDS = """
的 了 和 是 就 都 而 及 与 这 那 你 我 他 她 它 们 一个 一些 什么 怎么 为什么
在 有 没 不 也 还 很 但 但是 不过 而且 或者 因为 所以 如果 虽然 然后 就是
这个 那个 这样 那样 这些 那些 一直 已经 曾经 可能 应该 可以 能够 觉得 认为
啊 呀 吧 呢 吗 嘛 哦 哈 嗯 啦 哇 嘿 嘻
会 要 能 对 让 给 把 被 从 到 向 往 于 以 为 之 其 此 该 某 每
吧 家 里 上 下 中 内 外 前 后 左 右 边 个 件 种 次 些 点
more most very really just quite rather almost nearly about above below between
into onto upon within without among around across behind beside beyond during
except through throughout
the a an and or but if then else when while of to in on for with at by from as is are was were be been being have has had do does did it its this that these those i you he she we they me him her us them my your his our their
非常 比较 有点 一些 一下 一样 这种 那种 其实 真的 确实 还是 还有 不是 没有 不要 不能 不会
感觉 看到 用过 使用 东西 真的 特别 比较 蛮 挺 还 比较 而且 主要 可能 应该 现在 之前 之后
买 卖 店 家 款 块 元 个 啊 吧 呢 哈 哦 嗯
"""

EXTRA_STOPWORDS_FILE = os.path.join(os.path.dirname(__file__), "stopwords_zh.txt")


def _load_stopwords() -> set[str]:
    words = {w.strip() for w in _STOPWORDS.split() if w.strip()}
    if os.path.exists(EXTRA_STOPWORDS_FILE):
        with open(EXTRA_STOPWORDS_FILE, encoding="utf-8") as f:
            for line in f:
                w = line.strip()
                if w and not w.startswith("#"):
                    words.add(w)
    return words


_STOPWORDS_SET = _load_stopwords()

# jieba 标注为 eng 的英文单词原样参与建模（2026-12-16）：白名单此前漏掉 eng，
# 纯英文语料会被判 no_valid_documents。功能词由 _ENG_STOPWORDS 挡住，
# 1–2 字母的超短词由 _NOISE_RE 挡住。
_ENG_STOPWORDS = {
    "the", "this", "that", "these", "those", "is", "are", "was", "were",
    "be", "been", "being", "am", "and", "or", "but", "if", "then", "so",
    "to", "of", "in", "on", "for", "with", "at", "by", "from", "as",
    "it", "its", "their", "they", "we", "you", "i", "my", "our", "your",
    "his", "her", "have", "has", "had", "do", "does", "did", "will",
    "would", "can", "could", "should", "not", "no", "very", "really",
    "just", "quite", "more", "most", "also", "only", "about", "after",
    "before", "out", "up", "down", "over", "under", "again", "a", "an",
}

# 1–2 character tokens that are pure noise for marketing research.
_NOISE_RE = re.compile(r"^[\W\d_a-zA-Z]{1,2}$")

# LDA training keeps content words (nouns / verbs / adjectives / time words):
# 「供暖」「出差」这类领域动词仍参与主题建模。
_MODEL_POS_PREFIXES = ("n", "v", "a")
# Displayed word-frequency list + topic keyword chips are stricter: nouns and
# time words only. Generic verbs/adjectives (怕 / 希望 / 舒服) are noise there.
_DISPLAY_POS_PREFIXES = ("n",)
# jieba tags 「半夜」 as m (numeral), but it is a meaningful scene/time word.
_DISPLAY_ALLOW = {"半夜"}

# 展示层停用词（2026-12-16）：虚指时间词 / 程度词 / 泛指代词——有词性却没有信息量。
# jieba 会把「实际」「天天」标成名词，照样混进高频词 Top 与主题关键词，干扰读数
# （实测：这两条会漏，其余同类词已被停用词表与词性规则挡掉）。
# 只作用于展示层（高频词 Top + 主题关键词），不进 LDA 训练词表：这些词对共现
# 关系仍可能有意义。
# 维护原则：宁可漏掉也不要误杀实义词——只放虚指词，不放行业词。
BANNED_DISPLAY_WORDS = {
    # 虚指时间
    "实际", "天天", "每天", "平时", "目前", "现在", "以后", "之前", "之后",
    "当时", "最近", "刚刚", "马上", "立刻", "一直", "总是", "经常", "已经",
    "曾经", "正在", "后来", "将来", "过去", "眼下", "眼下",
    # 程度与模糊
    "其实", "确实", "真正", "基本上", "大概", "可能", "比较", "非常",
    "十分", "特别", "尤其", "相当", "几乎", "稍微", "有点", "格外",
    # 泛指代词
    "这个", "那个", "这些", "那些", "之类", "等等",
    # 连接与顺序
    "然后", "接着", "最后", "首先", "其次", "总之",
}


def _is_model_pos(flag: str) -> bool:
    return flag.startswith(_MODEL_POS_PREFIXES) or flag == "t" or flag == "eng"


def _is_display_pos(word: str, flag: str) -> bool:
    # 停用词优先于白名单：被禁的词不能靠 _DISPLAY_ALLOW 混进来。
    if word in BANNED_DISPLAY_WORDS:
        return False
    return (
        word in _DISPLAY_ALLOW
        or flag.startswith(_DISPLAY_POS_PREFIXES)
        or flag == "t"
        or flag == "eng"
    )


def _is_cjk_char(ch: str) -> bool:
    return bool(re.match(r"[一-鿿]", ch))


def _iter_tokens(text: str):
    text = re.sub(r"\s+", " ", str(text)).strip()
    for word, flag in pseg.cut(text):
        word = word.strip()
        flag = (flag or "").lower()
        if not word or word in _STOPWORDS_SET:
            continue
        if word.lower() in _ENG_STOPWORDS:
            continue
        if _NOISE_RE.match(word):
            continue
        # Drop every single-character CJK token (又 / 调 / 跟 / 好 / 怕 …).
        if len(word) == 1 and _is_cjk_char(word):
            continue
        yield word, flag


def _tokenize(text: str) -> list[str]:
    return [word for word, flag in _iter_tokens(text) if _is_model_pos(flag)]


def _tokenize_display(text: str) -> list[str]:
    return [word for word, flag in _iter_tokens(text) if _is_display_pos(word, flag)]


def _clean_documents(
    documents: list[str], min_tokens: int = 3
) -> tuple[list[str], list[list[str]], list[list[str]]]:
    cleaned_texts: list[str] = []
    tokenized: list[list[str]] = []
    display_tokenized: list[list[str]] = []
    for doc in documents:
        text = str(doc or "").strip()
        if not text:
            continue
        tagged = list(_iter_tokens(text))
        tokens = [word for word, flag in tagged if _is_model_pos(flag)]
        if len(tokens) < min_tokens:
            continue
        cleaned_texts.append(text)
        tokenized.append(tokens)
        display_tokenized.append([
            word for word, flag in tagged if _is_display_pos(word, flag)
        ])
    return cleaned_texts, tokenized, display_tokenized


def run_lda(
    documents: list[str],
    k: int = 5,
    passes: int = 15,
    iterations: int = 100,
    no_below: int = 2,
    no_above: float = 0.5,
    language: str = "zh",
    random_state: int = 42,
) -> dict[str, Any]:
    """Run LDA on raw documents and return a JSON-serializable result dict."""
    raw_count = len([d for d in documents if str(d or "").strip()])
    cleaned_texts, tokenized, display_tokenized = _clean_documents(documents)

    if not tokenized:
        return {
            "engine": "pos-v1",
            "error": "no_valid_documents",
            "stats": {"raw_count": raw_count, "valid_count": 0},
            "topics": [],
            "word_freq_top": [],
        }

    dictionary = corpora.Dictionary(tokenized)
    dictionary.filter_extremes(no_below=no_below, no_above=no_above)
    if len(dictionary) == 0:
        return {
            "engine": "pos-v1",
            "error": "empty_dictionary",
            "stats": {"raw_count": raw_count, "valid_count": len(cleaned_texts)},
            "topics": [],
            "word_freq_top": [],
        }

    corpus = [dictionary.doc2bow(doc) for doc in tokenized]

    lda = LdaModel(
        corpus=corpus,
        id2word=dictionary,
        num_topics=k,
        passes=passes,
        iterations=iterations,
        alpha="auto",
        eta="auto",
        random_state=random_state,
    )

    # Topic keywords with weights. Only display-allowed nouns/time words are
    # returned; an all-filtered topic keeps an empty list (no fallback).
    display_words = {word for doc in display_tokenized for word in doc}
    raw_topics = lda.show_topics(num_topics=k, num_words=12, formatted=False)
    topics_out = []
    for tid, keywords in raw_topics:
        topics_out.append({
            "id": int(tid),
            "label": "",  # filled by caller (LLM)
            "label_generated": False,
            "share": 0.0,
            "keywords": [
                {"word": w, "weight": round(float(p), 4)}
                for w, p in keywords
                if w in display_words
            ],
            "representative_docs": [],
        })

    # Topic shares = average topic proportion across corpus.
    topic_totals = [0.0] * k
    for bow in corpus:
        dist = dict(lda.get_document_topics(bow, minimum_probability=0.0))
        for tid in range(k):
            # gensim 返回 numpy.float32，累加前必须转原生 float，
            # 否则响应里会混入 float32 → FastAPI/Pydantic 序列化 500。
            topic_totals[tid] += float(dist.get(tid, 0.0))
    n = max(1, len(corpus))
    for t in topics_out:
        t["share"] = float(round(topic_totals[t["id"]] / n * 100, 1))

    # Representative docs per topic: pick docs with highest probability for that topic.
    doc_scores: dict[int, list[tuple[int, float]]] = {t["id"]: [] for t in topics_out}
    for i, bow in enumerate(corpus):
        dist = dict(lda.get_document_topics(bow, minimum_probability=0.0))
        for tid, prob in dist.items():
            doc_scores[int(tid)].append((i, float(prob)))
    for t in topics_out:
        top_docs = sorted(doc_scores[t["id"]], key=lambda x: x[1], reverse=True)[:3]
        t["representative_docs"] = [cleaned_texts[i][:300] for i, _ in top_docs]

    # Coherence (c_v).
    coherence = None
    try:
        cm = CoherenceModel(
            model=lda, texts=tokenized, dictionary=dictionary, coherence="c_v"
        )
        coherence = round(float(cm.get_coherence()), 4)
    except Exception:
        coherence = None

    # Word frequency top-25 (display vocabulary: nouns / time words only).
    counter: Counter[str] = Counter()
    for doc in display_tokenized:
        counter.update(doc)
    word_freq_top = [
        {"word": w, "count": int(c)} for w, c in counter.most_common(25)
    ]

    # Pre/post dictionary size for the stats block.
    pre_unique = len({w for doc in tokenized for w in doc})
    total_words = sum(len(doc) for doc in tokenized)

    return {
        "engine": "pos-v1",
        "error": None,
        "stats": {
            "raw_count": raw_count,
            "valid_count": len(cleaned_texts),
            "total_words": total_words,
            "unique_words": pre_unique,
            "vocab_size": len(dictionary),
            "coherence": coherence,
            "k": k,
            "passes": passes,
            "iterations": iterations,
        },
        "topics": topics_out,
        "word_freq_top": word_freq_top,
    }
