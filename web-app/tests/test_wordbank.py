# Tests for Wordbank API
import pytest
from flask.testing import FlaskClient


class TestWordbankAPI:
    """Wordbank API endpoints tests."""

    def test_get_wordbank(self, client: FlaskClient):
        """Test getting wordbank."""
        response = client.get('/api/wordbank')
        assert response.status_code == 200
        data = response.json
        assert isinstance(data, list)
        # Should have at least one category
        assert len(data) >= 1

    def test_wordbank_structure(self, client: FlaskClient):
        """Test wordbank data structure."""
        response = client.get('/api/wordbank')
        data = response.json

        # Each item should have category and words
        for item in data:
            assert 'category' in item
            assert 'words' in item
            assert isinstance(item['words'], list)

            # Each word should have zh and en
            for word in item['words']:
                assert 'zh' in word
                assert 'en' in word

    def test_wordbank_has_quality_words(self, client: FlaskClient):
        """Test that wordbank includes quality words category."""
        response = client.get('/api/wordbank')
        data = response.json

        categories = [item['category'] for item in data]
        assert '质量词' in categories