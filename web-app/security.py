# -*- coding: utf-8 -*-
"""
Security Module - 安全验证模块
防止 XSS、DoS、恶意 JSON、路径遍历等攻击
"""

import re
import html
from functools import wraps
from flask import request, jsonify


# ==================== 配置常量 ====================

# 最大请求大小（10MB，支持图片上传）
MAX_CONTENT_LENGTH = 10 * 1024 * 1024

# 最大字段长度
MAX_FIELD_LENGTH = {
    'positive': 2000,      # Positive Prompt 最大 2000 字符
    'negative': 1000,      # Negative Prompt 最大 1000 字符
    'style': 100,          # 风格名最大 100 字符
    'template_name': 100,  # 模板名最大 100 字符
    'template_content': 5000,  # 模板内容最大 5000 字符
    'category': 50,        # 分类名最大 50 字符
    'api_key': 256,        # API Key 最大 256 字符
    'model': 100,          # 模型名最大 100 字符
    'query': 500,          # 搜索查询最大 500 字符
}

# 最大列表项数
MAX_LIST_ITEMS = {
    'batch_lines': 50,     # 批量生成最多 50 条
    'tags': 20,            # 标签最多 20 个
}

# 危险 HTML 标签（XSS 防护）
DANGEROUS_TAGS = re.compile(r'<(script|iframe|object|embed|form|input|button|textarea|link|meta|base|style)\b', re.IGNORECASE)

# 危险事件处理器（XSS 防护）
DANGEROUS_EVENTS = re.compile(r'\b(on\w+)\s*=', re.IGNORECASE)

# 路径遍历特征
PATH_TRAVERSAL_PATTERNS = [
    '..',
    '~',
    '\\',
    '/etc/',
    '/proc/',
    '/sys/',
]


# ==================== 验证函数 ====================

def validate_string_length(value, max_length, field_name):
    """验证字符串长度"""
    if not isinstance(value, str):
        return False, f"{field_name} 必须是字符串"
    if len(value) > max_length:
        return False, f"{field_name} 长度不能超过 {max_length} 字符"
    return True, None


def validate_required(value, field_name):
    """验证必填字段"""
    if value is None or (isinstance(value, str) and not value.strip()):
        return False, f"{field_name} 不能为空"
    return True, None


def validate_field(value, field_name, max_length=None, required=False):
    """
    综合字段验证

    Args:
        value: 字段值
        field_name: 字段名（用于错误消息）
        max_length: 最大长度（可选）
        required: 是否必填（可选）

    Returns:
        (is_valid, error_message)
    """
    if required:
        is_valid, error = validate_required(value, field_name)
        if not is_valid:
            return False, error

    if max_length and value:
        is_valid, error = validate_string_length(value, max_length, field_name)
        if not is_valid:
            return False, error

    # XSS 检测
    if value and isinstance(value, str):
        if detect_xss(value):
            return False, f"{field_name} 包含不安全内容"

    return True, None


def validate_json_schema(data, schema, strict=False):
    """
    验证 JSON schema

    Args:
        data: 要验证的数据
        schema: schema 定义，如 {'name': str, 'age': int, 'tags': list}
        strict: 是否禁止额外字段

    Returns:
        (is_valid, error_message)
    """
    if not isinstance(data, dict):
        return False, "请求体必须是 JSON 对象"

    # 检查必填字段
    for field, expected_type in schema.items():
        if field not in data:
            return False, f"缺少必填字段：{field}"

        value = data[field]

        # 类型验证
        if expected_type == str:
            if not isinstance(value, str):
                return False, f"{field} 必须是字符串"
        elif expected_type == int:
            if not isinstance(value, int) or isinstance(value, bool):
                return False, f"{field} 必须是整数"
        elif expected_type == float:
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                return False, f"{field} 必须是数字"
        elif expected_type == bool:
            if not isinstance(value, bool):
                return False, f"{field} 必须是布尔值"
        elif expected_type == list:
            if not isinstance(value, list):
                return False, f"{field} 必须是数组"
        elif expected_type == dict:
            if not isinstance(value, dict):
                return False, f"{field} 必须是对象"

    # 严格模式：禁止额外字段
    if strict:
        extra_fields = set(data.keys()) - set(schema.keys())
        if extra_fields:
            return False, f"不允许的字段：{', '.join(extra_fields)}"

    return True, None


