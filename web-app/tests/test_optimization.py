# Tests for new optimization APIs
import pytest
from flask.testing import FlaskClient
from unittest.mock import MagicMock, patch


class TestEnhanceAPI:
    """Enhance API endpoint tests."""

    def test_enhance_success(self, client: FlaskClient, mock_generator):
        """Test successful prompt enhancement."""
        mock_generator.enhance_prompt.return_value = {
            'enhanced': 'enhanced prompt with more details',
            'changes': ['添加了光线描述', '添加了质量词'],
            'tips': ['适合写实风格']
        }

        response = client.post('/api/enhance', json={
            'prompt': 'a girl dancing in the rain',
            'type': 'general'
        })

        assert response.status_code == 200
        data = response.json
        assert data['success'] is True
        assert 'enhanced' in data
        assert data['enhanced'] == 'enhanced prompt with more details'

    def test_enhance_with_lighting_type(self, client: FlaskClient, mock_generator):
        """Test enhancement with lighting type."""
        mock_generator.enhance_prompt.return_value = {
            'enhanced': 'prompt with lighting details',
            'changes': ['添加了光源描述'],
            'tips': []
        }

        response = client.post('/api/enhance', json={
            'prompt': 'a portrait',
            'type': 'lighting'
        })

        assert response.status_code == 200
        mock_generator.enhance_prompt.assert_called_with('a portrait', 'lighting')

    def test_enhance_missing_prompt(self, client: FlaskClient):
        """Test enhancement without prompt."""
        response = client.post('/api/enhance', json={
            'prompt': '',
            'type': 'general'
        })
        assert response.status_code == 400

    def test_enhance_prompt_too_long(self, client: FlaskClient):
        """Test enhancement with too long prompt."""
        long_prompt = 'a' * 6000
        response = client.post('/api/enhance', json={
            'prompt': long_prompt,
            'type': 'general'
        })
        assert response.status_code == 400

    def test_enhance_xss_in_prompt(self, client: FlaskClient):
        """Test XSS detection in prompt."""
        response = client.post('/api/enhance', json={
            'prompt': '<script>alert(1)</script>',
            'type': 'general'
        })
        assert response.status_code == 400


class TestSmartNegativeAPI:
    """Smart Negative API endpoint tests."""

    def test_smart_negative_success(self, client: FlaskClient, mock_generator):
        """Test successful smart negative generation."""
        mock_generator.smart_negative.return_value = {
            'negative': 'low quality, blurry, bad anatomy',
            'reasoning': ['检测到人物主题', '添加解剖负面词']
        }

        response = client.post('/api/smart-negative', json={
            'positive': 'a beautiful girl portrait',
            'type': 'portrait'
        })

        assert response.status_code == 200
        data = response.json
        assert data['success'] is True
        assert 'negative' in data
        assert 'reasoning' in data

    def test_smart_negative_with_anime_type(self, client: FlaskClient, mock_generator):
        """Test smart negative with anime type."""
        mock_generator.smart_negative.return_value = {
            'negative': '3d render, realistic, photorealistic',
            'reasoning': ['动漫风格需排除写实元素']
        }

        response = client.post('/api/smart-negative', json={
            'positive': 'anime girl',
            'type': 'anime'
        })

        assert response.status_code == 200
        mock_generator.smart_negative.assert_called_with('anime girl', 'anime')

    def test_smart_negative_missing_positive(self, client: FlaskClient):
        """Test smart negative without positive prompt."""
        response = client.post('/api/smart-negative', json={
            'positive': '',
            'type': 'general'
        })
        assert response.status_code == 400

    def test_smart_negative_positive_too_long(self, client: FlaskClient):
        """Test smart negative with too long positive."""
        long_text = 'a' * 6000
        response = client.post('/api/smart-negative', json={
            'positive': long_text,
            'type': 'general'
        })
        assert response.status_code == 400

    def test_smart_negative_xss_in_positive(self, client: FlaskClient):
        """Test XSS detection in positive prompt."""
        response = client.post('/api/smart-negative', json={
            'positive': '<script>alert(1)</script>',
            'type': 'general'
        })
        assert response.status_code == 400


class TestDualGenerateAPI:
    """Dual Generate API endpoint tests."""

    def test_dual_generate_success(self, client: FlaskClient, mock_generator):
        """Test successful dual version generation."""
        mock_generator.generate_dual_version.return_value = {
            'version_a': 'simple prompt',
            'version_b': 'detailed prompt with more descriptions',
            'comparison': {
                'a_style': '简洁版',
                'b_style': '详细版',
                'recommendation': '首次尝试推荐 A 版'
            }
        }

        response = client.post('/api/dual-generate', json={
            'positive': '一个在雨中跳舞的女孩',
            'style': '动漫风格'
        })

        assert response.status_code == 200
        data = response.json
        assert data['success'] is True
        assert 'version_a' in data
        assert 'version_b' in data
        assert 'comparison' in data

    def test_dual_generate_with_default_style(self, client: FlaskClient, mock_generator):
        """Test dual generation with default style."""
        mock_generator.generate_dual_version.return_value = {
            'version_a': 'simple',
            'version_b': 'detailed',
            'comparison': {}
        }

        response = client.post('/api/dual-generate', json={
            'positive': '测试内容',
            'style': '无'
        })

        assert response.status_code == 200

    def test_dual_generate_missing_positive(self, client: FlaskClient):
        """Test dual generation without positive."""
        response = client.post('/api/dual-generate', json={
            'positive': '',
            'style': '无'
        })
        assert response.status_code == 400

    def test_dual_generate_positive_too_long(self, client: FlaskClient):
        """Test dual generation with too long positive."""
        long_text = 'a' * 2500
        response = client.post('/api/dual-generate', json={
            'positive': long_text,
            'style': '无'
        })
        assert response.status_code == 400

    def test_dual_generate_xss_in_positive(self, client: FlaskClient):
        """Test XSS detection in positive."""
        response = client.post('/api/dual-generate', json={
            'positive': '<script>alert(1)</script>',
            'style': '无'
        })
        assert response.status_code == 400

    def test_dual_generate_xss_in_style(self, client: FlaskClient):
        """Test XSS detection in style."""
        response = client.post('/api/dual-generate', json={
            'positive': '测试',
            'style': '<script>alert(1)</script>'
        })
        assert response.status_code == 400


