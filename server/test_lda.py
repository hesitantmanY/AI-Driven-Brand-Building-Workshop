"""Regression: run_lda output must be JSON-serializable (no numpy types).

Background: topics[].share came back as numpy.float32 from gensim, which made
FastAPI/Pydantic return HTTP 500 on /api/lda. Guard the contract here.

Run: server/.venv/bin/python server/test_lda.py
"""
from __future__ import annotations

import json

from lda import _tokenize, _tokenize_display, run_lda


CORPUS = [
    "晚上睡觉老被热醒又冷醒，这温控器是不是傻的，白天上班没精神。",
    "我调了定时，半夜还是会乱跳，温度忽高忽低，根本没法睡整觉。",
    "听说智能温控器能学习睡眠习惯，希望真能让我一觉到天亮，省点电。",
    "宝宝房温度忽高忽低，半夜要起来看好几次，怕着凉又怕捂出痱子。",
    "远程模式时灵时不灵，人在客厅都连不上，更别说半夜在婴儿房看手机。",
    "出差回来屋里冷得像冰窖，出门前没法预调，只能路上手动开 APP。",
    "电费账单还是和以前一样吓人，显示的温度永远差好几度，实际热过头。",
    "设定 21 度它非要跑到 23 度才停，白白浪费一堆电，心里特别愧疚。",
    "老式温控器控温不精准，能源浪费严重，碳排放高。",
    "这个温控器是个孤岛，不能跟智能音箱联动，也没有学习能力。",
]


def test_output_is_json_serializable() -> None:
    result = run_lda(
        documents=CORPUS,
        k=3,
        passes=15,
        iterations=100,
        no_below=2,
        no_above=0.5,
        language="zh",
    )
    # Must not raise; numpy.float32 would blow up here.
    json.dumps(result)
    assert all(isinstance(t["share"], float) for t in result["topics"])
    print("PASS: run_lda output is JSON-serializable, shares are native float")


# 独立字面清单（刻意不从 lda.py 导入）：实现若被改坏，这里仍要红。
BANNED_DISPLAY_WORDS = {
    "又", "调", "跟", "根本", "没法", "每次", "真是", "一点", "有时",
    "好", "怕", "希望", "舒服", "老", "破", "爬起来",
    "实际", "天天",
}


def test_pos_filtering_cleans_frequency_and_keywords() -> None:
    result = run_lda(
        documents=CORPUS,
        k=3,
        passes=15,
        iterations=100,
        no_below=1,
        no_above=1.0,
        language="zh",
    )
    assert result["engine"] == "pos-v1"

    freq = result["word_freq_top"]
    words = [row["word"] for row in freq]
    assert words, "display frequency list should not be empty"
    assert all(len(w) >= 2 for w in words), words
    assert not (set(words) & BANNED_DISPLAY_WORDS), words
    counts = [row["count"] for row in freq]
    assert counts == sorted(counts, reverse=True)
    assert {"温控器", "温度"} & set(words), words

    for topic in result["topics"]:
        keyword_words = [kw["word"] for kw in topic["keywords"]]
        assert all(len(w) >= 2 for w in keyword_words), keyword_words
        assert not (set(keyword_words) & BANNED_DISPLAY_WORDS), keyword_words
    print("PASS: frequency list and topic keywords drop function/generic words")


