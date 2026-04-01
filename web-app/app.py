# -*- coding: utf-8 -*-
"""
AI Prompt Generator - Web Version
Flask 应用 - 将中文描述转换为 Stable Diffusion 英文 prompt
支持多语言输入（中文、日文、英文）
"""

import os
import json
import yaml
from flask import Flask, render_template, request, jsonify
from dataclasses import asdict
from prompt_generator import PromptGenerator
from history_store import HistoryStore
from style_store import StyleStore
from layer_classifier import LayerClassifier
from style_merger import StyleMerger
from language_detector import detect_language, get_language_name
from security import (
    MAX_CONTENT_LENGTH,
    validate_request,
    validate_json_schema,
    validate_api_key,
    validate_field,
    detect_xss,
    detect_path_traversal,
    sanitize_html,
    require_json,
)
from logging_config import logger, log_error, log_info, log_warning
from sd_webui_client import get_sd_client
from inpaint_generator import generate_inpaint_prompt, get_problem_type_options, detect_problem_type

app = Flask(__name__)

# 安全配置：最大请求大小（1MB）
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# 配置
CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.yaml')
TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), 'data', 'templates.json')
BUILTIN_TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), 'data', 'builtin_templates.json')
EXTENSIONS_PATH = os.path.join(os.path.dirname(__file__), 'extensions')

# 初始化存储器
history_store = HistoryStore()
style_store = StyleStore()
generator = None  # 延迟初始化

# 拓展包数据
extension_styles = []
extension_words = []
extension_templates = []


def load_extensions():
    """加载拓展包"""
    global extension_styles, extension_words, extension_templates

    if not os.path.exists(EXTENSIONS_PATH):
        return

    for entry in os.listdir(EXTENSIONS_PATH):
        ext_path = os.path.join(EXTENSIONS_PATH, entry)
        if not os.path.isdir(ext_path):
            continue

        init_file = os.path.join(ext_path, '__init__.py')
        if not os.path.exists(init_file):
            continue

        try:
            # 动态导入拓展包
            import importlib.util
            spec = importlib.util.spec_from_file_location(f"{entry}_ext", init_file)
            ext_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(ext_module)

            if hasattr(ext_module, 'register'):
                ext_data = ext_module.register()

                # 合并拓展数据
                if 'styles' in ext_data:
                    extension_styles.extend(ext_data['styles'])
                if 'words' in ext_data:
                    extension_words.extend(ext_data['words'])
                if 'templates' in ext_data:
                    extension_templates.extend(ext_data['templates'])

                print(f"[Extensions] 已加载拓展包：{entry}")
        except Exception as e:
            print(f"[Extensions] 加载拓展包 {entry} 失败：{e}")


def load_templates():
    """加载所有模板（内置 + 用户 + 拓展包）"""
    # 加载内置模板（只读）
    builtin = []
    try:
        with open(BUILTIN_TEMPLATES_PATH, 'r', encoding='utf-8') as f:
            builtin = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        pass

    # 加载用户模板
    user_templates = []
    try:
        with open(TEMPLATES_PATH, 'r', encoding='utf-8') as f:
            user_templates = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        user_templates = []

    # 合并（内置在前，用户在后，拓展包在最后）
    return builtin + user_templates + extension_templates


def load_wordbank():
    """加载词库（基础 + 拓展包）"""
    base_words = []
    try:
        with open(os.path.join(os.path.dirname(__file__), 'data', 'wordbank.json'), 'r', encoding='utf-8') as f:
            base_words = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        pass

    # 合并拓展包词库
    return base_words + extension_words


def save_user_templates(templates):
    """保存用户模板"""
    try:
        with open(TEMPLATES_PATH, 'w', encoding='utf-8') as f:
            json.dump(templates, f, ensure_ascii=False, indent=2)
    except PermissionError:
        raise RuntimeError('保存失败：没有文件写入权限')
    except OSError as e:
        raise RuntimeError(f'保存失败：{str(e)}')


def get_config():
    """加载配置"""
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {
            "api": {
                "provider": "deepseek",
                "key": "",
                "model": "deepseek-chat"
            },
            "prompt": {
                "add_quality_tags": True,
                "quality_level": 9
            }
        }


def get_generator():
    """获取 PromptGenerator 实例"""
    global generator
    config = get_config()
    generator = PromptGenerator(config)
    return generator


# ==================== 页面路由 ====================

@app.route('/')
def index():
    """主页面"""
    config = get_config()
    styles = style_store.get_all()

    # 添加拓展包风格
    if extension_styles:
        styles = styles + extension_styles

    wordbank = load_wordbank()

    return render_template('index.html', config=config, styles=styles, wordbank=wordbank)


# ==================== API 路由 ====================

