# Tests for Batch Generation API
import pytest
from flask.testing import FlaskClient


class TestBatchAPI:
    """Batch generation API endpoints tests."""

    def test_batch_empty_lines(self, client: FlaskClient):
        """Test batch with no lines."""
        response = client.post('/api/batch', json={
            'lines': [],
            'style': '无',
            'mode': 'parallel',
            'concurrency': 3
        })
        assert response.status_code == 400

    def test_batch_too_many_lines(self, client: FlaskClient):
        """Test batch with too many lines."""
        lines = ['test'] * 60
        response = client.post('/api/batch', json={
            'lines': lines,
            'style': '无',
            'mode': 'parallel',
            'concurrency': 3
        })
        assert response.status_code == 400

    def test_batch_invalid_concurrency(self, client: FlaskClient):
        """Test batch with invalid concurrency."""
        response = client.post('/api/batch', json={
            'lines': ['test'],
            'style': '无',
            'mode': 'parallel',
            'concurrency': 0
        })
        assert response.status_code == 400

        response = client.post('/api/batch', json={
            'lines': ['test'],
            'style': '无',
            'mode': 'parallel',
            'concurrency': 20
        })
        assert response.status_code == 400

    def test_batch_invalid_mode(self, client: FlaskClient):
        """Test batch with invalid mode."""
        response = client.post('/api/batch', json={
            'lines': ['test'],
            'style': '无',
            'mode': 'invalid',
            'concurrency': 3
        })
        assert response.status_code == 400

    def test_batch_xss_in_lines(self, client: FlaskClient):
        """Test XSS detection in batch lines."""
        response = client.post('/api/batch', json={
            'lines': ['<script>alert(1)</script>'],
            'style': '无',
            'mode': 'parallel',
            'concurrency': 3
        })
        assert response.status_code == 400

    def test_batch_line_too_long(self, client: FlaskClient):
        """Test batch line length limit."""
        long_line = 'a' * 3000
        response = client.post('/api/batch', json={
            'lines': [long_line],
            'style': '无',
            'mode': 'parallel',
            'concurrency': 3
        })
        assert response.status_code == 400

    def test_batch_non_string_lines(self, client: FlaskClient):
        """Test batch with non-string items."""
        response = client.post('/api/batch', json={
            'lines': [123, 'test'],
            'style': '无',
            'mode': 'parallel',
            'concurrency': 3
        })
        assert response.status_code == 400

    def test_batch_success(self, client: FlaskClient, mock_generator):
        """Test successful batch generation."""
        response = client.post('/api/batch', json={
            'lines': ['测试1', '测试2'],
            'style': '无',
            'mode': 'serial',
            'concurrency': 1
        })
        assert response.status_code == 200
        data = response.json
        assert data['success'] is True
        assert 'results' in data
        assert len(data['results']) == 2

    def test_batch_creates_history(self, client: FlaskClient, mock_generator):
        """Test that batch creates history for successful items."""
        # First clear history
        client.post('/api/history/clear')

        # Generate batch
        response = client.post('/api/batch', json={
            'lines': ['历史测试'],
            'style': '无',
            'mode': 'serial',
            'concurrency': 1
        })
        assert response.status_code == 200

        # Check history
        history_response = client.get('/api/history')
        history = history_response.json
        assert len(history) >= 1