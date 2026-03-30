# Tests for Template API
import pytest
from flask.testing import FlaskClient


class TestTemplatesAPI:
    """Template API endpoints tests."""

    def test_get_templates(self, client: FlaskClient):
        """Test getting all templates."""
        response = client.get('/api/templates')
        assert response.status_code == 200
        data = response.json
        assert isinstance(data, list)
        # Should include builtin template
        assert len(data) >= 1

    def test_get_templates_includes_builtin(self, client: FlaskClient):
        """Test that templates include builtin templates."""
        response = client.get('/api/templates')
        data = response.json
        # Check builtin template is present
        builtin = [t for t in data if t.get('isBuiltIn')]
        assert len(builtin) >= 1

    def test_save_template_success(self, client: FlaskClient):
        """Test saving a new template."""
        response = client.post('/api/templates', json={
            'name': '测试模板',
            'content': 'test content with [placeholder]',
            'category': '测试',
            'tags': ['test', 'demo']
        })
        assert response.status_code == 200
        data = response.json
        assert data['success'] is True
        assert 'template' in data
        assert data['template']['name'] == '测试模板'

    def test_save_template_missing_name(self, client: FlaskClient):
        """Test saving template without name fails."""
        response = client.post('/api/templates', json={
            'content': 'test content'
        })
        assert response.status_code == 400

    def test_save_template_missing_content(self, client: FlaskClient):
        """Test saving template without content fails."""
        response = client.post('/api/templates', json={
            'name': '空模板'
        })
        assert response.status_code == 400

    def test_save_template_duplicate_name(self, client: FlaskClient):
        """Test saving template with duplicate name fails."""
        # First save
        client.post('/api/templates', json={
            'name': '重复测试',
            'content': 'content 1',
            'category': '测试'
        })
        # Second save with same name
        response = client.post('/api/templates', json={
            'name': '重复测试',
            'content': 'content 2',
            'category': '测试'
        })
        # Could be 400 (bad request) or 409 (conflict)
        assert response.status_code in [400, 409]

    def test_save_template_xss_in_name(self, client: FlaskClient):
        """Test XSS detection in template name."""
        response = client.post('/api/templates', json={
            'name': '<script>alert("xss")</script>',
            'content': 'test content',
            'category': '测试'
        })
        assert response.status_code == 400

    def test_save_template_xss_in_content(self, client: FlaskClient):
        """Test XSS detection in template content."""
        response = client.post('/api/templates', json={
            'name': '正常名称',
            'content': '<img src=x onerror=alert(1)>',
            'category': '测试'
        })
        assert response.status_code == 400

    def test_delete_template_not_found(self, client: FlaskClient):
        """Test deleting non-existent template."""
        import uuid
        fake_id = str(uuid.uuid4())
        response = client.delete(f'/api/templates/{fake_id}')
        assert response.status_code == 404

    def test_delete_template_invalid_id(self, client: FlaskClient):
        """Test deleting template with invalid ID format."""
        response = client.delete('/api/templates/../../etc/passwd')
        # Could be 400 (path traversal detected) or 404 (not found)
        assert response.status_code in [400, 404]

    def test_update_template_not_found(self, client: FlaskClient):
        """Test updating non-existent template."""
        response = client.put('/api/templates/non-existent-id', json={
            'content': 'new content'
        })
        assert response.status_code == 404


class TestTemplatesIntegration:
    """Integration tests for template workflow."""

    def test_create_update_delete_workflow(self, client: FlaskClient):
        """Test full template CRUD workflow."""
        # Create
        create_response = client.post('/api/templates', json={
            'name': '工作流测试模板',
            'content': 'original content',
            'category': '测试',
            'tags': []
        })
        assert create_response.status_code == 200, f"Create failed: {create_response.json}"
        template_id = create_response.json['template']['id']

        # Update
        update_response = client.put(f'/api/templates/{template_id}', json={
            'content': 'updated content'
        })
        assert update_response.status_code == 200, f"Update failed: {update_response.json}"

        # Verify update
        get_response = client.get('/api/templates')
        templates = get_response.json
        updated = [t for t in templates if t['id'] == template_id]
        assert len(updated) == 1
        assert updated[0]['content'] == 'updated content'

        # Delete
        delete_response = client.delete(f'/api/templates/{template_id}')
        assert delete_response.status_code == 200

        # Verify delete
        get_response = client.get('/api/templates')
        templates = get_response.json
        deleted = [t for t in templates if t['id'] == template_id]
        assert len(deleted) == 0