# AI Prompt Generator - 分发指南

## 已打包的可执行文件

**文件名：** `dist/AI Prompt Generator`
**大小：** ~13 MB
**平台：** Linux x86_64

---

## 分发给朋友的步骤

### 1. 打包文件

将以下文件/文件夹打包成一个 ZIP 文件：

```
AI Prompt Generator          # 可执行文件
config.yaml                  # 配置文件（可选，首次运行会自动生成）
```

**注意：** PyInstaller 已经将所有依赖（Flask、PyYAML、requests）和静态资源（templates/, static/, data/）打包进单一可执行文件中，无需额外分发这些文件夹。

### 2. 创建压缩包

```bash
cd /home/zuualbert/.openclaw/workspace/ai-prompt-generator/web-app
zip -r ai-prompt-generator-linux.zip "dist/AI Prompt Generator"
```

### 3. 发送给朋友

通过以下方式之一发送：
- 电子邮件附件
- 云盘链接（Google Drive、Dropbox、百度网盘等）
- GitHub Releases（如果你要公开发布）

---

## 朋友如何使用

### 系统要求
- Linux x86_64 系统
- Python 3.12 运行时（PyInstaller 已捆绑 Python，通常无需单独安装）

### 运行步骤

1. **下载并解压**
   ```bash
   unzip ai-prompt-generator-linux.zip
   ```

2. **添加执行权限**（如果提示没有权限）
   ```bash
   chmod +x "AI Prompt Generator"
   ```

3. **运行应用**
   ```bash
   ./AI Prompt Generator
   ```

4. **访问应用**
   - 应用会自动打开浏览器，或手动访问：http://localhost:5000

5. **配置 API Key**
   - 首次使用需要配置 API Key
   - 点击右上角 ⚙️ 设置
   - 输入你的 DeepSeek/Moonshot/SiliconFlow API Key
   - 点击"保存"

---

## 首次运行时生成的文件

应用首次运行时会在工作目录创建以下文件：

```
config.yaml      # API 配置和用户偏好
history.json     # 历史记录
data/
  templates.json # 用户自定义模板
  wordbank.json  # 用户自定义词库
```

这些文件会持久化保存，下次运行时自动加载。

---

## 故障排除

### 问题：提示 "Permission denied"
**解决：** `chmod +x "AI Prompt Generator"`

### 问题：Port 5000 已被占用
**解决：** 修改 `app.py` 最后一行的端口号（需要重新打包）：
```python
app.run(debug=True, host='0.0.0.0', port=5001)  # 改为 5001
```

### 问题：找不到 Python 库
**解决：** PyInstaller 应该已捆绑所有依赖。如果仍有问题，尝试：
```bash
# 重新打包
source .venv/bin/activate
pip install -r requirements.txt
pyinstaller --onefile --windowed --name "AI Prompt Generator" \
  --add-data "templates:templates" \
  --add-data "data:data" \
  --add-data "static:static" app.py
```

### 问题：Mac/Windows 无法运行
**说明：** 当前打包是针对 Linux x86_64 平台的。
- **Mac 朋友：** 需要在 Mac 上重新打包（`--target_os=darwin`）
- **Windows 朋友：** 需要在 Windows 上重新打包（生成 .exe 文件）

---

## 为其他平台打包

### Windows (.exe)
```bash
# 需要在 Windows 系统上执行
pyinstaller --onefile --windowed --name "AI Prompt Generator" \
  --add-data "templates;templates" \
  --add-data "data;data" \
  --add-data "static;static" app.py
```
生成 `dist/AI Prompt Generator.exe`

### macOS
```bash
# 需要在 macOS 系统上执行
pyinstaller --onefile --windowed --name "AI Prompt Generator" \
  --add-data "templates:templates" \
  --add-data "data:data" \
  --add-data "static:static" app.py
```

---

## 清理构建文件（可选）

如果需要清理构建缓存重新打包：
```bash
rm -rf build/ dist/ *.spec
```

---

**最后更新：** 2026-03-21
**PyInstaller 版本：** 6.19.0
**Python 版本：** 3.12.3
