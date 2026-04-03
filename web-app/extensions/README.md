# Extensions Directory - 拓展包目录

本目录用于存放 AI Prompt Generator 的可选拓展包。

## 使用说明

1. **拓展包格式**
   - 每个拓展包是一个独立的文件夹
   - 包内必须包含 `__init__.py`
   - 可选模块：`style_presets.py`, `wordbank.py`, `templates.py`

2. **安装拓展包**
   - 将拓展包文件夹复制到此目录
   - 重启 Web 应用即可自动加载

3. **卸载拓展包**
   - 删除对应的拓展包文件夹
   - 重启 Web 应用

## 可用的拓展包

| 拓展包 | 说明 |
|--------|------|
| nsfw_extension | NSFW 内容生成拓展（姿态、身材、表情等） |

## 创建自己的拓展包

```
your_extension/
├── __init__.py          # 必须，包含 register() 函数
├── style_presets.py     # 可选，风格预设
├── wordbank.py          # 可选，词库
└── templates.py         # 可选，模板库
```

`__init__.py` 示例：
```python
def register():
    """注册拓展包"""
    return {
        'name': 'your_extension',
        'styles': [...],  # 风格列表
        'words': [...],   # 词库
        'templates': [...] # 模板
    }
```

## 安全提示

- 拓展包可以是任意 Python 代码，请确保来源可信
- 分享主程序时，此目录不会被包含