@app.route('/api/generate', methods=['POST'])
def api_generate():
    """生成 prompt"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'positive': str, 'negative': str, 'style': str},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        pos_text = data.get('positive', '').strip()
        neg_text = data.get('negative', '').strip()
        style = data.get('style', '无')
        styles = data.get('styles', None)  # 支持多风格

        # 长度验证
        if len(pos_text) > MAX_CONTENT_LENGTH // 2:  # 最多 500KB
            return jsonify({'error': 'Positive Prompt 过长'}), 400
        if len(neg_text) > MAX_CONTENT_LENGTH // 2:
            return jsonify({'error': 'Negative Prompt 过长'}), 400

        # XSS 检测
        for field_name, value in [('positive', pos_text), ('negative', neg_text), ('style', style)]:
            has_xss, desc = detect_xss(value)
            if has_xss:
                log_warning(f'XSS detected in {field_name}', field=field_name, description=desc)
                return jsonify({'error': f'{field_name} 包含不安全内容：{desc}'}), 400

        # 多风格 XSS 检测
        if styles:
            for s in styles:
                has_xss, desc = detect_xss(s)
                if has_xss:
                    log_warning('XSS detected in style name', style=s, description=desc)
                    return jsonify({'error': f'风格名称包含不安全内容：{desc}'}), 400

        if not pos_text:
            return jsonify({'error': '请输入 Positive Prompt 描述'}), 400

        # 检测输入语言
        detected_lang, confidence = detect_language(pos_text)
        lang_name = get_language_name(detected_lang)

        gen = get_generator()

        # 支持多风格
        if styles and len(styles) > 1:
            log_info('Generating with multiple styles', styles=styles, input_length=len(pos_text), language=detected_lang)
            pos_english = gen.generate_with_styles(pos_text, styles, prompt_type='positive')
            neg_english = gen.generate_with_styles(neg_text, styles, prompt_type='negative')
            style_display = ' + '.join(styles)
        else:
            log_info('Generating with single style', style=style, input_length=len(pos_text), language=detected_lang)
            pos_english = gen.generate(pos_text, style, prompt_type='positive')
            neg_english = gen.generate(neg_text, style, prompt_type='negative')
            style_display = style

        # 保存到历史
        history_store.add(pos_text, pos_english, style_display)

        return jsonify({
            'success': True,
            'positive': pos_english,
            'negative': neg_english,
            'language': {
                'code': detected_lang,
                'name': lang_name,
                'confidence': confidence
            }
        })

    except RuntimeError as e:
        # 历史存储错误（权限、磁盘等）
        log_error(f'Runtime error in generate: {str(e)}', exception=e)
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        log_error(f'Unexpected error in generate: {str(e)}', exception=e)
        return jsonify({'error': '生成失败：' + str(e)}), 500


@app.route('/api/rate', methods=['POST'])
def api_rate_prompt():
    """对生成的 prompt 进行质量评分"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'chinese': str, 'english': str, 'style': str},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        chinese = data.get('chinese', '').strip()
        english = data.get('english', '').strip()
        style = data.get('style', '无')

        # 长度验证
        if len(chinese) > 2000:
            return jsonify({'error': '中文描述过长'}), 400
        if len(english) > 5000:
            return jsonify({'error': '英文 prompt 过长'}), 400

        # XSS 检测
        for field_name, value in [('chinese', chinese), ('english', english)]:
            has_xss, desc = detect_xss(value)
            if has_xss:
                return jsonify({'error': f'{field_name} 包含不安全内容：{desc}'}), 400

        if not chinese or not english:
            return jsonify({'error': '中文描述和英文 prompt 不能为空'}), 400

        gen = get_generator()
        rating = gen.rate_prompt(chinese, english, style)

        return jsonify({
            'success': True,
            'rating': rating
        })

    except Exception as e:
        return jsonify({'error': '评分失败：' + str(e)}), 500


@app.route('/api/history', methods=['GET'])
def api_history():
    """获取历史记录"""
    query = request.args.get('q', '')
    filter_type = request.args.get('filter', 'all')

    # XSS 检测
    has_xss, desc = detect_xss(query)
    if has_xss:
        return jsonify({'error': f'搜索词包含不安全内容：{desc}'}), 400

    # 长度验证
    if len(query) > 500:
        return jsonify({'error': '搜索词过长'}), 400

    if query:
        items = history_store.search(query)
    elif filter_type == 'favorite':
        items = history_store.get_favorites()
    else:
        items = history_store.get_all()

    return jsonify([{
        'id': item.id,
        'input_zh': item.input_zh,
        'output_en': item.output_en,
        'style': item.style,
        'timestamp': item.timestamp,
        'is_favorite': item.is_favorite
    } for item in items])


@app.route('/api/history/<item_id>/favorite', methods=['POST'])
def api_toggle_favorite(item_id):
    """切换收藏"""
    try:
        # 路径遍历检测
        has_traversal, desc = detect_path_traversal(item_id)
        if has_traversal:
            return jsonify({'error': f'无效的记录 ID: {desc}'}), 400

        # 验证 item_id 格式（应该是 UUID 格式）
        import uuid
        try:
            uuid.UUID(item_id)
        except ValueError:
            return jsonify({'error': '无效的记录 ID 格式'}), 400

        item = history_store.toggle_favorite(item_id)
        if item:
            return jsonify({'success': True, 'is_favorite': item.is_favorite})
        return jsonify({'error': '未找到记录'}), 404
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 503


@app.route('/api/history/<item_id>', methods=['DELETE'])
def api_delete_history(item_id):
    """删除历史记录"""
    try:
        # 路径遍历检测
        has_traversal, desc = detect_path_traversal(item_id)
        if has_traversal:
            return jsonify({'error': f'无效的记录 ID: {desc}'}), 400

        # 验证 item_id 格式（应该是 UUID 格式）
        import uuid
        try:
            uuid.UUID(item_id)
        except ValueError:
            return jsonify({'error': '无效的记录 ID 格式'}), 400

        if history_store.delete(item_id):
            return jsonify({'success': True})
        return jsonify({'error': '未找到记录'}), 404
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 503