def sanitize_html(text):
    """
    转义 HTML 防止 XSS 攻击

    Args:
        text: 原始文本

    Returns:
        转义后的文本
    """
    if not isinstance(text, str):
        return text

    # 转义 HTML 特殊字符
    return html.escape(text, quote=True)


def detect_xss(text):
    """
    检测 XSS 攻击特征

    Args:
        text: 要检测的文本

    Returns:
        (has_xss, description)
    """
    if not isinstance(text, str):
        return False, None

    # 检测危险标签
    if DANGEROUS_TAGS.search(text):
        return True, "检测到危险 HTML 标签"

    # 检测事件处理器
    if DANGEROUS_EVENTS.search(text):
        return True, "检测到危险事件处理器"

    return False, None


def detect_path_traversal(path):
    """
    检测路径遍历攻击

    Args:
        path: 要检测的路径

    Returns:
        (has_traversal, description)
    """
    if not isinstance(path, str):
        return False, None

    for pattern in PATH_TRAVERSAL_PATTERNS:
        if pattern in path:
            return True, f"检测到路径遍历特征：{pattern}"

    return False, None


def validate_api_key(api_key):
    """
    验证 API Key 格式

    Args:
        api_key: API Key 字符串

    Returns:
        (is_valid, error_message)
    """
    if not isinstance(api_key, str):
        return False, "API Key 必须是字符串"

    if len(api_key) < 8:
        return False, "API Key 长度不能少于 8 字符"

    # 检查是否包含明显无效的内容
    if api_key.strip() != api_key:
        return False, "API Key 不能包含首尾空格"

    # 基本格式检查（大多数 API Key 以 sk- 或类似前缀开头）
    if not re.match(r'^[a-zA-Z0-9\-_]+$', api_key):
        return False, "API Key 包含无效字符"

    return True, None


# ==================== 装饰器 ====================

def require_json(f):
    """
    装饰器：要求请求 Content-Type 为 application/json
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        content_type = request.content_type or ''
        if 'application/json' not in content_type:
            return jsonify({'error': 'Content-Type 必须是 application/json'}), 415
        return f(*args, **kwargs)
    return decorated


def validate_request(schema, max_lengths=None, max_lists=None):
    """
    装饰器工厂：验证请求 JSON

    Args:
        schema: 字段类型定义，如 {'name': str, 'age': int}
        max_lengths: 字段最大长度定义，如 {'name': 100}
        max_lists: 列表最大项数定义，如 {'items': 50}
    """
    def decorator(f):
        @wraps(f)
        @require_json
        def decorated(*args, **kwargs):
            data = request.get_json(silent=True)

            if data is None:
                return jsonify({'error': '无效的 JSON 格式'}), 400

            # Schema 验证
            is_valid, error = validate_json_schema(data, schema)
            if not is_valid:
                return jsonify({'error': error}), 400

            # 长度验证
            if max_lengths:
                for field, max_len in max_lengths.items():
                    if field in data:
                        is_valid, error = validate_string_length(data[field], max_len, field)
                        if not is_valid:
                            return jsonify({'error': error}), 400

            # 列表大小验证
            if max_lists:
                for field, max_items in max_lists.items():
                    if field in data and isinstance(data[field], list):
                        if len(data[field]) > max_items:
                            return jsonify({'error': f'{field} 最多只能包含 {max_items} 项'}), 400

            # XSS 检测（对字符串字段）
            for field, value in data.items():
                if isinstance(value, str):
                    has_xss, desc = detect_xss(value)
                    if has_xss:
                        return jsonify({'error': f'{field} 包含不安全内容：{desc}'}), 400

            return f(*args, **kwargs)
        return decorated
    return decorator


def sanitize_request_field(field_name):
    """
    装饰器工厂：转义指定字段防止 XSS

    Args:
        field_name: 要转义的字段名
    """
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            data = request.get_json(silent=True)
            if data and field_name in data:
                data[field_name] = sanitize_html(data[field_name])
            return f(*args, **kwargs)
        return decorated
    return decorator
