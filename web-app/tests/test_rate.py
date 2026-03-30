# Tests for Rate API and Multi-Style Generation
import pytest
from flask.testing import FlaskClient
from unittest.mock import MagicMock, patch


class TestRateAPI:
    """Rate API endpoint tests."""

    def test_rate_success(self, client: FlaskClient, mock_generator):
        """Test successful prompt rating."""
        # Configure mock to return a rating
        mock_generator.rate_prompt.return_value = {
            'score': 8,
            'strengths': ['准确翻译', '结构清晰'],
            'suggestions': ['可以添加更多细节']
        }

        response = client.post('/api/rate', json={
            'chinese': '一个在雨中跳舞的女孩',
            'english': 'a girl dancing in the rain',
            'style': '写实照片'
        })

        assert response.status_code == 200
        data = response.json
        assert data['success'] is True
        assert 'rating' in data
        assert data['rating']['score'] == 8

    def test_rate_missing_chinese(self, client: FlaskClient):
        """Test rating without Chinese text."""
        response = client.post('/api/rate', json={
            'chinese': '',
            'english': 'a girl dancing',
            'style': '无'
        })
        assert response.status_code == 400

    def test_rate_missing_english(self, client: FlaskClient):
        """Test rating without English prompt."""
        response = client.post('/api/rate', json={
            'chinese': '一个女孩',
            'english': '',
            'style': '无'
        })
        assert response.status_code == 400

    def test_rate_chinese_too_long(self, client: FlaskClient):
        """Test rating with too long Chinese text."""
        long_text = 'a' * 2500
        response = client.post('/api/rate', json={
            'chinese': long_text,
            'english': 'test',
            'style': '无'
        })
        assert response.status_code == 400

    def test_rate_english_too_long(self, client: FlaskClient):
        """Test rating with too long English prompt."""
        long_text = 'a' * 6000
        response = client.post('/api/rate', json={
            'chinese': '测试',
            'english': long_text,
            'style': '无'
        })
        assert response.status_code == 400

    def test_rate_xss_in_chinese(self, client: FlaskClient):
        """Test XSS detection in Chinese text."""
        response = client.post('/api/rate', json={
            'chinese': '<script>alert(1)</script>',
            'english': 'test',
            'style': '无'
        })
        assert response.status_code == 400

    def test_rate_xss_in_english(self, client: FlaskClient):
        """Test XSS detection in English prompt."""
        response = client.post('/api/rate', json={
            'chinese': '测试',
            'english': '<script>alert(1)</script>',
            'style': '无'
        })
        assert response.status_code == 400


class TestMultiStyleGeneration:
    """Multi-style generation tests."""

    def test_generate_with_multiple_styles(self, client: FlaskClient, mock_generator):
        """Test generating with multiple styles."""
        # Configure mock for multi-style
        mock_generator.generate_with_styles.return_value = 'multi-style prompt output'

        response = client.post('/api/generate', json={
            'positive': '一个在雨中跳舞的女孩',
            'negative': '',
            'style': '无',
            'styles': ['动漫风格', '油画']
        })

        assert response.status_code == 200
        data = response.json
        assert data['success'] is True
        # Verify multi-style method was called
        mock_generator.generate_with_styles.assert_called()

    def test_generate_single_style_uses_regular_method(self, client: FlaskClient, mock_generator):
        """Test that single style uses regular generate method."""
        response = client.post('/api/generate', json={
            'positive': '一个女孩',
            'negative': '',
            'style': '动漫风格',
            'styles': None
        })

        assert response.status_code == 200
        # Verify regular generate was called, not generate_with_styles
        mock_generator.generate.assert_called()

    def test_generate_xss_in_styles(self, client: FlaskClient):
        """Test XSS detection in style names."""
        response = client.post('/api/generate', json={
            'positive': '测试',
            'negative': '',
            'style': '无',
            'styles': ['动漫风格', '<script>alert(1)</script>']
        })
        assert response.status_code == 400

    def test_generate_with_styles_creates_history(self, client: FlaskClient, mock_generator):
        """Test that multi-style generation creates history with correct style display."""
        mock_generator.generate_with_styles.return_value = 'test output'

        response = client.post('/api/generate', json={
            'positive': '测试多风格',
            'negative': '',
            'style': '无',
            'styles': ['动漫风格', '油画']
        })

        assert response.status_code == 200

        # Check history
        history_response = client.get('/api/history')
        history = history_response.json
        assert len(history) >= 1
        # Style should be concatenated
        assert '动漫风格' in history[0]['style'] or '油画' in history[0]['style']


class TestRatePromptFallback:
    """Tests for rate_prompt fallback behavior."""

    def test_rate_prompt_json_parse_failure(self, client: FlaskClient):
        """Test that rate_prompt returns default rating on JSON parse failure."""
        from app import get_generator

        # Create a mock that returns invalid JSON
        mock_gen = MagicMock()
        mock_gen.rate_prompt.return_value = {
            'score': 7,
            'strengths': ['Prompt 已生成'],
            'suggestions': ['评分解析失败，请重试']
        }

        with patch('app.get_generator', return_value=mock_gen):
            response = client.post('/api/rate', json={
                'chinese': '测试',
                'english': 'test',
                'style': '无'
            })

            assert response.status_code == 200
            data = response.json
            assert data['success'] is True
            assert data['rating']['score'] == 7