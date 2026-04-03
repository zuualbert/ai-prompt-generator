# AI Prompt Generator - 拓展包安装说明

## 目录结构

```
web-app/
├── extensions/              # 拓展包目录
│   ├── README.md            # 拓展包说明
│   └── nsfw_extension/      # NSFW 拓展包示例
│       └── __init__.py
├── app.py                   # 主程序（已修改）
├── data/
│   ├── builtin_templates.json  # 内置模板（人像/产品/风景等）
│   └── wordbank.json           # 基础词库（含分镜构图）
└── ...
```

---

## 已包含的更新

### 1. 分镜构图词库（内置）

已在 `wordbank.json` 中添加 12 个分镜构图词汇：

| 分类 | 词汇 |
|------|------|
| 景别 | 特写镜头、近景、中景、全身像、远景 |
| 视角 | 俯视角度、仰视角度、平视角度、荷兰角、第一人称视角 |
| 方向 | 侧面、背面 |

**使用方法：** 打开词库（🔤），选择「分镜构图」分类，点击词汇直接插入英文 prompt。

### 2. 拓展包系统

主程序已支持动态加载 `extensions/` 目录下的拓展包。

**拓展包结构：**
```
your_extension/
├── __init__.py    # 必须，包含 register() 函数
└── ...            # 其他模块
```

**`__init__.py` 示例：**
```python
styles = [...]  # 风格列表
words = [...]   # 词库
templates = [...]  # 模板

def register():
    return {
        'name': 'your_extension',
        'styles': styles,
        'words': words,
        'templates': templates
    }
```

---

## NSFW 拓展包安装

NSFW 拓展包已包含在 `extensions/nsfw_extension/` 目录。

**安装步骤：**

1. 确保目录结构正确：
   ```
   extensions/
   └── nsfw_extension/
       └── __init__.py
   ```

2. 重启 Web 应用：
   ```bash
   cd web-app
   python app.py
   ```

3. 启动时应该看到类似输出：
   ```
   [Extensions] 正在加载拓展包...
   [Extensions] 已加载拓展包：nsfw_extension
   [Extensions] 已加载 4 个风格，6 组词汇，0 个模板
   ```

4. 验证安装：
   - 打开 Web UI
   - 点击「词库」按钮
   - 应该看到「NSFW - 姿态」、「NSFW - 身材」、「NSFW - 表情」、「NSFW - 服装」、「NSFW - 行为」等分类

---

## 分享给朋友/上传 GitHub

**主程序是干净的**，不包含任何 NSFW 内容。

**如果要分享完整版本（含 NSFW 拓展）：**
```bash
# 整个项目打包
ai-prompt-generator/
├── web-app/
│   ├── extensions/         # 包含 nsfw_extension
│   └── ...
└── ...
```

**如果要分享干净版本：**
```bash
# 删除或排除 extensions 目录
ai-prompt-generator/
├── web-app/
│   ├── extensions/         # 空目录或保留 README.md
│   └── ...
└── ...
```

**使用 `.gitignore` 排除 NSFW 拓展：**
```
# .gitignore
web-app/extensions/nsfw_extension/
```

这样 Git 仓库里不会有 NSFW 内容，但你可以本地保留使用。

---

## 卸载 NSFW 拓展

1. 删除目录：
   ```bash
   rm -rf extensions/nsfw_extension
   ```

2. 重启 Web 应用

3. 启动时应该看到：
   ```
   [Extensions] 已加载 0 个风格，0 组词汇，0 个模板
   ```

---

## 创建你自己的拓展包

1. 在 `extensions/` 下创建新目录：
   ```bash
   mkdir extensions/my_custom_extension
   ```

2. 创建 `__init__.py`：
   ```python
   # -*- coding: utf-8 -*-
   """我的自定义拓展包"""

   styles = [
       {"name": "我的风格", "category": "自定义"},
   ]

   words = [
       {
           "category": "自定义分类",
           "words": [
               {"zh": "中文词", "en": "english word"},
           ]
       },
   ]

   templates = [...]

   def register():
       return {
           'name': 'my_custom_extension',
           'styles': styles,
           'words': words,
           'templates': templates
       }
   ```

3. 重启 Web 应用即可加载

---

## 故障排除

**拓展包未加载：**
- 检查 `extensions/` 目录下是否有 `__init__.py` 文件
- 检查启动日志中的 `[Extensions]` 输出
- 确保 Python 没有导入错误

**词库未显示：**
- 刷新浏览器页面（强制刷新 Ctrl+Shift+R）
- 检查浏览器控制台是否有 JavaScript 错误
- 确认 `wordbank-data` 脚本标签存在于页面中

**模板未显示：**
- 打开模板库查看是否有预设模板分类
- 检查 `builtin_templates.json` 文件格式是否正确

**分镜构图未显示：**
- 打开词库（🔤）查看是否有「分镜构图」分类
- 检查 `wordbank.json` 中是否包含分镜构图数据
