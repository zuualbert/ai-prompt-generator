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

app = Flask(__name__)

# 配置
CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.yaml')

# 初始化存储器
history_store = HistoryStore()
style_store = StyleStore()
generator = None  # 延迟初始化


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
        pos_text = data.get('positive', '').strip()
        neg_text = data.get('negative', '').strip()
        style = data.get('style', '无')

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

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/history', methods=['GET'])
def api_history():
    """获取历史记录"""
    query = request.args.get('q', '')
    filter_type = request.args.get('filter', 'all')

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
    item = history_store.toggle_favorite(item_id)
    if item:
        return jsonify({'success': True, 'is_favorite': item.is_favorite})
    return jsonify({'error': '未找到记录'}), 404


@app.route('/api/history/<item_id>', methods=['DELETE'])
def api_delete_history(item_id):
    """删除历史记录"""
    if history_store.delete(item_id):
        return jsonify({'success': True})
    return jsonify({'error': '未找到记录'}), 404


@app.route('/api/history/clear', methods=['POST'])
def api_clear_history():
    """清空历史记录（保留收藏）"""
    deleted = history_store.clear_all()
    return jsonify({'success': True, 'deleted': deleted})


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

        # 验证
        if not new_config['api']['key']:
            return jsonify({'error': 'API Key 不能为空'}), 400

        # 保存
        with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
            yaml.dump(new_config, f, allow_unicode=True, default_flow_style=False)

        return jsonify({'success': True})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/config/test', methods=['POST'])
def api_test_connection():
    """测试 API 连接"""
    try:
        data = request.json
        api_key = data.get('key', '')
        provider = data.get('provider', 'deepseek')
        model = data.get('model', 'deepseek-chat')

        if not api_key:
            return jsonify({'success': False, 'message': '请输入 API Key'})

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


@app.route('/api/batch', methods=['POST'])
def api_batch_generate():
    """批量生成"""
    try:
        data = request.json
        lines = data.get('lines', [])
        style = data.get('style', '无')
        mode = data.get('mode', 'parallel')
        concurrency = data.get('concurrency', 3)

        if not lines:
            return jsonify({'error': '没有有效的输入'}), 400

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


if __name__ == '__main__':
    print("=" * 50)
    print("  AI Prompt Generator - Web Version")
    print("=" * 50)
    print(f"  启动服务器...")
    print(f"  访问地址：http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)