@app.route('/api/history/clear', methods=['POST'])
def api_clear_history():
    """清空历史记录（保留收藏）"""
    try:
        deleted = history_store.clear_all()
        return jsonify({'success': True, 'deleted': deleted})
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 503


@app.route('/api/history/<item_id>/tags', methods=['GET'])
def api_get_history_tags(item_id):
    """获取历史记录的标签"""
    # 验证 ID 格式
    is_valid, error = validate_id(item_id)
    if not is_valid:
        return jsonify({'error': error}), 400

    for item in history_store.history:
        if item.id == item_id:
            return jsonify({'success': True, 'tags': item.tags})
    return jsonify({'error': '历史记录不存在'}), 404


@app.route('/api/history/<item_id>/tags', methods=['POST'])
def api_add_history_tag(item_id):
    """为历史记录添加标签"""
    # 验证 ID 格式
    is_valid, error = validate_id(item_id)
    if not is_valid:
        return jsonify({'error': error}), 400

    data = request.json
    if not data:
        return jsonify({'error': '缺少请求数据'}), 400

    tag = data.get('tag', '')
    # 验证标签（长度限制 + XSS 检测）
    is_valid, error = validate_field(tag, 'tag', max_length=50)
    if not is_valid:
        return jsonify({'error': error}), 400

    try:
        item = history_store.add_tag(item_id, tag)
        if item:
            return jsonify({'success': True, 'tags': item.tags})
        return jsonify({'error': '历史记录不存在'}), 404
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 503


@app.route('/api/history/<item_id>/tags/<tag>', methods=['DELETE'])
def api_remove_history_tag(item_id, tag):
    """从历史记录移除标签"""
    # 验证 ID 格式
    is_valid, error = validate_id(item_id)
    if not is_valid:
        return jsonify({'error': error}), 400

    # 验证标签
    is_valid, error = validate_field(tag, 'tag', max_length=50)
    if not is_valid:
        return jsonify({'error': error}), 400

    try:
        item = history_store.remove_tag(item_id, tag)
        if item:
            return jsonify({'success': True, 'tags': item.tags})
        return jsonify({'error': '历史记录不存在'}), 404
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 503


@app.route('/api/history/tags', methods=['GET'])
def api_get_all_tags():
    """获取所有标签（按使用频率排序）"""
    tags = history_store.get_all_tags()
    return jsonify({'success': True, 'tags': tags})


@app.route('/api/history/search/tags', methods=['POST'])
def api_search_by_tags():
    """按标签搜索历史记录"""
    data = request.json
    if not data:
        return jsonify({'error': '缺少请求数据'}), 400

    tags = data.get('tags', [])
    if not isinstance(tags, list):
        return jsonify({'error': 'tags 必须是数组'}), 400

    # 验证每个标签
    for tag in tags:
        is_valid, error = validate_field(tag, 'tag', max_length=50)
        if not is_valid:
            return jsonify({'error': error}), 400

    items = history_store.search_by_tags(tags)
    return jsonify({
        'success': True,
        'items': [asdict(item) for item in items],
        'count': len(items)
    })


@app.route('/api/detect-language', methods=['POST'])
def api_detect_language():
    """检测输入文本的语言"""
    try:
        data = request.json
        if not data:
            return jsonify({'error': '缺少请求数据'}), 400

        text = data.get('text', '').strip()
        if not text:
            return jsonify({'error': '请提供文本内容'}), 400

        # 验证文本长度
        if len(text) > 5000:
            return jsonify({'error': '文本过长，最多 5000 字符'}), 400

        # XSS 检测
        has_xss, desc = detect_xss(text)
        if has_xss:
            return jsonify({'error': f'文本包含不安全内容：{desc}'}), 400

        # 检测语言
        lang_code, confidence = detect_language(text)
        lang_name = get_language_name(lang_code)

        return jsonify({
            'success': True,
            'language': {
                'code': lang_code,
                'name': lang_name,
                'confidence': round(confidence, 2)
            }
        })

    except Exception as e:
        log_error(f'Language detection error: {str(e)}', exception=e)
        return jsonify({'error': '语言检测失败'}), 500


@app.route('/api/config', methods=['GET'])
def api_get_config():
    """获取配置"""
    config = get_config()
    # 不返回 API key
    config['api']['key'] = '***' if config['api'].get('key') else ''
    return jsonify(config)


