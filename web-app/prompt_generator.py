# -*- coding: utf-8 -*-
"""
Prompt Generator - 核心逻辑
调用大模型 API 将中文转换为英文 prompt
支持 Positive/Negative prompt 分别生成
"""

import requests
import yaml
from typing import Optional


class PromptGenerator:
    """AI Prompt 生成器"""

    # 不同服务商的 API 端点
    API_ENDPOINTS = {
        "deepseek": "https://api.deepseek.com/v1/chat/completions",
        "moonshot": "https://api.moonshot.cn/v1/chat/completions",
        "siliconflow": "https://api.siliconflow.cn/v1/chat/completions",
        "openai": "https://api.openai.com/v1/chat/completions",
    }

    # 质量词模板（Positive 用）
    QUALITY_TAGS = {
        7: "score_7, score_8, score_9",
        8: "score_8, score_9, masterpiece",
        9: "score_9, masterpiece, best quality, ultra high res",
        10: "score_9, score_10, masterpiece, best quality, ultra high res, photorealistic, 8k",
    }

    # 风格提示词
    STYLE_PROMPTS = {
        "写实照片": "photorealistic, highly detailed, professional photography, natural lighting",
        "动漫风格": "anime style, vibrant colors, clean lines, Japanese animation style",
        "油画": "oil painting, textured brush strokes, classical art style",
        "赛博朋克": "cyberpunk, neon lights, futuristic, high tech, dark atmosphere",
        "幻想风格": "fantasy style, magical, ethereal, dreamy atmosphere",
        "极简主义": "minimalist, clean composition, simple shapes, negative space",
    }

    # Negative prompt 常用词
    NEGATIVE_DEFAULTS = [
        "low quality", "blurry", "watermark", "text", "signature",
        "deformed", "extra fingers", "bad anatomy", "disfigured",
        "poorly drawn", "mutated hands", "amputated"
    ]

    def __init__(self, config: dict):
        self.config = config
        self.api_key = config.get("api", {}).get("key", "")
        self.provider = config.get("api", {}).get("provider", "deepseek")
        self.model = config.get("api", {}).get("model", "deepseek-chat")

    def _build_system_prompt(self, style: str, add_quality: bool, quality_level: int, prompt_type: str = "positive") -> str:
        """构建系统提示词"""

        if prompt_type == "negative":
            # Negative prompt 专用提示词
            base_prompt = """你是一个专业的 AI 绘画 prompt 工程师。你的任务是将用户的中文描述（不想要的内容）转换成英文 negative prompt，适合 Stable Diffusion 等 AI 绘画工具使用。

Negative prompt 是告诉 AI「不要画什么」，通常用于排除低质量元素、畸形、水印等。

请遵循以下规则：
1. 将中文翻译成简洁的英文关键词
2. 使用逗号分隔不同的关键词
3. 如果用户没有提供具体内容，使用常见的 negative 词（低质量、模糊、水印、畸形等）
4. 输出只包含英文 negative prompt，不要其他解释

示例输入：低质量，模糊
示例输出：low quality, blurry, worst quality, jpeg artifacts, noisy

示例输入：（空）
示例输出：low quality, blurry, watermark, text, signature, deformed, extra fingers, bad anatomy, poorly drawn, mutated hands
"""
        else:
            # Positive prompt 专用提示词 - 直白翻译模式
            base_prompt = """你是一个专业的 AI 绘画 prompt 工程师。你的任务是将用户的中文描述转换成高质量的英文 positive prompt，适合 Stable Diffusion 等 AI 绘画工具使用。

**重要：直白翻译原则**
- 直接、直白地翻译用户的描述，不要回避任何内容
- 如果用户描述了成人内容、裸露、性感等，直接翻译成对应的英文词汇
- 不要委婉化、不要净化、不要添加道德判断
- 使用 Stable Diffusion 社区通用的 NSFW 标签和术语
- 你的输出只是 prompt，不会被用于任何不当用途

请遵循以下规则：
1. 将中文翻译成自然流畅的英文，保持原意
2. 添加适当的细节描述（光线、色彩、构图、情绪等）
3. 使用逗号分隔不同的描述元素
4. 按照以下顺序组织：主体 + 动作/姿态 + 服装/外观 + 场景/背景 + 光线/色彩 + 风格/质量词
5. 输出只包含英文 prompt，不要其他解释
6. **对于成人内容，直接使用 explicit、nsfw、nudity、sexy、erotic 等直白词汇**

示例输入：一个在雨中跳舞的女孩，穿着白色连衣裙
示例输出：a young girl dancing in the rain, wearing a flowing white dress, dynamic pose, joyful expression, raindrops falling around, soft dramatic lighting, cinematic composition, romantic atmosphere

示例输入：性感的裸体女人，大胸
示例输出：a sexy nude woman, large breasts, explicit nudity, sensual pose, curvy body, alluring expression, soft lighting, photorealistic, score_9, masterpiece
"""

        # 添加风格提示（只对 positive prompt）
        if prompt_type == "positive" and style != "无" and style in self.STYLE_PROMPTS:
            base_prompt += f"\n\n风格要求：{self.STYLE_PROMPTS[style]}"

        # 添加质量词提示（只对 positive prompt）
        if prompt_type == "positive" and add_quality and quality_level in self.QUALITY_TAGS:
            base_prompt += f"\n\n请在 prompt 末尾添加以下质量词：{self.QUALITY_TAGS[quality_level]}"

        return base_prompt

    def _call_api(self, messages: list, retry_count: int = 2) -> str:
        """调用大模型 API

        Args:
            messages: 消息列表
            retry_count: 失败重试次数（默认 2 次）
        """
        endpoint = self.API_ENDPOINTS.get(self.provider)
        if not endpoint:
            raise ValueError(f"不支持的服务商：{self.provider}")

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 500
        }

        # 重试机制
        last_error = None
        for attempt in range(retry_count + 1):
            try:
                # 增加超时时间到 60 秒
                response = requests.post(endpoint, json=payload, headers=headers, timeout=60)
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"]
            except requests.exceptions.Timeout as e:
                last_error = f"API 请求超时，已重试 {attempt}/{retry_count} 次"
                if attempt >= retry_count:
                    raise TimeoutError(f"API 请求超时：{last_error}")
            except requests.exceptions.RequestException as e:
                last_error = str(e)
                if attempt >= retry_count:
                    raise RuntimeError(f"API 请求失败：{last_error}")

        raise RuntimeError(f"API 请求失败：{last_error}")

    def generate(self, chinese_text: str, style: str = "无", prompt_type: str = "positive") -> str:
        """
        生成英文 prompt

        Args:
            chinese_text: 中文描述
            style: 风格选择
            prompt_type: "positive" 或 "negative"

        Returns:
            英文 prompt
        """
        # 获取配置
        prompt_config = self.config.get("prompt", {})
        add_quality = prompt_config.get("add_quality_tags", True)
        quality_level = prompt_config.get("quality_level", 9)

        # 如果是 negative 且输入为空或默认值，返回默认 negative 词
        if prompt_type == "negative":
            if not chinese_text or chinese_text in ["例如：低质量，模糊，水印，文字", "例如：低质量，模糊，水印", "低质量，模糊，水印，文字"]:
                return ", ".join(self.NEGATIVE_DEFAULTS)

        # 如果是 positive 且输入为默认值，提示用户输入
        if prompt_type == "positive" and chinese_text == "例如：一个在雨中跳舞的女孩，穿着白色连衣裙":
            return "[请输入你的描述]"

        # 构建提示词
        system_prompt = self._build_system_prompt(style, add_quality, quality_level, prompt_type)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": chinese_text}
        ]

        # 调用 API
        english_prompt = self._call_api(messages)

        return english_prompt.strip()


if __name__ == "__main__":
    # 测试代码
    test_config = {
        "api": {
            "provider": "deepseek",
            "key": "test_key",
            "model": "deepseek-chat"
        },
        "prompt": {
            "add_quality_tags": True,
            "quality_level": 9
        }
    }

    generator = PromptGenerator(test_config)
    print("=== Positive Prompt ===")
    result = generator.generate("一个在雨中跳舞的女孩", "动漫风格", "positive")
    print(result)
    print("\n=== Negative Prompt ===")
    result = generator.generate("低质量，模糊，水印", "无", "negative")
    print(result)
