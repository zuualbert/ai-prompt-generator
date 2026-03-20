# -*- coding: utf-8 -*-
"""
AI Prompt Generator - Web Version
Flask 应用 - 将中文描述转换为 Stable Diffusion 英文 prompt
"""

import os
import json
import yaml
from flask import Flask, render_template, request, jsonify
from prompt_generator import PromptGenerator
from history_store import HistoryStore
from style_store import StyleStore
from security import (
    MAX_CONTENT_LENGTH,
    validate_request,
    validate_json_schema,
    validate_api_key,
    detect_xss,
    detect_path_traversal,
    sanitize_html,
    require_json,
)

app = Flask(__name__)

# 安全配置：最大请求大小（1MB）
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# 配置
CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.yaml')
TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), 'data', 'templates.json')
BUILTIN_TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), 'data', 'builtin_templates.json')

# 初始化存储器
history_store = HistoryStore()
style_store = StyleStore()
generator = None  # 延迟初始化


def load_templates():
    """加载所有模板（内置 + 用户）"""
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

    # 合并（内置在前，用户在后）
    return builtin + user_templates


def save_user_templates(templates):
    """保存用户模板"""
    try:
        with open(TEMPLATES_PATH, 'w', encoding='utf-8') as f:
            json.dump(templates, f, ensure_ascii=False, indent=2)
    except PermissionError:
        raise RuntimeError('保存失败：没有文件写入权限')
    except OSError as e:
        raise RuntimeError(f'保存失败：{str(e)}')


def load_wordbank():
    """加载词库"""
    try:
        with open(os.path.join(os.path.dirname(__file__), 'data', 'wordbank.json'), 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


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
    return render_template('index.html', config=config, styles=styles)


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

        # 长度验证
        if len(pos_text) > MAX_CONTENT_LENGTH // 2:  # 最多 500KB
            return jsonify({'error': 'Positive Prompt 过长'}), 400
        if len(neg_text) > MAX_CONTENT_LENGTH // 2:
            return jsonify({'error': 'Negative Prompt 过长'}), 400

        # XSS 检测
        for field_name, value in [('positive', pos_text), ('negative', neg_text), ('style', style)]:
            has_xss, desc = detect_xss(value)
            if has_xss:
                return jsonify({'error': f'{field_name} 包含不安全内容：{desc}'}), 400

        if not pos_text:
            return jsonify({'error': '请输入 Positive Prompt 描述'}), 400

        gen = get_generator()
        pos_english = gen.generate(pos_text, style, prompt_type='positive')
        neg_english = gen.generate(neg_text, style, prompt_type='negative')

        # 保存到历史
        history_store.add(pos_text, pos_english, style)

        return jsonify({
            'success': True,
            'positive': pos_english,
            'negative': neg_english
        })

    except RuntimeError as e:
        # 历史存储错误（权限、磁盘等）
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        return jsonify({'error': '生成失败：' + str(e)}), 500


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
    return jsonify({'error': f'请求体过大，最大支持 {MAX_CONTENT_LENGTH // 1024 // 1024}MB'}), 413


@app.errorhandler(414)
def request_uri_too_large(error):
    """处理请求 URI 过大的错误"""
    return jsonify({'error': '请求 URI 过长'}), 414


@app.errorhandler(500)
def internal_server_error(error):
    """处理内部错误"""
    return jsonify({'error': '服务器内部错误'}), 500


@app.errorhandler(404)
def not_found(error):
    """处理 404 错误"""
    return jsonify({'error': '资源未找到'}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    """处理方法不允许的错误"""
    return jsonify({'error': '方法不允许'}), 405


@app.errorhandler(408)
def request_timeout(error):
    """处理请求超时的错误"""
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
        from datetime import datetime
        new_template = {
            'id': str(uuid.uuid4()),
            'name': name,
            'content': content,
            'category': category,
            'tags': tags,
            'createdAt': datetime.utcnow().isoformat() + 'Z',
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


if __name__ == '__main__':
    print("=" * 50)
    print("  AI Prompt Generator - Web Version")
    print("=" * 50)
    print(f"  启动服务器...")
    print(f"  访问地址：http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)