@app.route('/api/config', methods=['POST'])
def api_save_config():
    """保存配置"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'provider': str, 'key': str, 'model': str, 'add_quality_tags': bool, 'quality_level': int},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        new_config = {
            "api": {
                "provider": data.get('provider', 'deepseek'),
                "key": data.get('key', ''),
                "model": data.get('model', 'deepseek-chat')
            },
            "prompt": {
                "add_quality_tags": data.get('add_quality_tags', True),
                "quality_level": data.get('quality_level', 9),
                "add_style": data.get('add_style', True)
            }
        }

        # 验证 API Key
        is_valid, error = validate_api_key(new_config['api']['key'])
        if not is_valid:
            return jsonify({'error': error}), 400

        # 验证长度
        if len(new_config['api']['provider']) > 50:
            return jsonify({'error': 'provider 过长'}), 400
        if len(new_config['api']['model']) > 100:
            return jsonify({'error': 'model 过长'}), 400

        # 保存
        try:
            with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
                yaml.dump(new_config, f, allow_unicode=True, default_flow_style=False)
        except PermissionError:
            return jsonify({'error': '保存失败：没有文件写入权限'}), 503
        except OSError as e:
            return jsonify({'error': '保存失败：' + str(e)}), 503

        return jsonify({'success': True})

    except ValueError as e:
        return jsonify({'error': '参数错误：' + str(e)}), 400
    except Exception as e:
        return jsonify({'error': '保存失败：' + str(e)}), 500


@app.route('/api/config/test', methods=['POST'])
def api_test_connection():
    """测试 API 连接"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'key': str, 'provider': str, 'model': str},
            strict=False
        )
        if not is_valid:
            return jsonify({'success': False, 'message': error})

        api_key = data.get('key', '')
        provider = data.get('provider', 'deepseek')
        model = data.get('model', 'deepseek-chat')

        # 验证 API Key
        is_valid, error = validate_api_key(api_key)
        if not is_valid:
            return jsonify({'success': False, 'message': error})

        gen = PromptGenerator({
            "api": {
                "provider": provider,
                "key": api_key,
                "model": model
            }
        })

        # 发送测试请求
        messages = [{"role": "user", "content": "Hello"}]
        result = gen._call_api(messages)

        return jsonify({'success': True, 'message': '连接成功！'})

    except Exception as e:
        return jsonify({'success': False, 'message': f'连接失败：{str(e)}'})


# ==================== 全局错误处理器 ====================

@app.errorhandler(413)
def request_entity_too_large(error):
    """处理请求体过大的错误"""
    log_warning('Request entity too large', content_length=request.content_length)
    return jsonify({'error': f'请求体过大，最大支持 {MAX_CONTENT_LENGTH // 1024 // 1024}MB'}), 413


@app.errorhandler(414)
def request_uri_too_large(error):
    """处理请求 URI 过大的错误"""
    log_warning('Request URI too long')
    return jsonify({'error': '请求 URI 过长'}), 414


@app.errorhandler(500)
def internal_server_error(error):
    """处理内部错误"""
    log_error('Internal server error', exception=error)
    return jsonify({'error': '服务器内部错误'}), 500


