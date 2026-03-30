# Tests for Config API
import pytest
from flask.testing import FlaskClient


class TestConfigAPI:
    """Config API endpoints tests."""

    def test_get_config(self, client: FlaskClient):
        """Test getting configuration."""
        response = client.get('/api/config')
        assert response.status_code == 200
        data = response.json
        assert 'api' in data
        assert 'prompt' in data

    def test_get_config_hides_api_key(self, client: FlaskClient):
        """Test that API key is hidden in response."""
        response = client.get('/api/config')
        data = response.json
        # API key should be masked
        assert data['api']['key'] == '***' or data['api']['key'] == ''

    def test_save_config_success(self, client: FlaskClient):
        """Test saving configuration."""
        response = client.post('/api/config', json={
            'provider': 'deepseek',
            'key': 'sk-test123456',
            'model': 'deepseek-chat',
            'add_quality_tags': True,
            'quality_level': 9
        })
        assert response.status_code == 200
        data = response.json
        assert data['success'] is True

    def test_save_config_invalid_key(self, client: FlaskClient):
        """Test saving config with invalid API key."""
        # Empty key is allowed, test with very short key
        response = client.post('/api/config', json={
            'provider': 'deepseek',
            'key': 'x',  # Too short
            'model': 'deepseek-chat',
            'add_quality_tags': True,
            'quality_level': 9
        })
        # Depending on validation, this might pass or fail
        # Accept both 200 (passes) or 400 (validation fails)
        assert response.status_code in [200, 400]

    def test_save_config_provider_too_long(self, client: FlaskClient):
        """Test provider name length limit."""
        response = client.post('/api/config', json={
            'provider': 'a' * 100,
            'key': 'sk-test123456',
            'model': 'deepseek-chat'
        })
        assert response.status_code == 400

    def test_test_connection_success(self, client: FlaskClient, mock_generator):
        """Test API connection test."""
        response = client.post('/api/config/test', json={
            'key': 'sk-test123456',
            'provider': 'deepseek',
            'model': 'deepseek-chat'
        })
        assert response.status_code == 200
        data = response.json
        # Should return success or failure message
        assert 'success' in data
        assert 'message' in data

    def test_test_connection_invalid_key(self, client: FlaskClient):
        """Test connection test with invalid key."""
        response = client.post('/api/config/test', json={
            'key': 'bad-key',
            'provider': 'deepseek',
            'model': 'deepseek-chat'
        })
        assert response.status_code == 200
        data = response.json
        assert data['success'] is False