def test_display_bans_vague_time_and_degree_words() -> None:
    # 虚指时间词 / 程度词：jieba 会标成名词（「实际」「天天」实测就是），
    # 不在展示层禁掉就会混进高频词 Top 与主题关键词，干扰读数。
    vague = [
        "这温控器实际天天都乱跳，每天都很热，根本没法睡。",
        "其实这个温控器比较特别，大概每天都要调好几次。",
        "最近老是睡不好，天天盼着能装个新的。",
    ]
    model_tokens = _tokenize(vague[0])
    display_tokens = _tokenize_display(vague[0])
    assert "实际" in model_tokens, model_tokens
    assert "天天" in model_tokens, model_tokens
    assert "实际" not in display_tokens, display_tokens
    assert "天天" not in display_tokens, display_tokens

    result = run_lda(
        documents=vague,
        k=2,
        passes=10,
        iterations=50,
        no_below=1,
        no_above=1.0,
        language="zh",
    )
    assert result["error"] is None, result.get("error")
    freq_words = {row["word"] for row in result["word_freq_top"]}
    assert not (freq_words & {"实际", "天天", "其实", "比较", "大概", "每天", "最近"}), freq_words
    kw_words = {kw["word"] for t in result["topics"] for kw in t["keywords"]}
    assert not (kw_words & {"实际", "天天", "其实", "比较", "大概"}), kw_words
    print("PASS: display layer bans vague time/degree words (实际/天天/其实/比较/大概)")


def test_model_tokens_keep_domain_verbs_but_display_drops_them() -> None:
    # 「供暖」是领域动词：进 LDA 词表，但不进高频词/关键词展示。
    model_tokens = _tokenize("供暖成本高，希望室温稳定")
    display_tokens = _tokenize_display("供暖成本高，希望室温稳定")
    assert "供暖" in model_tokens
    assert "供暖" not in display_tokens
    assert "希望" in model_tokens
    assert "希望" not in display_tokens
    assert "室温" in display_tokens
    print("PASS: model vocabulary keeps domain verbs; display vocabulary is nouns/time")


def test_single_char_tokens_are_dropped() -> None:
    for token in _tokenize("又调了跟老好怕"):
        assert len(token) >= 2, token
    for token in _tokenize_display("半夜温控器又调了"):
        assert len(token) >= 2, token
    assert "半夜" in _tokenize_display("半夜温控器又调了")
    print("PASS: single-character CJK tokens are dropped; 半夜 survives display")


ENGLISH_CORPUS = [
    "The battery life is amazing and the setup was painless",
    "Great value for money, highly recommend this product",
    "Battery drains too fast after the latest update",
    "Customer support was rude and unhelpful",
]


def test_english_corpus_is_modelable() -> None:
    # 2026-12-16 回归：eng 词性此前不在白名单，纯英文语料被判
    # no_valid_documents。收编 eng 后应可建模，且功能词（The/and/was…）
    # 不出现在关键词里。
    tokens = _tokenize("The battery life is amazing")
    assert "battery" in tokens and "life" in tokens, tokens
    assert "The" not in tokens and "is" not in tokens, tokens

    result = run_lda(
        documents=ENGLISH_CORPUS,
        k=2,
        passes=5,
        iterations=20,
        no_below=1,
        no_above=0.9,
        language="zh",
    )
    assert result["error"] is None, result.get("error")
    assert result["stats"]["valid_count"] == len(ENGLISH_CORPUS), result["stats"]

    banned = {"the", "and", "was", "is", "this", "for", "after"}
    for topic in result["topics"]:
        kws = [kw["word"] for kw in topic["keywords"]]
        assert kws, "english topics should have keywords"
        assert not (banned & {w.lower() for w in kws}), kws
    print("PASS: english corpus is modelable; eng stopwords stay out of keywords")


def test_mixed_language_corpus_keeps_both_sides() -> None:
    tokens = _tokenize("电池续航不错，battery life 比预期好")
    assert "电池" in tokens and "续航" in tokens, tokens
    assert "battery" in tokens and "life" in tokens, tokens
    print("PASS: mixed zh/en corpus keeps tokens from both sides")


if __name__ == "__main__":
    test_output_is_json_serializable()
    test_pos_filtering_cleans_frequency_and_keywords()
    test_model_tokens_keep_domain_verbs_but_display_drops_them()
    test_single_char_tokens_are_dropped()
    test_display_bans_vague_time_and_degree_words()
    test_english_corpus_is_modelable()
    test_mixed_language_corpus_keeps_both_sides()