@app.errorhandler(404)
def not_found(error):
    """处理 404 错误"""
    log_warning('Resource not found', path=request.path)
    return jsonify({'error': '资源未找到'}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    """处理方法不允许的错误"""
    log_warning('Method not allowed', method=request.method, path=request.path)
    return jsonify({'error': '方法不允许'}), 405


@app.errorhandler(408)
def request_timeout(error):
    """处理请求超时的错误"""
    log_warning('Request timeout', path=request.path)
    return jsonify({'error': '请求超时'}), 408


@app.route('/api/batch', methods=['POST'])
def api_batch_generate():
    """批量生成"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'lines': list, 'style': str, 'mode': str, 'concurrency': int},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        lines = data.get('lines', [])
        style = data.get('style', '无')
        mode = data.get('mode', 'parallel')
        concurrency = data.get('concurrency', 3)

        # 验证列表
        if not isinstance(lines, list):
            return jsonify({'error': 'lines 必须是数组'}), 400
        if len(lines) > 50:
            return jsonify({'error': '批量生成最多支持 50 条'}), 400
        if len(lines) == 0:
            return jsonify({'error': '没有有效的输入'}), 400

        # 验证每一项
        for i, line in enumerate(lines):
            if not isinstance(line, str):
                return jsonify({'error': f'第 {i+1} 条输入必须是字符串'}), 400
            if len(line) > 2000:
                return jsonify({'error': f'第 {i+1} 条输入过长'}), 400
            has_xss, desc = detect_xss(line)
            if has_xss:
                return jsonify({'error': f'第 {i+1} 条输入包含不安全内容：{desc}'}), 400

        # 验证并发数
        if not isinstance(concurrency, int) or concurrency < 1 or concurrency > 10:
            return jsonify({'error': '并发数必须在 1-10 之间'}), 400

        # 验证模式
        if mode not in ['parallel', 'serial']:
            return jsonify({'error': '无效的生成模式'}), 400

        gen = get_generator()
        results = []

        if mode == 'serial':
            # 串行生成
            for line in lines:
                try:
                    result = gen.generate(line.strip(), style, 'positive')
                    results.append({'input': line, 'output': result, 'success': True})
                except Exception as e:
                    results.append({'input': line, 'output': str(e), 'success': False})
        else:
            # 并行生成（限制并发）
            import concurrent.futures
            from threading import Semaphore

            semaphore = Semaphore(concurrency)

            def generate_with_limit(text):
                with semaphore:
                    try:
                        result = gen.generate(text.strip(), style, 'positive')
                        return {'input': text, 'output': result, 'success': True}
                    except Exception as e:
                        return {'input': text, 'output': str(e), 'success': False}

            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
                futures = [executor.submit(generate_with_limit, line) for line in lines]
                results = [f.result() for f in concurrent.futures.as_completed(futures)]

        # 保存到历史（只保存成功的）
        for r in results:
            if r['success']:
                history_store.add(r['input'], r['output'], style)

        return jsonify({'success': True, 'results': results})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/batch/stream', methods=['POST'])
def api_batch_generate_stream():
    """批量生成 - SSE 实时进度推送"""
    from flask import Response
    import queue
    import json

    def generate_stream():
        try:
            data = request.json

            # 验证
            lines = data.get('lines', [])
            style = data.get('style', '无')
            mode = data.get('mode', 'serial')  # 流式只支持串行
            concurrency = data.get('concurrency', 1)

            if not lines or len(lines) > 50:
                yield f"data: {json.dumps({'error': '无效的输入数量'})}\n\n"
                return

            total = len(lines)
            gen = get_generator()
            success_count = 0
            fail_count = 0

            # 发送开始事件
            yield f"data: {json.dumps({'type': 'start', 'total': total})}\n\n"

            for i, line in enumerate(lines):
                try:
                    result = gen.generate(line.strip(), style, 'positive')
                    success_count += 1

                    # 保存到历史
                    history_store.add(line, result, style)

                    # 发送进度事件
                    progress_data = {
                        'type': 'progress',
                        'index': i + 1,
                        'total': total,
                        'success': True,
                        'input': line[:50] + '...' if len(line) > 50 else line,
                        'output': result[:100] + '...' if len(result) > 100 else result,
                        'successCount': success_count,
                        'failCount': fail_count
                    }
                    yield f"data: {json.dumps(progress_data, ensure_ascii=False)}\n\n"

                except Exception as e:
                    fail_count += 1
                    progress_data = {
                        'type': 'progress',
                        'index': i + 1,
                        'total': total,
                        'success': False,
                        'input': line[:50] + '...' if len(line) > 50 else line,
                        'error': str(e),
                        'successCount': success_count,
                        'failCount': fail_count
                    }
                    yield f"data: {json.dumps(progress_data, ensure_ascii=False)}\n\n"

            # 发送完成事件
            yield f"data: {json.dumps({'type': 'complete', 'total': total, 'successCount': success_count, 'failCount': fail_count})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return Response(
        generate_stream(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'
        }
    )


# ==================== 模板库 API ====================

@app.route('/api/templates', methods=['GET'])
def api_get_templates():
    """获取所有模板"""
    try:
        templates = load_templates()
        return jsonify(templates)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/templates', methods=['POST'])
def api_save_template():
    """保存新模板"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'name': str, 'content': str, 'category': str, 'tags': list},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        name = data.get('name', '').strip()
        content = data.get('content', '').strip()
        category = data.get('category', '未分类')
        tags = data.get('tags', [])

        # 长度验证
        if len(name) > 100:
            return jsonify({'error': '模板名称过长'}), 400
        if len(content) > 5000:
            return jsonify({'error': '模板内容过长'}), 400
        if len(category) > 50:
            return jsonify({'error': '分类名称过长'}), 400

        # 标签验证
        if not isinstance(tags, list):
            return jsonify({'error': 'tags 必须是数组'}), 400
        if len(tags) > 20:
            return jsonify({'error': '标签数量不能超过 20 个'}), 400
        for tag in tags:
            if not isinstance(tag, str):
                return jsonify({'error': '标签必须是字符串'}), 400
            if len(tag) > 50:
                return jsonify({'error': '标签过长'}), 400

        # XSS 检测
        for field_name, value in [('name', name), ('content', content), ('category', category)]:
            has_xss, desc = detect_xss(value)
            if has_xss:
                return jsonify({'error': f'{field_name} 包含不安全内容：{desc}'}), 400

        # 验证
        if not name:
            return jsonify({'error': '模板名称不能为空'}), 400
        if not content:
            return jsonify({'error': '模板内容不能为空'}), 400

        # 加载现有用户模板
        user_templates = []
        try:
            with open(TEMPLATES_PATH, 'r', encoding='utf-8') as f:
                user_templates = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            user_templates = []

        # 检查重名
        for t in user_templates:
            if t['name'] == name:
                return jsonify({'error': '模板名称已存在'}), 409

        # 创建新模板
        import uuid
        from datetime import datetime, timezone
        new_template = {
            'id': str(uuid.uuid4()),
            'name': name,
            'content': content,
            'category': category,
            'tags': tags,
            'createdAt': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'isBuiltIn': False
        }

        user_templates.append(new_template)
        save_user_templates(user_templates)

        return jsonify({'success': True, 'template': new_template})

    except RuntimeError as e:
        # 文件保存错误（权限、磁盘等）
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        return jsonify({'error': '保存失败：' + str(e)}), 500


@app.route('/api/templates/<template_id>', methods=['DELETE'])
def api_delete_template(template_id):
    """删除模板"""
    try:
        # 路径遍历检测
        has_traversal, desc = detect_path_traversal(template_id)
        if has_traversal:
            return jsonify({'error': f'无效的模板 ID: {desc}'}), 400

        # 验证 template_id 格式（应该是 UUID 格式）
        import uuid
        try:
            uuid.UUID(template_id)
        except ValueError:
            return jsonify({'error': '无效的模板 ID 格式'}), 400

        # 加载用户模板
        user_templates = []
        try:
            with open(TEMPLATES_PATH, 'r', encoding='utf-8') as f:
                user_templates = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return jsonify({'error': '未找到模板'}), 404

        # 查找并删除
        original_count = len(user_templates)
        user_templates = [t for t in user_templates if t['id'] != template_id]

        if len(user_templates) == original_count:
            return jsonify({'error': '未找到模板'}), 404

        save_user_templates(user_templates)
        return jsonify({'success': True})

    except RuntimeError as e:
        # 文件保存错误（权限、磁盘等）
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        return jsonify({'error': '删除失败：' + str(e)}), 500


@app.route('/api/templates/<template_id>', methods=['PUT'])
def api_update_template(template_id):
    """更新模板"""
    try:
        # 路径遍历检测
        has_traversal, desc = detect_path_traversal(template_id)
        if has_traversal:
            return jsonify({'error': f'无效的模板 ID: {desc}'}), 400

        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'content': str},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        content = data.get('content', '').strip()

        # XSS 检测
        has_xss, desc = detect_xss(content)
        if has_xss:
            return jsonify({'error': f'模板内容包含不安全内容：{desc}'}), 400

        # 长度验证
        if content and len(content) > 5000:
            return jsonify({'error': '模板内容过长'}), 400

        # 加载用户模板
        user_templates = []
        try:
            with open(TEMPLATES_PATH, 'r', encoding='utf-8') as f:
                user_templates = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return jsonify({'error': '未找到模板'}), 404

        # 查找并更新
        for t in user_templates:
            if t['id'] == template_id:
                if content:
                    t['content'] = content
                if data.get('name'):
                    name = data['name'].strip()
                    has_xss, desc = detect_xss(name)
                    if has_xss:
                        return jsonify({'error': f'模板名称包含不安全内容：{desc}'}), 400
                    if len(name) > 100:
                        return jsonify({'error': '模板名称过长'}), 400
                    t['name'] = name
                if data.get('category'):
                    category = data['category']
                    has_xss, desc = detect_xss(category)
                    if has_xss:
                        return jsonify({'error': f'分类名称包含不安全内容：{desc}'}), 400
                    if len(category) > 50:
                        return jsonify({'error': '分类名称过长'}), 400
                    t['category'] = category
                if data.get('tags') is not None:
                    tags = data['tags']
                    if not isinstance(tags, list):
                        return jsonify({'error': 'tags 必须是数组'}), 400
                    if len(tags) > 20:
                        return jsonify({'error': '标签数量不能超过 20 个'}), 400
                    t['tags'] = tags

                save_user_templates(user_templates)
                return jsonify({'success': True, 'template': t})

        return jsonify({'error': '未找到模板'}), 404

    except RuntimeError as e:
        # 文件保存错误（权限、磁盘等）
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        return jsonify({'error': '更新失败：' + str(e)}), 500


