# AI Prompt Generator - 分发给 Windows 用户

## 当前打包状态

**已生成文件**（Linux 版本）：
- `dist/AI Prompt Generator` - Linux 可执行文件（13 MB）
- `ai-prompt-generator-linux.tar.gz` - Linux 压缩包

---

## Windows 版本打包方法

### 在 Windows 电脑上执行以下步骤：

1. **复制项目到 Windows**
   将整个 `web-app` 文件夹复制到 Windows 电脑

2. **打开 PowerShell 或 CMD（管理员）**
   ```cmd
   cd web-app
   ```

3. **创建虚拟环境**
   ```cmd
   python -m venv .venv
   ```

4. **激活虚拟环境**
   ```cmd
   .venv\Scripts\activate
   ```

5. **安装依赖**
   ```cmd
   pip install -r requirements.txt
   pip install pyinstaller
   ```

6. **打包成 .exe**
   ```cmd
   pyinstaller --onefile --windowed --name "AI Prompt Generator" --add-data "templates;templates" --add-data "data;data" --add-data "static;static" app.py
   ```

7. **生成文件位置**
   ```
   dist\AI Prompt Generator.exe
   ```

8. **创建压缩包**
   ```cmd
   tar -czvf ai-prompt-generator-windows.tar.gz dist\AI%20Prompt%20Generator.exe
   ```

---

## 分发给朋友（Windows）

1. 将 `dist\AI Prompt Generator.exe` 发送给朋友
2. 朋友双击运行即可
3. 首次运行会自动生成配置文件

---

## 注意事项

- Windows Defender 可能会提示"未知发布者"，点击"仍要运行"
- 需要安装 Python 3.12 才能打包
- 打包后的 .exe 文件约 15-20 MB
