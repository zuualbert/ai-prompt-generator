# -*- coding: utf-8 -*-
"""
Language Detector - 语言检测模块
自动检测输入语言（中文、日文、英文），支持多语言 prompt 生成
"""

import re
from typing import Tuple, Optional


# Unicode 范围定义
CJK_UNIFIED = (0x4E00, 0x9FFF)      # 中日韩统一汉字
CJK_EXT_A = (0x3400, 0x4DBF)        # CJK 扩展 A
CJK_EXT_B = (0x20000, 0x2A6DF)      # CJK 扩展 B（需要特殊处理）
HIRAGANA = (0x3040, 0x309F)         # 日文平假名
KATAKANA = (0x30A0, 0x30FF)         # 日文片假名
HALF_KATAKANA = (0xFF65, 0xFF9F)    # 半角片假名
KANJI_RADICALS = (0x2E80, 0x2EFF)   # 康熙部首

# 常见日文假名
HIRAGANA_CHARS = set('あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん')
KATAKANA_CHARS = set('アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン')

# 英文字母范围
LATIN_LOWER = (0x0061, 0x007A)      # a-z
LATIN_UPPER = (0x0041, 0x005A)      # A-Z


def detect_language(text: str) -> Tuple[str, float]:
    """
    检测文本的主要语言

    Args:
        text: 输入文本

    Returns:
        (language, confidence) - 语言代码和置信度
        language: 'zh' (中文), 'ja' (日文), 'en' (英文), 'mixed' (混合), 'unknown' (未知)
        confidence: 0.0 - 1.0
    """
    if not text or not text.strip():
        return 'unknown', 0.0

    text = text.strip()

    # 统计各类字符
    char_counts = {
        'zh_cjk': 0,       # 中日韩汉字
        'ja_hiragana': 0,  # 平假名（日文特有）
        'ja_katakana': 0,  # 片假名（日文特有）
        'en_latin': 0,     # 英文字母
        'other': 0         # 其他（数字、符号、空格等）
    }

    for char in text:
        code = ord(char)

        # 检查平假名（日文特有）
        if char in HIRAGANA_CHARS or (HIRAGANA[0] <= code <= HIRAGANA[1]):
            char_counts['ja_hiragana'] += 1
        # 检查片假名（日文特有）
        elif char in KATAKANA_CHARS or (KATAKANA[0] <= code <= KATAKANA[1]) or (HALF_KATAKANA[0] <= code <= HALF_KATAKANA[1]):
            char_counts['ja_katakana'] += 1
        # 检查英文字母
        elif (LATIN_LOWER[0] <= code <= LATIN_LOWER[1]) or (LATIN_UPPER[0] <= code <= LATIN_UPPER[1]):
            char_counts['en_latin'] += 1
        # 检查 CJK 汉字（中文和日文共用）
        elif (CJK_UNIFIED[0] <= code <= CJK_UNIFIED[1]) or (CJK_EXT_A[0] <= code <= CJK_EXT_A[1]):
            char_counts['zh_cjk'] += 1
        # 其他字符
        else:
            char_counts['other'] += 1

    # 计算有效字符总数（排除空格和标点）
    total_effective = char_counts['zh_cjk'] + char_counts['ja_hiragana'] + char_counts['ja_katakana'] + char_counts['en_latin']

    if total_effective == 0:
        # 只有符号和数字
        return 'unknown', 0.0

    # 计算各语言比例
    ratios = {
        'zh': char_counts['zh_cjk'] / total_effective,
        'ja': (char_counts['ja_hiragana'] + char_counts['ja_katakana'] + char_counts['zh_cjk']) / total_effective,
        'en': char_counts['en_latin'] / total_effective
    }

    # 判断逻辑
    # 日文特征：有假名（平假名或片假名）
    has_japanese_kana = char_counts['ja_hiragana'] > 0 or char_counts['ja_katakana'] > 0

    # 中文特征：有汉字但没有假名
    has_chinese_only = char_counts['zh_cjk'] > 0 and not has_japanese_kana

    # 英文特征：只有英文字母
    has_english_only = char_counts['en_latin'] > 0 and char_counts['zh_cjk'] == 0 and not has_japanese_kana

    # 混合情况
    is_mixed = (char_counts['zh_cjk'] > 0 and char_counts['en_latin'] > 0) or \
               (has_japanese_kana and char_counts['en_latin'] > 0)

    if has_japanese_kana:
        # 有假名，判定为日文
        confidence = min(1.0, (char_counts['ja_hiragana'] + char_counts['ja_katakana']) / total_effective + 0.3)
        return 'ja', confidence

    elif has_chinese_only:
        # 只有汉字，判定为中文
        confidence = min(1.0, ratios['zh'] + 0.2)
        return 'zh', confidence

    elif has_english_only:
        # 只有英文字母，判定为英文
        confidence = min(1.0, ratios['en'] + 0.2)
        return 'en', confidence

    elif is_mixed:
        # 混合语言
        return 'mixed', 0.5

    else:
        # 无法确定
        return 'unknown', 0.3


def get_language_name(lang_code: str) -> str:
    """
    获取语言名称

    Args:
        lang_code: 语言代码

    Returns:
        语言名称
    """
    names = {
        'zh': '中文',
        'ja': '日文',
        'en': '英文',
        'mixed': '混合',
        'unknown': '未知'
    }
    return names.get(lang_code, '未知')


def should_translate_to_english(lang_code: str) -> bool:
    """
    判断是否需要翻译成英文 prompt

    Args:
        lang_code: 语言代码

    Returns:
        是否需要翻译
    """
    # 中文和日文需要翻译成英文
    return lang_code in ('zh', 'ja')


def is_direct_english_prompt(lang_code: str) -> bool:
    """
    判断是否可以直接作为英文 prompt（需要优化）

    Args:
        lang_code: 语言代码

    Returns:
        是否可以直接作为 prompt
    """
    return lang_code == 'en'


def estimate_translation_quality(text: str, lang_code: str) -> str:
    """
    估算翻译质量建议

    Args:
        text: 输入文本
        lang_code: 语言代码

    Returns:
        质量建议描述
    """
    if lang_code == 'zh':
        return '中文输入将转换为英文 prompt'
    elif lang_code == 'ja':
        return '日文输入将转换为英文 prompt'
    elif lang_code == 'en':
        return '英文输入将直接优化为标准 prompt'
    elif lang_code == 'mixed':
        return '混合语言输入，将尝试智能处理'
    else:
        return '无法识别语言，将默认处理'