@app.route('/api/wordbank', methods=['GET'])
def api_get_wordbank():
    """获取词库"""
    try:
        wordbank = load_wordbank()
        return jsonify(wordbank)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== Prompt 优化 API ====================

@app.route('/api/enhance', methods=['POST'])
def api_enhance_prompt():
    """增强 prompt"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'prompt': str, 'type': str},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        prompt = data.get('prompt', '').strip()
        enhancement_type = data.get('type', 'general')

        # 长度验证
        if len(prompt) > 5000:
            return jsonify({'error': 'Prompt 过长'}), 400

        # XSS 检测
        has_xss, desc = detect_xss(prompt)
        if has_xss:
            return jsonify({'error': f'Prompt 包含不安全内容：{desc}'}), 400

        if not prompt:
            return jsonify({'error': 'Prompt 不能为空'}), 400

        gen = get_generator()
        result = gen.enhance_prompt(prompt, enhancement_type)

        return jsonify({
            'success': True,
            'enhanced': result['enhanced'],
            'changes': result['changes'],
            'tips': result['tips']
        })

    except Exception as e:
        return jsonify({'error': '增强失败：' + str(e)}), 500


@app.route('/api/smart-negative', methods=['POST'])
def api_smart_negative():
    """智能生成 Negative Prompt"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'positive': str, 'type': str},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        positive = data.get('positive', '').strip()
        negative_type = data.get('type', 'general')

        # 长度验证
        if len(positive) > 5000:
            return jsonify({'error': 'Positive Prompt 过长'}), 400

        # XSS 检测
        has_xss, desc = detect_xss(positive)
        if has_xss:
            return jsonify({'error': f'Positive Prompt 包含不安全内容：{desc}'}), 400

        if not positive:
            return jsonify({'error': 'Positive Prompt 不能为空'}), 400

        gen = get_generator()
        result = gen.smart_negative(positive, negative_type)

        return jsonify({
            'success': True,
            'negative': result['negative'],
            'reasoning': result['reasoning']
        })

    except Exception as e:
        return jsonify({'error': '生成失败：' + str(e)}), 500


