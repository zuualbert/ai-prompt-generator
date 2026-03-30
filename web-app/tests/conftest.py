# Tests configuration
import os
import sys
import json
import tempfile
import shutil

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from flask.testing import FlaskClient


@pytest.fixture
def client():
    """Create a test client for the Flask app."""
    # Import app after sys.path is set
    from app import app as flask_app

    flask_app.config['TESTING'] = True

    # Create temporary data directory for tests
    test_data_dir = tempfile.mkdtemp()

    # Create test data files
    templates_file = os.path.join(test_data_dir, 'templates.json')
    builtin_templates_file = os.path.join(test_data_dir, 'builtin_templates.json')
    wordbank_file = os.path.join(test_data_dir, 'wordbank.json')
    history_file = os.path.join(test_data_dir, 'history.json')
    config_file = os.path.join(test_data_dir, 'config.yaml')

    # Write empty/initial data
    with open(templates_file, 'w', encoding='utf-8') as f:
        json.dump([], f)

    with open(builtin_templates_file, 'w', encoding='utf-8') as f:
        json.dump([
            {
                'id': 'builtin-1',
                'name': '测试内置模板',
                'content': 'test template content [主体]',
                'category': '测试',
                'tags': ['test'],
                'isBuiltIn': True
            }
        ], f)

    with open(wordbank_file, 'w', encoding='utf-8') as f:
        json.dump([
            {
                'category': '质量词',
                'words': [
                    {'zh': '高质量', 'en': 'high quality'},
                    {'zh': '细节', 'en': 'detailed'}
                ]
            }
        ], f)

    with open(history_file, 'w', encoding='utf-8') as f:
        json.dump([], f)

    # Write test config
    with open(config_file, 'w', encoding='utf-8') as f:
        f.write('''
api:
  provider: deepseek
  key: ""
  model: deepseek-chat
prompt:
  add_quality_tags: true
  quality_level: 9
''')

    # Monkey-patch the paths in app module
    import app as app_module
    original_templates_path = app_module.TEMPLATES_PATH
    original_builtin_path = app_module.BUILTIN_TEMPLATES_PATH
    original_config_path = app_module.CONFIG_PATH

    app_module.TEMPLATES_PATH = templates_file
    app_module.BUILTIN_TEMPLATES_PATH = builtin_templates_file
    app_module.CONFIG_PATH = config_file

    # Create test history store with correct path
    from history_store import HistoryStore
    test_history = HistoryStore(history_path=history_file)

    app_module.history_store = test_history

    # Create test wordbank loader
    def test_load_wordbank():
        return [
            {
                'category': '质量词',
                'words': [
                    {'zh': '高质量', 'en': 'high quality'},
                    {'zh': '细节', 'en': 'detailed'}
                ]
            }
        ]

    app_module.load_wordbank = test_load_wordbank

    with flask_app.test_client() as client:
        yield client

    # Cleanup
    app_module.TEMPLATES_PATH = original_templates_path
    app_module.BUILTIN_TEMPLATES_PATH = original_builtin_path
    app_module.CONFIG_PATH = original_config_path
    shutil.rmtree(test_data_dir, ignore_errors=True)


@pytest.fixture
def mock_generator():
    """Mock the PromptGenerator for testing without API calls."""
    from unittest.mock import MagicMock, patch

    mock_gen = MagicMock()
    mock_gen.generate.return_value = 'mocked english output'

    with patch('app.get_generator', return_value=mock_gen):
        yield mock_gen