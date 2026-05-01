# AI Prompt Generator

中文描述到 Stable Diffusion Prompt 的智能生成工具。输入自然语言描述，自动生成结构化的高质量英文 Prompt。

## 功能

- **Prompt 生成**：输入中文，调用 LLM API 生成结构化英文 Prompt
- **模板库**：50+ 内置模板（人像、科幻、建筑、概念艺术等），自动匹配最佳结构
- **词库系统**：分类词库（风格、光线、色彩、材质等），快捷插入与组合
- **批量生成**：SSE 实时推送进度，支持参数微调与风格一致性批量输出
- **历史管理**：完整的生成记录与收藏体系，支持 Prompt 版本回溯

## 快速开始

```bash
pip install -r requirements.txt
python web-app/app.py
```

访问 `http://localhost:5000` 即可使用。

## 技术栈

后端 Flask | 前端原生 JavaScript | SSE 实时推送 | 文件持久化

## 项目结构

```
web-app/
├── app.py                 # Flask 主应用
├── prompt_generator.py    # 生成核心逻辑
├── history_store.py       # 历史记录存储
├── security.py            # 安全验证模块（XSS 防护、输入校验）
├── static/js/             # 前端模块
├── static/css/            # 样式（暗色主题）
└── templates/             # 页面模板
```

## License

MIT