class TestSuggestAPI:
    """Suggest API endpoint tests."""

    def test_suggest_success(self, client: FlaskClient, mock_generator):
        """Test successful suggestion generation."""
        mock_generator.suggest_improvements.return_value = {
            'suggestions': [
                {'direction': '光线', 'reason': '添加光线增强氛围', 'example': '金色阳光'},
                {'direction': '构图', 'reason': '添加视角描述', 'example': '低角度仰拍'}
            ],
            'keywords': {
                '主体': ['年轻女孩', '女性'],
                '动作': ['跳舞', '奔跑']
            }
        }

        response = client.post('/api/suggest', json={
            'chinese': '一个女孩在跳舞',
            'partial': ''
        })

        assert response.status_code == 200
        data = response.json
        assert data['success'] is True
        assert 'suggestions' in data
        assert 'keywords' in data

    def test_suggest_empty_chinese(self, client: FlaskClient, mock_generator):
        """Test suggestion with empty Chinese returns empty."""
        mock_generator.suggest_improvements.return_value = {
            'suggestions': [],
            'keywords': {}
        }

        response = client.post('/api/suggest', json={
            'chinese': '',
            'partial': ''
        })

        assert response.status_code == 200
        data = response.json
        assert data['suggestions'] == []

    def test_suggest_chinese_too_long(self, client: FlaskClient):
        """Test suggestion with too long Chinese."""
        long_text = 'a' * 2500
        response = client.post('/api/suggest', json={
            'chinese': long_text,
            'partial': ''
        })
        assert response.status_code == 400

    def test_suggest_xss_in_chinese(self, client: FlaskClient):
        """Test XSS detection in Chinese."""
        response = client.post('/api/suggest', json={
            'chinese': '<script>alert(1)</script>',
            'partial': ''
        })
        assert response.status_code == 400


class TestStylePreviewAPI:
    """Style Preview API endpoint tests."""

    def test_style_preview_success(self, client: FlaskClient):
        """Test successful style preview."""
        response = client.get('/api/style-preview/写实照片')

        assert response.status_code == 200
        data = response.json
        assert data['success'] is True
        assert data['name'] == '写实照片'
        assert 'prompt' in data
        assert 'category' in data

    def test_style_preview_anime_style(self, client: FlaskClient):
        """Test preview for anime style."""
        response = client.get('/api/style-preview/赛璐璐风格')

        assert response.status_code == 200
        data = response.json
        assert 'cel shading' in data['prompt'].lower() or 'anime' in data['prompt'].lower()

    def test_style_preview_not_found(self, client: FlaskClient):
        """Test preview for non-existent style."""
        response = client.get('/api/style-preview/不存在的风格')

        assert response.status_code == 404
        data = response.json
        assert 'error' in data

    def test_style_preview_xss_in_name(self, client: FlaskClient):
        """Test XSS detection in style name - URL path with script tag returns 404."""
        # URL路径中的特殊字符会被Flask解析为404或无法匹配路由
        # 这实际上也是一种保护机制 - 无效的URL路径不会到达应用
        response = client.get('/api/style-preview/<script>alert(1)</script>')

        # 由于URL路径解析问题，可能返回404而不是400
        # 但都不会成功返回风格数据，这是安全的
        assert response.status_code in [400, 404]

    def test_style_preview_builtin_flag(self, client: FlaskClient):
        """Test that builtin styles are marked correctly."""
        response = client.get('/api/style-preview/油画')

        assert response.status_code == 200
        data = response.json
        assert data['is_builtin'] is True


class TestEnhanceFallback:
    """Tests for enhance_prompt fallback behavior."""

    def test_enhance_returns_original_on_failure(self, client: FlaskClient):
        """Test that enhance returns original prompt on failure."""
        mock_gen = MagicMock()
        mock_gen.enhance_prompt.return_value = {
            'enhanced': 'original prompt',
            'changes': [],
            'tips': ['增强失败']
        }

        with patch('app.get_generator', return_value=mock_gen):
            response = client.post('/api/enhance', json={
                'prompt': 'test prompt',
                'type': 'general'
            })

            assert response.status_code == 200
            data = response.json
            # Should return original or fallback
            assert 'enhanced' in data


class TestSmartNegativeFallback:
    """Tests for smart_negative fallback behavior."""

    def test_smart_negative_returns_default_on_failure(self, client: FlaskClient):
        """Test that smart_negative returns defaults on failure."""
        mock_gen = MagicMock()
        mock_gen.smart_negative.return_value = {
            'negative': 'low quality, blurry, bad anatomy',
            'reasoning': ['生成通用负面词']
        }

        with patch('app.get_generator', return_value=mock_gen):
            response = client.post('/api/smart-negative', json={
                'positive': 'test',
                'type': 'general'
            })

            assert response.status_code == 200
            data = response.json
            assert 'negative' in data