@app.route('/api/dual-generate', methods=['POST'])
def api_dual_generate():
    """双版本生成"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'positive': str, 'style': str},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        pos_text = data.get('positive', '').strip()
        style = data.get('style', '无')

        # 长度验证
        if len(pos_text) > 2000:
            return jsonify({'error': 'Positive Prompt 过长'}), 400

        # XSS 检测
        for field_name, value in [('positive', pos_text), ('style', style)]:
            has_xss, desc = detect_xss(value)
            if has_xss:
                return jsonify({'error': f'{field_name} 包含不安全内容：{desc}'}), 400

        if not pos_text:
            return jsonify({'error': '请输入描述'}), 400

        gen = get_generator()
        result = gen.generate_dual_version(pos_text, style)

        # 保存到历史（保存简洁版）
        history_store.add(pos_text, result['version_a'], style)

        return jsonify({
            'success': True,
            'version_a': result['version_a'],
            'version_b': result['version_b'],
            'comparison': result['comparison']
        })

    except Exception as e:
        return jsonify({'error': '生成失败：' + str(e)}), 500


@app.route('/api/variants', methods=['POST'])
def api_generate_variants():
    """生成表达变体"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'positive': str, 'style': str, 'variant_types': list},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        pos_text = data.get('positive', '').strip()
        style = data.get('style', '无')
        variant_types = data.get('variant_types', ['concise', 'detailed', 'creative'])

        # 长度验证
        if len(pos_text) > 2000:
            return jsonify({'error': 'Positive Prompt 过长'}), 400

        # XSS 检测
        for field_name, value in [('positive', pos_text), ('style', style)]:
            has_xss, desc = detect_xss(value)
            if has_xss:
                return jsonify({'error': f'{field_name} 包含不安全内容：{desc}'}), 400

        # 验证变体类型
        valid_types = ['concise', 'detailed', 'creative']
        variant_types = [v for v in variant_types if v in valid_types]
        if not variant_types:
            variant_types = ['concise', 'detailed', 'creative']

        if not pos_text:
            return jsonify({'error': '请输入描述'}), 400

        gen = get_generator()
        result = gen.generate_variants(pos_text, style, variant_types)

        # 保存到历史（保存第一个变体）
        if result.get('variants'):
            first_variant = result['variants'][0].get('prompt', '')
            history_store.add(pos_text, first_variant, style)

        return jsonify({
            'success': True,
            'variants': result['variants'],
            'comparison': result['comparison']
        })

    except Exception as e:
        return jsonify({'error': '生成失败：' + str(e)}), 500


@app.route('/api/suggest', methods=['POST'])
def api_suggest_improvements():
    """实时建议"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'chinese': str, 'partial': str},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        chinese = data.get('chinese', '').strip()
        partial = data.get('partial', '').strip()

        # 长度验证
        if len(chinese) > 2000:
            return jsonify({'error': '中文描述过长'}), 400

        # XSS 检测
        has_xss, desc = detect_xss(chinese)
        if has_xss:
            return jsonify({'error': f'中文描述包含不安全内容：{desc}'}), 400

        if not chinese:
            return jsonify({'suggestions': [], 'keywords': {}})

        gen = get_generator()
        result = gen.suggest_improvements(chinese, partial)

        return jsonify({
            'success': True,
            'suggestions': result['suggestions'],
            'keywords': result['keywords']
        })

    except Exception as e:
        return jsonify({'error': '建议生成失败：' + str(e)}), 500


@app.route('/api/style-preview/<style_name>', methods=['GET'])
def api_style_preview(style_name):
    """获取风格预览"""
    try:
        # XSS 检测
        has_xss, desc = detect_xss(style_name)
        if has_xss:
            return jsonify({'error': f'风格名称包含不安全内容：{desc}'}), 400

        # 获取风格信息
        styles = style_store.get_all()
        for style in styles:
            if style.name == style_name:
                return jsonify({
                    'success': True,
                    'name': style.name,
                    'prompt': style.prompt,
                    'category': style.category,
                    'is_builtin': style.is_builtin
                })

        return jsonify({'error': '未找到风格'}), 404

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/classify', methods=['POST'])
def api_classify():
    """将中文描述分类成五个层次"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'chinese': str},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        chinese = data.get('chinese', '').strip()

        # 长度验证
        if len(chinese) > 2000:
            return jsonify({'error': '中文描述过长'}), 400

        # XSS 检测
        has_xss, desc = detect_xss(chinese)
        if has_xss:
            return jsonify({'error': f'中文描述包含不安全内容：{desc}'}), 400

        if not chinese:
            return jsonify({'error': '请输入中文描述'}), 400

        gen = get_generator()
        classifier = LayerClassifier(gen)
        layers = classifier.classify(chinese)

        return jsonify({
            'success': True,
            'layers': layers
        })

    except RuntimeError as e:
        log_error(f'Runtime error in classify: {str(e)}', exception=e)
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        log_error(f'Unexpected error in classify: {str(e)}', exception=e)
        return jsonify({'error': '分层失败：' + str(e)}), 500


