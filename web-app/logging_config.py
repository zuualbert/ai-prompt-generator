# -*- coding: utf-8 -*-
"""
Logging Module - 日志记录模块
提供结构化日志记录，支持文件和控制台输出
"""

import os
import json
import logging
from datetime import datetime, timezone
from functools import wraps

# 日志目录
LOG_DIR = os.path.join(os.path.dirname(__file__), 'logs')
LOG_FILE = os.path.join(LOG_DIR, 'app.log')

# 确保日志目录存在
os.makedirs(LOG_DIR, exist_ok=True)


class JSONFormatter(logging.Formatter):
    """JSON 格式化器，输出结构化日志"""

    def format(self, record):
        log_entry = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }

        # 添加额外字段
        if hasattr(record, 'extra'):
            log_entry.update(record.extra)

        # 添加异常信息
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_entry, ensure_ascii=False)


def setup_logger(name: str = 'app', level: int = logging.INFO) -> logging.Logger:
    """
    设置日志记录器

    Args:
        name: 日志记录器名称
        level: 日志级别

    Returns:
        配置好的日志记录器
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # 避免重复添加 handler
    if logger.handlers:
        return logger

    # 文件处理器 - JSON 格式
    file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    file_handler.setLevel(level)
    file_handler.setFormatter(JSONFormatter())
    logger.addHandler(file_handler)

    # 控制台处理器 - 简单格式
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_format = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)

    return logger


# 全局日志记录器
logger = setup_logger('ai_prompt_generator')


def log_api_call(endpoint: str):
    """
    装饰器：记录 API 调用

    Args:
        endpoint: API 端点名称
    """
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            # 记录请求
            logger.info(
                f"API call: {endpoint}",
                extra={'extra': {
                    'endpoint': endpoint,
                    'method': request.method,
                    'path': request.path,
                }}
            )

            try:
                result = f(*args, **kwargs)
                return result
            except Exception as e:
                logger.error(
                    f"API error: {endpoint} - {str(e)}",
                    extra={'extra': {
                        'endpoint': endpoint,
                        'error_type': type(e).__name__,
                        'error_message': str(e),
                    }},
                    exc_info=True
                )
                raise

        return decorated
    return decorator


def log_error(message: str, exception: Exception = None, **kwargs):
    """
    记录错误日志

    Args:
        message: 错误消息
        exception: 异常对象
        **kwargs: 额外字段
    """
    extra = {'extra': kwargs}
    if exception:
        logger.error(message, extra=extra, exc_info=True)
    else:
        logger.error(message, extra=extra)


def log_info(message: str, **kwargs):
    """
    记录信息日志

    Args:
        message: 日志消息
        **kwargs: 额外字段
    """
    extra = {'extra': kwargs} if kwargs else {}
    logger.info(message, extra=extra)


def log_warning(message: str, **kwargs):
    """
    记录警告日志

    Args:
        message: 警告消息
        **kwargs: 额外字段
    """
    extra = {'extra': kwargs} if kwargs else {}
    logger.warning(message, extra=extra)


def log_debug(message: str, **kwargs):
    """
    记录调试日志

    Args:
        message: 调试消息
        **kwargs: 额外字段
    """
    extra = {'extra': kwargs} if kwargs else {}
    logger.debug(message, extra=extra)