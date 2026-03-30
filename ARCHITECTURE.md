# AI Prompt Generator - 架构文档

> 版本：1.0 | 最后更新：2026-03-30

本文档描述 AI Prompt Generator Web 版本的架构设计、支持范围和扩展边界。

---

## 系统概述

AI Prompt Generator 是一个将中文描述转换为 Stable Diffusion 英文 Prompt 的 Web 应用。

### 核心功能

- Prompt 生成（调用 LLM API）
- 模板库管理
- 词库快捷插入
- 历史记录管理
- 批量生成（SSE 实时进度）

---

## 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 后端 | Flask (Python 3.10+) | 轻量级 Web 框架 |
| 前端 | 原生 JavaScript | 无框架，IIFE 模块化 |
| 样式 | 原生 CSS | CSS 变量主题系统 |
| 存储 | JSON 文件 | 无数据库，文件持久化 |
| 测试 | pytest | 单元测试 + 集成测试 |

---

## 架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        浏览器客户端                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │  app.js  │ │templates.│ │wordbank. │ │  utils.js│       │
│  │          │ │    js    │ │    js    │ │          │       │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘       │
└───────┼────────────┼────────────┼────────────┼──────────────┘
        │            │            │            │
        └────────────┴────────────┴────────────┘
                              │
                    HTTP/SSE  │  API 调用
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      Flask 后端                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                    app.py (路由)                       │  │
│  │  /api/generate  /api/templates  /api/batch/stream    │  │
│  └──────────────────────┬───────────────────────────────┘  │
│                         │                                   │
│  ┌──────────┐ ┌─────────┴────────┐ ┌──────────┐           │
│  │security. │ │prompt_generator. │ │history_  │           │
│  │   py     │ │       py         │ │ store.py │           │
│  └──────────┘ └─────────┬────────┘ └──────────┘           │
│                        │                                    │
└────────────────────────┼────────────────────────────────────┘
                         │
                LLM API  │  (DeepSeek/Moonshot/OpenAI)
                         ▼
              ┌─────────────────────┐
              │   外部 LLM 服务     │
              └─────────────────────┘
```

---

## 目录结构

```
web-app/
├── app.py                 # Flask 主应用，路由定义
├── prompt_generator.py    # Prompt 生成核心逻辑
├── history_store.py       # 历史记录存储
├── style_store.py         # 风格配置存储
├── security.py            # 安全验证模块
├── config.yaml            # 配置文件
├── data/
│   ├── builtin_templates.json  # 内置模板
│   ├── templates.json          # 用户模板
│   └── wordbank.json           # 词库数据
├── static/
│   ├── css/style.css      # 样式
│   └── js/
│       ├── utils.js       # 公共工具模块
│       ├── app.js         # 主应用逻辑
│       ├── templates.js   # 模板库模块
│       └── wordbank.js    # 词库模块
├── templates/
│   └── index.html         # 主页面
└── tests/                 # 测试文件
    ├── conftest.py
    ├── test_templates.py
    ├── test_history.py
    ├── test_wordbank.py
    ├── test_config.py
    └── test_batch.py
```

---

## 数据流

### 单次生成

```
用户输入中文 → POST /api/generate → LLM API → 返回英文 Prompt → 存储历史
```

### 批量生成（SSE）

```
用户输入多条 → POST /api/batch/stream → SSE 连接
                                         ↓
                              循环生成每条 → 推送进度事件
                                         ↓
                              全部完成 → 推送完成事件
```

---

## 扩展边界

### 当前架构支持范围

| 指标 | 支持范围 | 说明 |
|------|---------|------|
| 日活用户 | ~1000 | 单进程 Flask，无缓存 |
| 历史记录 | 1000 条/用户 | 自动清理非收藏记录 |
| 批量生成 | 50 条/次 | 防止 API 过载 |
| 请求大小 | 1MB | MAX_CONTENT_LENGTH 限制 |

### 扩展建议

| 场景 | 建议方案 |
|------|---------|
| 用户量 > 1000 | 引入 Gunicorn + Nginx，考虑 Redis 缓存 |
| 需要用户系统 | 添加数据库（SQLite/PostgreSQL） |
| 需要高可用 | 容器化部署 + 负载均衡 |
| 需要实时协作 | 引入 WebSocket |

---

## 安全措施

1. **输入验证**
   - XSS 检测（`security.py`）
   - 路径遍历检测
   - JSON Schema 验证
   - 字段长度限制

2. **请求限制**
   - 最大请求体 1MB
   - 批量生成最多 50 条
   - API Key 格式验证

3. **错误处理**
   - 全局错误处理器（413/414/404/500 等）
   - 友好错误消息
   - 不暴露内部错误详情

---

## 模块依赖

```
app.py
  ├── prompt_generator.py
  ├── history_store.py
  ├── style_store.py
  ├── security.py
  └── config.yaml

前端 JS:
  utils.js (基础)
    ├── app.js
    ├── templates.js
    └── wordbank.js
```

---

## 测试覆盖

- **单元测试**: 模板、历史、词库、配置、批量生成
- **集成测试**: 完整 CRUD 工作流
- **安全测试**: XSS、路径遍历、输入验证
- **测试命令**: `python -m pytest tests/ -v`

---

## 变更记录

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0 | 2026-03-30 | 初始架构文档 |