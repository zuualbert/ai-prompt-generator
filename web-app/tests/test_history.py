# Tests for History API
import pytest
from flask.testing import FlaskClient


class TestHistoryAPI:
    """History API endpoints tests."""

    def test_get_history_empty(self, client: FlaskClient):
        """Test getting history when empty."""
        response = client.get('/api/history')
        assert response.status_code == 200
        data = response.json
        assert isinstance(data, list)
        assert len(data) == 0

    def test_get_history_with_search(self, client: FlaskClient):
        """Test searching history."""
        response = client.get('/api/history?q=test')
        assert response.status_code == 200
        data = response.json
        assert isinstance(data, list)

    def test_get_history_with_favorite_filter(self, client: FlaskClient):
        """Test filtering history by favorites."""
        response = client.get('/api/history?filter=favorite')
        assert response.status_code == 200
        data = response.json
        assert isinstance(data, list)

    def test_get_history_xss_in_search(self, client: FlaskClient):
        """Test XSS detection in search query."""
        response = client.get('/api/history?q=<script>alert(1)</script>')
        assert response.status_code == 400

    def test_get_history_search_too_long(self, client: FlaskClient):
        """Test search query length limit."""
        long_query = 'a' * 600
        response = client.get(f'/api/history?q={long_query}')
        assert response.status_code == 400

    def test_toggle_favorite_not_found(self, client: FlaskClient):
        """Test toggling favorite for non-existent record."""
        # Use a valid UUID format that doesn't exist
        import uuid
        fake_id = str(uuid.uuid4())
        response = client.post(f'/api/history/{fake_id}/favorite')
        assert response.status_code == 404

    def test_toggle_favorite_invalid_id(self, client: FlaskClient):
        """Test toggling favorite with invalid ID."""
        response = client.post('/api/history/../../etc/passwd/favorite')
        # Could be 400 (path traversal detected) or 404 (not found)
        assert response.status_code in [400, 404]

    def test_delete_history_not_found(self, client: FlaskClient):
        """Test deleting non-existent history."""
        # Use a valid UUID format that doesn't exist
        import uuid
        fake_id = str(uuid.uuid4())
        response = client.delete(f'/api/history/{fake_id}')
        assert response.status_code == 404

    def test_delete_history_invalid_id(self, client: FlaskClient):
        """Test deleting history with invalid ID."""
        response = client.delete('/api/history/invalid-id-format')
        # Returns 400 because UUID validation fails
        assert response.status_code == 400

    def test_clear_history(self, client: FlaskClient):
        """Test clearing all history."""
        response = client.post('/api/history/clear')
        assert response.status_code == 200
        data = response.json
        assert data['success'] is True


class TestGenerateHistoryIntegration:
    """Integration tests for generate and history."""

    def test_generate_creates_history(self, client: FlaskClient, mock_generator):
        """Test that generating prompt creates history record."""
        response = client.post('/api/generate', json={
            'positive': '测试中文输入',
            'negative': '',
            'style': '无'
        })
        assert response.status_code == 200

        # Check history was created
        history_response = client.get('/api/history')
        history = history_response.json
        assert len(history) >= 1
        # The newest record should match our input
        assert history[0]['input_zh'] == '测试中文输入'

    def test_generate_missing_positive(self, client: FlaskClient):
        """Test generate without positive prompt."""
        response = client.post('/api/generate', json={
            'positive': '',
            'negative': '测试'
        })
        assert response.status_code == 400

    def test_generate_xss_in_positive(self, client: FlaskClient):
        """Test XSS detection in positive prompt."""
        response = client.post('/api/generate', json={
            'positive': '<script>alert(1)</script>',
            'negative': ''
        })
        assert response.status_code == 400

    def test_generate_too_long(self, client: FlaskClient):
        """Test prompt length limit."""
        long_text = 'a' * 600000
        response = client.post('/api/generate', json={
            'positive': long_text,
            'negative': ''
        })
        assert response.status_code == 400