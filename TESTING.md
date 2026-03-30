# TESTING — AI Prompt Generator

> 100% test coverage is the key to great vibe coding. Tests let you move fast, trust your instincts, and ship with confidence — without them, vibe coding is just yolo coding. With tests, it's a superpower.

---

## 测试框架

- **框架：** pytest 9.0+
- **Python 版本：** 3.10+
- **测试数量：** 57 个测试用例
- **运行时间：** < 1 秒

---

## 运行测试

### 运行所有测试

```bash
# 从项目根目录运行
./venv/bin/python -m pytest web-app/tests/ -v

# 或者激活虚拟环境后运行
source venv/bin/activate
python -m pytest web-app/tests/ -v
```

### 运行特定测试文件

```bash
./venv/bin/python -m pytest web-app/tests/test_rate.py -v
./venv/bin/python -m pytest web-app/tests/test_history.py -v
```

### 运行特定测试类

```bash
./venv/bin/python -m pytest web-app/tests/test_rate.py::TestRateAPI -v
```

### 运行特定测试用例

```bash
./venv/bin/python -m pytest web-app/tests/test_rate.py::TestRateAPI::test_rate_success -v
```

### 查看测试覆盖率

```bash
./venv/bin/python -m pytest web-app/tests/ -v --cov=web-app --cov-report=html
```

---

## 测试层级

### 单元测试

测试独立的函数和方法，不依赖外部服务。

- **位置：** `tests/test_*.py`
- **目的：** 验证单个组件的正确性
- **示例：** 测试输入验证、XSS 检测、字段长度限制

### 集成测试

测试多个组件协同工作。

- **位置：** `tests/test_*_integration.py`（如 `TestGenerateHistoryIntegration`）
- **目的：** 验证组件间的交互
- **示例：** 生成 prompt 后检查历史记录是否创建

### 安全测试

验证安全措施的有效性。

- **位置：** 贯穿所有测试文件
- **目的：** 确保 XSS、路径遍历等攻击被阻止
- **示例：** `test_generate_xss_in_positive`, `test_toggle_favorite_invalid_id`

---

## 测试覆盖范围

| 模块 | 测试文件 | 测试数量 | 覆盖内容 |
|------|---------|---------|---------|
| 模板 API | test_templates.py | 14 | CRUD、XSS、验证 |
| 历史 API | test_history.py | 12 | CRUD、搜索、收藏 |
| 评分 API | test_rate.py | 7 | 评分、验证、XSS |
| 多风格生成 | test_rate.py | 4 | 多风格融合 |
| 批量生成 | test_batch.py | 11 | 验证、限制、SSE |
| 配置 API | test_config.py | 6 | 读写、验证 |
| 词库 API | test_wordbank.py | 3 | 加载、结构 |

**总计：** 57 个测试

---

## 测试约定

### 文件命名

- 测试文件：`test_<module>.py`
- 测试类：`Test<Feature>`
- 测试方法：`test_<scenario>`

### 测试结构

```python
class TestFeatureName:
    """Feature description."""

    def test_success_case(self, client):
        """Test the happy path."""
        response = client.post('/api/endpoint', json={...})
        assert response.status_code == 200
        assert response.json['success'] is True

    def test_error_case(self, client):
        """Test error handling."""
        response = client.post('/api/endpoint', json={...})
        assert response.status_code == 400
```

### Fixtures

- `client`: Flask 测试客户端
- `mock_generator`: Mock 的 PromptGenerator，避免真实 API 调用

---

## 编写新测试

### 规则

1. **测试 happy path：** 正常输入应该产生正常输出
2. **测试边缘情况：** 空输入、超长输入、无效格式
3. **测试安全：** XSS、路径遍历、注入攻击
4. **测试错误处理：** 确保用户看到友好的错误消息

### 示例：为新 API 添加测试

```python
# tests/test_new_feature.py
import pytest
from flask.testing import FlaskClient


class TestNewFeature:
    """New feature tests."""

    def test_success(self, client: FlaskClient):
        """Test successful operation."""
        response = client.post('/api/new-feature', json={'input': 'test'})
        assert response.status_code == 200

    def test_missing_input(self, client: FlaskClient):
        """Test missing input validation."""
        response = client.post('/api/new-feature', json={})
        assert response.status_code == 400

    def test_xss_protection(self, client: FlaskClient):
        """Test XSS is blocked."""
        response = client.post('/api/new-feature', json={
            'input': '<script>alert(1)</script>'
        })
        assert response.status_code == 400
```

---

## Mock 策略

### 为什么 Mock？

- 避免调用真实的 LLM API（成本、延迟、不确定性）
- 控制测试环境，确保结果可重复

### Mock Generator

```python
@pytest.fixture
def mock_generator():
    """Mock the PromptGenerator for testing without API calls."""
    from unittest.mock import MagicMock, patch

    mock_gen = MagicMock()
    mock_gen.generate.return_value = 'mocked english output'
    mock_gen.generate_with_styles.return_value = 'mocked multi-style output'
    mock_gen.rate_prompt.return_value = {
        'score': 8,
        'strengths': ['Good'],
        'suggestions': ['Better']
    }

    with patch('app.get_generator', return_value=mock_gen):
        yield mock_gen
```

---

## CI/CD 集成

测试应在每次提交前自动运行。

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -r web-app/requirements.txt
      - run: pip install pytest
      - run: python -m pytest web-app/tests/ -v
```

---

## 故障排除

### 测试失败：ModuleNotFoundError

```bash
# 确保在正确目录运行
cd /path/to/ai-prompt-generator
./venv/bin/python -m pytest web-app/tests/ -v
```

### 测试失败：Fixture not found

确保 `conftest.py` 在 `tests/` 目录中。

### 测试失败：Import error

检查 Python 路径设置，`conftest.py` 应该添加父目录到 `sys.path`。

---

## 变更记录

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0 | 2026-03-30 | 初始测试文档，57 个测试用例 |