@app.route('/api/optimize', methods=['POST'])
def api_optimize():
    """一键优化各层次描述"""
    try:
        data = request.json

        # 验证 JSON schema
        is_valid, error = validate_json_schema(
            data,
            {'layers': dict},
            strict=False
        )
        if not is_valid:
            return jsonify({'error': error}), 400

        layers = data.get('layers', {})

        # 验证各层次
        for layer_name in ['subject', 'environment', 'lighting', 'composition', 'quality']:
            layer_value = layers.get(layer_name, '')
            if not isinstance(layer_value, str):
                return jsonify({'error': f'{layer_name} 必须是字符串'}), 400
            if len(layer_value) > 2000:
                return jsonify({'error': f'{layer_name} 过长'}), 400
            # XSS 检测
            has_xss, desc = detect_xss(layer_value)
            if has_xss:
                return jsonify({'error': f'{layer_name} 包含不安全内容：{desc}'}), 400

        gen = get_generator()
        classifier = LayerClassifier(gen)
        optimized = classifier.optimize(layers)

        return jsonify({
            'success': True,
            'layers': optimized,
            'combined': optimized.get('combined', classifier.combine_layers(optimized))
        })

    except RuntimeError as e:
        log_error(f'Runtime error in optimize: {str(e)}', exception=e)
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        log_error(f'Unexpected error in optimize: {str(e)}', exception=e)
        return jsonify({'error': '优化失败：' + str(e)}), 500


@app.route('/api/style-suggestion', methods=['POST'])
def api_style_suggestion():
    """获取风格推荐和冲突检测"""
    try:
        data = request.json

        chinese = data.get('chinese', '').strip()
        styles = data.get('styles', [])

        # 验证
        if not isinstance(styles, list):
            return jsonify({'error': 'styles 必须是数组'}), 400

        # XSS 检测
        has_xss, desc = detect_xss(chinese)
        if has_xss:
            return jsonify({'error': f'中文描述包含不安全内容：{desc}'}), 400

        for style in styles:
            if not isinstance(style, str):
                return jsonify({'error': '风格名称必须是字符串'}), 400
            has_xss, desc = detect_xss(style)
            if has_xss:
                return jsonify({'error': f'风格名称包含不安全内容：{desc}'}), 400

        gen = get_generator()
        merger = StyleMerger(gen)
        suggestion = merger.get_style_suggestion(chinese, styles)

        return jsonify({
            'success': True,
            'conflicts': suggestion['conflicts'],
            'recommendations': suggestion['recommendations'],
            'has_conflicts': suggestion['has_conflicts']
        })

    except Exception as e:
        log_error(f'Unexpected error in style-suggestion: {str(e)}', exception=e)
        return jsonify({'error': '风格建议失败：' + str(e)}), 500


# ==================== Inpaint 图片优化 API ====================

@app.route('/api/sd/status', methods=['GET'])
def api_sd_status():
    """检查 SD WebUI 连接状态"""
    try:
        client = get_sd_client(CONFIG_PATH)
        connected, models = client.check_connection()
        current_model = client.get_current_model() if connected else None

        return jsonify({
            'connected': connected,
            'models': models,
            'current_model': current_model
        })
    except Exception as e:
        log_error(f'Error checking SD status: {str(e)}', exception=e)
        return jsonify({'connected': False, 'error': str(e)})


@app.route('/api/inpaint', methods=['POST'])
def api_inpaint():
    """执行图片 Inpainting 修复"""
    try:
        data = request.json

        # 获取参数
        image_base64 = data.get('image', '')
        mask_base64 = data.get('mask', '')
        problem_type = data.get('problem_type', 'artifact')
        subtype = data.get('subtype', 'general')
        description = data.get('description', '')
        style = data.get('style', '')

        # 参数验证
        if not image_base64:
            return jsonify({'error': '请上传图片'}), 400
        if not mask_base64:
            return jsonify({'error': '请标注修复区域'}), 400

        # 移除 base64 前缀（如果有）
        if ',' in image_base64:
            image_base64 = image_base64.split(',')[1]
        if ',' in mask_base64:
            mask_base64 = mask_base64.split(',')[1]

        # 获取修复 prompt
        positive_prompt, negative_prompt = generate_inpaint_prompt(
            problem_type=problem_type,
            subtype=subtype,
            description=description,
            style=style
        )

        log_info('Inpaint request', problem_type=problem_type, subtype=subtype)

        # 调用 SD WebUI
        client = get_sd_client(CONFIG_PATH)

        # 检查连接
        connected, _ = client.check_connection()
        if not connected:
            return jsonify({'error': 'SD WebUI 未连接，请确认服务已启动'}), 503

        # 执行 inpainting
        success, message, result_base64 = client.inpaint(
            image_base64=image_base64,
            mask_base64=mask_base64,
            prompt=positive_prompt,
            negative_prompt=negative_prompt,
            steps=25,
            denoising_strength=0.75
        )

        if not success:
            return jsonify({'error': message}), 500

        return jsonify({
            'success': True,
            'image': result_base64,
            'prompt': positive_prompt,
            'negative_prompt': negative_prompt
        })

    except Exception as e:
        log_error(f'Unexpected error in inpaint: {str(e)}', exception=e)
        return jsonify({'error': '修复失败：' + str(e)}), 500


@app.route('/api/inpaint/options', methods=['GET'])
def api_inpaint_options():
    """获取 Inpaint 选项（问题类型等）"""
    try:
        options = get_problem_type_options()
        return jsonify({
            'success': True,
            'problem_types': options
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("=" * 50)
    print("  AI Prompt Generator - Web Version")
    print("=" * 50)

    # 加载拓展包
    print("\n[Extensions] 正在加载拓展包...")
    load_extensions()
    print(f"[Extensions] 已加载 {len(extension_styles)} 个风格，{len(extension_words)} 组词汇，{len(extension_templates)} 个模板\n")

    print(f"  启动服务器...")
    print(f"  访问地址：http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)
