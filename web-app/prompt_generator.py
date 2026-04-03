# -*- coding: utf-8 -*-
"""
Prompt Generator - 核心逻辑
调用大模型 API 将中文转换为英文 prompt
支持 Positive/Negative prompt 分别生成
支持多语言输入（中文、日文、英文）
"""

import json
import requests
import yaml
from typing import Optional, Tuple
from language_detector import detect_language, get_language_name, should_translate_to_english, is_direct_english_prompt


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
        "无": {"prompt": "", "category": "无"},
        # 摄影类
        "写实照片": {"prompt": "photorealistic, highly detailed, professional photography, natural lighting", "category": "摄影"},
        # 艺术绘画
        "动漫风格": {"prompt": "anime style, vibrant colors, clean lines, Japanese animation style", "category": "艺术绘画"},
        "油画": {"prompt": "oil painting, textured brushstrokes, classical art style", "category": "艺术绘画"},
        "水彩画": {"prompt": "watercolor painting, soft edges, translucent layers, delicate brushwork, dreamy atmosphere", "category": "艺术绘画"},
        "素描": {"prompt": "pencil sketch, black and white, fine lines, shading, hand drawn", "category": "艺术绘画"},
        "中国风": {"prompt": "Chinese traditional style, ink wash painting, elegant brushwork, oriental aesthetic", "category": "艺术绘画"},
        "印象派": {"prompt": "Impressionism style, visible brushstrokes, emphasis on light, Monet inspired", "category": "艺术绘画"},
        "超现实主义": {"prompt": "surrealism, dreamlike, impossible geometry, Salvador Dalí style, mind-bending", "category": "艺术绘画"},
        "哥特风格": {"prompt": "gothic style, dark atmosphere, ornate details, medieval, mysterious", "category": "艺术绘画"},
        "洛可可风格": {"prompt": "Rococo style, ornate decoration, pastel colors, elegant, 18th century French", "category": "艺术绘画"},
        "装饰艺术": {"prompt": "Art Deco style, geometric patterns, luxurious materials, 1920s elegance", "category": "艺术绘画"},
        # 现代设计
        "极简主义": {"prompt": "minimalist, clean composition, simple shapes, negative space", "category": "现代设计"},
        "赛博朋克": {"prompt": "cyberpunk, neon lights, futuristic, high tech, dark atmosphere", "category": "现代设计"},
        "蒸汽朋克": {"prompt": "steampunk, brass and copper, gears, Victorian era, industrial aesthetic", "category": "现代设计"},
        "波普艺术": {"prompt": "pop art, bold colors, comic book style, Andy Warhol inspired, graphic design", "category": "现代设计"},
        "低多边形": {"prompt": "low-poly style, geometric shapes, faceted surfaces, modern 3D aesthetic", "category": "现代设计"},
        # 3D 渲染
        "3D 渲染": {"prompt": "3D render, Octane Render, Unreal Engine 5, high poly, PBR materials, ray tracing", "category": "3D 渲染"},
        # 像素艺术（移到插画风格）
        "像素艺术": {"prompt": "pixel art, 8-bit style, retro game aesthetic, limited color palette", "category": "插画风格"},
        # 氛围风格
        "幻想风格": {"prompt": "fantasy style, magical, ethereal, dreamy atmosphere", "category": "氛围风格"},
        "电影感": {"prompt": "cinematic, dramatic lighting, color graded, wide aspect ratio, film grain", "category": "氛围风格"},
        "梦幻风格": {"prompt": "dreamy style, soft focus, pastel colors, ethereal lighting, fairy tale", "category": "氛围风格"},
        "恐怖风格": {"prompt": "horror style, dark shadows, eerie atmosphere, unsettling, Gothic horror", "category": "氛围风格"},
        "童话风格": {"prompt": "fairy tale style, whimsical, bright colors, storybook illustration, magical", "category": "氛围风格"},
        # 题材风格
        "科幻写实": {"prompt": "hard sci-fi, realistic technology, spacecraft, space station, scientific accuracy", "category": "题材风格"},
        "废土风格": {"prompt": "post-apocalyptic, wasteland, ruined buildings, survival gear, Mad Max inspired", "category": "题材风格"},
        # ======== 新增风格 ========
        # 插画风格系列
        "日系插画": {"prompt": "Japanese illustration style, anime-inspired, flat color, cel shading, vibrant colors, detailed lineart, Pixiv style", "category": "插画风格"},
        "韩漫风格": {"prompt": "Korean manhwa style, webtoon aesthetic, clean lines, soft coloring, detailed character art, Korean webcomic", "category": "插画风格"},
        "美漫风格": {"prompt": "American comic style, bold lines, dynamic poses, vibrant colors, Marvel/DC inspired, graphic novel aesthetic", "category": "插画风格"},
        "儿童插画": {"prompt": "children's book illustration, cute characters, soft colors, whimsical style, friendly and warm, storybook art", "category": "插画风格"},
        "扁平插画": {"prompt": "flat illustration, vector art style, clean shapes, no shading, bold colors, modern graphic design", "category": "插画风格"},
        # 画法/技法系列
        "厚涂": {"prompt": "impasto technique, thick brushstrokes, textured paint, visible strokes, painterly style, heavy texture", "category": "画法技法"},
        "薄涂": {"prompt": "glazing technique, thin paint layers, smooth blending, translucent colors, refined finish", "category": "画法技法"},
        "半厚涂": {"prompt": "semi-realistic painting, moderate texture, visible brushwork with smooth areas, smooth blending, balanced painterly style", "category": "画法技法"},
        "细腻画法": {"prompt": "refined painting, smooth blending, fine details, delicate brushwork, polished finish, high precision", "category": "画法技法"},
        "干刷技法": {"prompt": "dry brush technique, scratchy texture, rough edges, expressive strokes, weathered appearance", "category": "画法技法"},
        # 游戏设计系列
        "游戏原画": {"prompt": "game concept art, professional game industry style, detailed design, stylized realism, Blizzard, Riot Games style", "category": "游戏设计"},
        "概念设计": {"prompt": "concept art, rough sketch style, exploratory design, mood-focused, quick visualization, industry standard", "category": "游戏设计"},
        "角色设计": {"prompt": "character design sheet, multiple angles, detailed character, turn around reference, clean lineart", "category": "游戏设计"},
        "场景设计": {"prompt": "environment design, game background, detailed scenery, atmospheric perspective, concept environment", "category": "游戏设计"},
        # 平台流行风格
        "Niji风格": {"prompt": "Niji Journey style, anime aesthetic, vibrant colors, clean rendering, detailed character, midjourney niji", "category": "平台流行"},
        "MJ风格": {"prompt": "Midjourney style, artistic rendering, dreamy lighting, stylized realism, cinematic composition", "category": "平台流行"},
        "Pixiv热门": {"prompt": "Pixiv trending style, anime illustration, detailed coloring, popular Japanese art style, high quality fanart", "category": "平台流行"},
        # 现代水墨画法
        "现代水墨": {"prompt": "modern ink wash style, contemporary Chinese art, minimalism, bold ink strokes mixed with digital coloring, trendy East Asian aesthetic, fusion style", "category": "现代水墨"},
        # 概念画法（改为更清晰的描述）
        "壁画概念": {"prompt": "conceptual art style, minimalist composition, symbolic imagery, European engraving influence, fresco inspired, unique personal style, clean negative space", "category": "艺术绘画"},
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
            style_data = self.STYLE_PROMPTS[style]
            style_prompt = style_data["prompt"] if isinstance(style_data, dict) else style_data
            base_prompt += f"\n\n风格要求：{style_prompt}"

        # 添加质量词提示（只对 positive prompt）
        if prompt_type == "positive" and add_quality and quality_level in self.QUALITY_TAGS:
            base_prompt += f"\n\n请在 prompt 末尾添加以下质量词：{self.QUALITY_TAGS[quality_level]}"

        return base_prompt

    def _build_system_prompt_multi(self, style: str, add_quality: bool, quality_level: int, prompt_type: str = "positive", detected_lang: str = "zh") -> str:
        """构建系统提示词（支持多语言）"""

        if prompt_type == "negative":
            # Negative prompt 专用提示词（多语言通用）
            base_prompt = """你是一个专业的 AI 绘画 prompt 工程师。你的任务是将用户描述（不想要的内容）转换成英文 negative prompt，适合 Stable Diffusion 等 AI 绘画工具使用。

Negative prompt 是告诉 AI「不要画什么」，通常用于排除低质量元素、畸形、水印等。

请遵循以下规则：
1. 将输入翻译成简洁的英文关键词（如果是中文或日文）
2. 使用逗号分隔不同的关键词
3. 如果用户没有提供具体内容，使用常见的 negative 词（低质量、模糊、水印、畸形等）
4. 输出只包含英文 negative prompt，不要其他解释
"""
        else:
            # Positive prompt - 根据输入语言调整
            if detected_lang == 'en':
                # 英文输入 - 直接优化，不需要翻译
                base_prompt = """你是一个专业的 AI 绘画 prompt 工程师。你的任务是优化用户的英文描述，生成高质量的 Stable Diffusion prompt。

**用户输入已经是英文，你不需要翻译，只需要优化。**

请遵循以下规则：
1. 保持用户原始描述的核心内容
2. 添加适当的细节描述（光线、色彩、构图、情绪等）
3. 使用逗号分隔不同的描述元素
4. 按照以下顺序组织：主体 + 动作/姿态 + 服装/外观 + 场景/背景 + 光线/色彩 + 风格/质量词
5. 输出只包含优化后的英文 prompt，不要其他解释
6. 不要删除用户描述的重要元素，只添加补充

示例输入：a girl dancing in the rain, white dress
示例输出：a young girl dancing in the rain, wearing a flowing white dress, dynamic pose, joyful expression, raindrops falling around, soft dramatic lighting, cinematic composition, romantic atmosphere
"""
            elif detected_lang == 'ja':
                # 日文输入 - 翻译成英文
                base_prompt = """你是一个专业的 AI 绘画 prompt 工程师。你的任务是将用户的日文描述转换成高质量的英文 positive prompt，适合 Stable Diffusion 等 AI 绘画工具使用。

请遵循以下规则：
1. 将日文翻译成自然流畅的英文，保持原意
2. 添加适当的细节描述（光线、色彩、构图、情绪等）
3. 使用逗号分隔不同的描述元素
4. 按照以下顺序组织：主体 + 动作/姿态 + 服装/外观 + 场景/背景 + 光线/色彩 + 风格/质量词
5. 输出只包含英文 prompt，不要其他解释

示例输入：雨の中で踊る少女、白いドレス
示例输出：a young girl dancing in the rain, wearing a flowing white dress, dynamic pose, joyful expression, raindrops falling around, soft dramatic lighting, cinematic composition
"""
            else:
                # 中文输入（默认）- 原有逻辑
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
"""

        # 添加风格提示（只对 positive prompt）
        if prompt_type == "positive" and style != "无" and style in self.STYLE_PROMPTS:
            style_data = self.STYLE_PROMPTS[style]
            style_prompt = style_data["prompt"] if isinstance(style_data, dict) else style_data
            base_prompt += f"\n\n风格要求：{style_prompt}"

        # 添加质量词提示（只对 positive prompt）
        if prompt_type == "positive" and add_quality and quality_level in self.QUALITY_TAGS:
            base_prompt += f"\n\n请在 prompt 末尾添加以下质量词：{self.QUALITY_TAGS[quality_level]}"

        return base_prompt

    def _merge_styles(self, styles: list) -> str:
        """
        融合多个风格

        Args:
            styles: 风格名称列表

        Returns:
            融合后的风格 prompt
        """
        if not styles or styles == ['无']:
            return ""

        style_prompts = []
        for style in styles:
            if style != '无' and style in self.STYLE_PROMPTS:
                style_data = self.STYLE_PROMPTS[style]
                style_prompt = style_data["prompt"] if isinstance(style_data, dict) else style_data
                style_prompts.append(style_prompt)

        if not style_prompts:
            return ""

        # 融合多个风格
        return ", ".join(style_prompts)

    def _build_system_prompt_with_styles(self, styles: list, add_quality: bool, quality_level: int, prompt_type: str = "positive") -> str:
        """构建支持多风格的系统提示词"""
        base_prompt = self._build_system_prompt("无", add_quality, quality_level, prompt_type)

        # 如果有风格，添加融合后的风格提示
        if prompt_type == "positive" and styles and styles != ['无']:
            merged_style = self._merge_styles(styles)
            if merged_style:
                base_prompt += f"\n\n风格要求（融合以下风格）：{merged_style}"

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
        生成英文 prompt（支持多语言输入）

        Args:
            chinese_text: 输入描述（中文、日文或英文）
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

        # 检测输入语言
        detected_lang, confidence = detect_language(chinese_text)

        # 构建提示词（根据语言调整）
        system_prompt = self._build_system_prompt_multi(style, add_quality, quality_level, prompt_type, detected_lang)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": chinese_text}
        ]

        # 调用 API
        english_prompt = self._call_api(messages)

        return english_prompt.strip()

    def generate_with_language_info(self, input_text: str, style: str = "无", prompt_type: str = "positive") -> Tuple[str, str, float]:
        """
        生成英文 prompt 并返回语言检测结果

        Args:
            input_text: 输入描述（中文、日文或英文）
            style: 风格选择
            prompt_type: "positive" 或 "negative"

        Returns:
            (prompt, language_code, confidence)
        """
        detected_lang, confidence = detect_language(input_text)
        prompt = self.generate(input_text, style, prompt_type)
        return prompt, detected_lang, confidence

    def generate_with_styles(self, chinese_text: str, styles: list, prompt_type: str = "positive") -> str:
        """
        使用多风格生成英文 prompt

        Args:
            chinese_text: 中文描述
            styles: 风格列表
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

        # 构建提示词（支持多风格）
        system_prompt = self._build_system_prompt_with_styles(styles, add_quality, quality_level, prompt_type)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": chinese_text}
        ]

        # 调用 API
        english_prompt = self._call_api(messages)

        return english_prompt.strip()

    def rate_prompt(self, original_chinese: str, generated_english: str, style: str = "无") -> dict:
        """
        对生成的 prompt 进行质量评分

        Args:
            original_chinese: 原始中文描述
            generated_english: 生成的英文 prompt
            style: 使用的风格

        Returns:
            dict: 包含 score (1-10), strengths (优点), suggestions (改进建议)
        """
        system_prompt = """你是一个专业的 AI 绘画 prompt 质量评估专家。你的任务是评估生成的 Stable Diffusion prompt 质量。

请根据以下标准评分（1-10分）：
- **准确性（3分）**：是否准确翻译了原始描述的核心内容
- **完整性（3分）**：是否添加了合理的细节描述（光线、构图、情绪等）
- **专业性（2分）**：是否使用了正确的 SD 术语和标签格式
- **可生成性（2分）**：prompt 结构是否清晰，易于 AI 理解和生成

输出格式（必须是有效的 JSON）：
{"score": 8, "strengths": ["准确翻译了主体内容", "添加了适当的质量词"], "suggestions": ["可以添加更多关于光线的描述", "考虑加入构图相关词汇"]}

注意：
1. 只输出 JSON，不要有其他文字
2. strengths 列出 2-3 个优点
3. suggestions 列出 1-2 条具体改进建议
"""

        user_message = f"""请评估以下 prompt：

原始中文描述：{original_chinese}
使用风格：{style}
生成的英文 Prompt：{generated_english}

请给出评分和反馈。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]

        try:
            result = self._call_api(messages)

            # 尝试解析 JSON
            import json
            # 移除可能的 markdown 代码块标记
            result = result.strip()
            if result.startswith("```"):
                result = result.split("\n", 1)[1]  # 移除第一行
            if result.endswith("```"):
                result = result.rsplit("```", 1)[0]  # 移除最后的 ```
            result = result.strip()

            rating = json.loads(result)

            # 确保必要字段存在
            if "score" not in rating:
                rating["score"] = 7
            if "strengths" not in rating:
                rating["strengths"] = ["Prompt 结构清晰"]
            if "suggestions" not in rating:
                rating["suggestions"] = []

            return rating

        except Exception as e:
            # 如果解析失败，返回默认评分
            return {
                "score": 7,
                "strengths": ["Prompt 已生成"],
                "suggestions": ["评分解析失败，请重试"]
            }

    def enhance_prompt(self, original_prompt: str, enhancement_type: str = "general") -> dict:
        """
        增强现有 prompt

        Args:
            original_prompt: 原始英文 prompt
            enhancement_type: 增强类型 (general, detail, lighting, composition, quality)

        Returns:
            dict: 包含 enhanced (增强后的 prompt), changes (变更说明), tips (使用建议)
        """
        enhancement_prompts = {
            "general": "优化整体结构，添加细节描述，提升质量词",
            "detail": "添加更多细节描述（纹理、材质、特征等）",
            "lighting": "增强光线描述（光源、阴影、氛围光等）",
            "composition": "优化构图描述（角度、透视、焦点等）",
            "quality": "添加更高级的质量词和渲染参数"
        }

        enhancement_desc = enhancement_prompts.get(enhancement_type, enhancement_prompts['general'])

        system_prompt = """你是一个专业的 AI 绘画 prompt 增强专家。你的任务是增强用户现有的 Stable Diffusion prompt。

增强方向：""" + enhancement_desc + """

请遵循以下规则：
1. 保持原有 prompt 的核心内容不变
2. 在原有基础上进行增强，不要完全重写
3. 添加的描述要合理，符合 AI 绘画逻辑
4. 保持 prompt 结构清晰（主体 + 动作 + 外观 + 场景 + 光线 + 风格 + 质量）

输出格式（必须是有效的 JSON）：
{"enhanced": "增强后的完整 prompt", "changes": ["添加了光线描述", "添加了质量词"], "tips": ["此 prompt 适合写实风格", "可以尝试不同的光线效果"]}

注意：
1. 只输出 JSON，不要有其他文字
2. changes 列出 2-4 个具体变更
3. tips 列出 1-2 条使用建议
"""

        user_message = f"""请增强以下 prompt：

原始 Prompt：{original_prompt}

增强类型：{enhancement_type}

请给出增强后的 prompt 和说明。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]

        try:
            result = self._call_api(messages)
            import json

            # 清理 markdown 代码块标记
            result = result.strip()
            if result.startswith("```json"):
                result = result[7:]
            elif result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]
            result = result.strip()

            enhanced_data = json.loads(result)

            if "enhanced" not in enhanced_data:
                enhanced_data["enhanced"] = original_prompt
            if "changes" not in enhanced_data:
                enhanced_data["changes"] = ["增强完成"]
            if "tips" not in enhanced_data:
                enhanced_data["tips"] = []

            return enhanced_data

        except json.JSONDecodeError as e:
            print(f"[enhance_prompt] JSON 解析错误: {e}")
            return {
                "enhanced": original_prompt,
                "changes": [],
                "tips": ["JSON 解析错误，请重试"]
            }
        except Exception as e:
            print(f"[enhance_prompt] 错误: {e}")
            return {
                "enhanced": original_prompt,
                "changes": [],
                "tips": [f"增强失败: {str(e)}"]
            }

    def smart_negative(self, positive_prompt: str, negative_type: str = "general") -> dict:
        """
        智能生成 Negative Prompt

        Args:
            positive_prompt: Positive prompt 内容
            negative_type: 类型 (general, portrait, landscape, anime, realistic)

        Returns:
            dict: 包含 negative (negative prompt), reasoning (推理说明)
        """
        negative_prompts = {
            "general": "通用负面词（低质量、畸形、水印等）",
            "portrait": "人物肖像专用负面词（人脸畸形、多手指、解剖错误等）",
            "landscape": "风景专用负面词（模糊、噪点、透视错误等）",
            "anime": "动漫专用负面词（3D 渲染、写实风格冲突等）",
            "realistic": "写实专用负面词（动漫风格、过度饱和等）"
        }

        negative_desc = negative_prompts.get(negative_type, negative_prompts['general'])

        system_prompt = """你是一个专业的 AI 绘画 negative prompt 专家。

根据用户的 positive prompt 内容，智能生成合适的 negative prompt。

生成方向：""" + negative_desc + """

请遵循以下规则：
1. 分析 positive prompt 中的主题（人物、风景、动漫、写实等）
2. 根据主题选择合适的负面词
3. 添加常见质量负面词（低质量、模糊等）
4. 避免与 positive prompt 冲突

输出格式（必须是有效的 JSON）：
{"negative": "生成的 negative prompt", "reasoning": ["检测到人物主题，添加解剖负面词", "添加通用质量负面词"]}

注意：
1. 只输出 JSON，不要有其他文字
2. negative prompt 使用逗号分隔的关键词格式
3. reasoning 列出 2-3 条推理说明
"""

        user_message = f"""请根据以下 positive prompt 生成 negative prompt：

Positive Prompt：{positive_prompt}

类型：{negative_type}

请生成合适的 negative prompt。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]

        try:
            result = self._call_api(messages)
            import json

            # 清理 markdown 代码块标记
            result = result.strip()
            if result.startswith("```json"):
                result = result[7:]
            elif result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]
            result = result.strip()

            negative_data = json.loads(result)

            if "negative" not in negative_data:
                negative_data["negative"] = ", ".join(self.NEGATIVE_DEFAULTS)
            if "reasoning" not in negative_data:
                negative_data["reasoning"] = ["生成通用负面词"]

            return negative_data

        except json.JSONDecodeError as e:
            print(f"[smart_negative] JSON 解析错误: {e}")
            return {
                "negative": ", ".join(self.NEGATIVE_DEFAULTS),
                "reasoning": ["JSON 解析错误，使用默认负面词"]
            }
        except Exception as e:
            print(f"[smart_negative] 错误: {e}")
            return {
                "negative": ", ".join(self.NEGATIVE_DEFAULTS),
                "reasoning": [f"生成失败: {str(e)}"]
            }

    def generate_dual_version(self, chinese_text: str, style: str = "无") -> dict:
        """
        生成两个版本的 prompt 供用户选择

        Args:
            chinese_text: 中文描述
            style: 风格选择

        Returns:
            dict: 包含 version_a (简洁版), version_b (详细版), comparison (对比说明)
        """
        prompt_config = self.config.get("prompt", {})
        add_quality = prompt_config.get("add_quality_tags", True)
        quality_level = prompt_config.get("quality_level", 9)

        system_prompt = self._build_system_prompt(style, add_quality, quality_level, "positive")

        # 生成两个版本的指令
        dual_prompt = system_prompt + """

**额外要求：生成两个版本**

请生成两个不同版本的 prompt：

版本 A（简洁版）：
- 保持核心描述
- 使用较少的关键词
- 适合快速生成

版本 B（详细版）：
- 添加更多细节描述
- 包含完整的光线、构图、情绪描述
- 适合高质量生成

输出格式（必须是有效的 JSON）：
{"version_a": "简洁版 prompt", "version_b": "详细版 prompt", "comparison": {"a_style": "简洁、快速", "b_style": "详细、高质量", "recommendation": "首次尝试推荐 A 版，追求细节推荐 B 版"}}

只输出 JSON，不要有其他文字。
"""

        messages = [
            {"role": "system", "content": dual_prompt},
            {"role": "user", "content": chinese_text}
        ]

        try:
            result = self._call_api(messages)
            import json

            # 清理 markdown 代码块标记
            result = result.strip()
            if result.startswith("```json"):
                result = result[7:]
            elif result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]
            result = result.strip()

            dual_data = json.loads(result)

            if "version_a" not in dual_data:
                dual_data["version_a"] = result
            if "version_b" not in dual_data:
                dual_data["version_b"] = result
            if "comparison" not in dual_data:
                dual_data["comparison"] = {
                    "a_style": "简洁版",
                    "b_style": "详细版",
                    "recommendation": "根据需求选择"
                }

            return dual_data

        except json.JSONDecodeError as e:
            print(f"[generate_dual_version] JSON 解析错误: {e}")
            single_result = self.generate(chinese_text, style, "positive")
            return {
                "version_a": single_result,
                "version_b": single_result,
                "comparison": {
                    "a_style": "简洁版",
                    "b_style": "详细版",
                    "recommendation": "JSON 解析错误，已生成单版本"
                }
            }
        except Exception as e:
            print(f"[generate_dual_version] 错误: {e}")
            single_result = self.generate(chinese_text, style, "positive")
            return {
                "version_a": single_result,
                "version_b": single_result,
                "comparison": {
                    "a_style": "简洁版",
                    "b_style": "详细版",
                    "recommendation": f"解析失败，已生成单版本: {str(e)}"
                }
            }

    def generate_variants(self, chinese_text: str, style: str = "无", variant_types: list = None) -> dict:
        """
        生成不同表达方式的 prompt 变体

        Args:
            chinese_text: 中文描述
            style: 风格选择
            variant_types: 变体类型列表 ['concise', 'detailed', 'creative']

        Returns:
            dict: 包含各变体版本的 prompt
        """
        if variant_types is None:
            variant_types = ['concise', 'detailed', 'creative']

        prompt_config = self.config.get("prompt", {})
        add_quality = prompt_config.get("add_quality_tags", True)
        quality_level = prompt_config.get("quality_level", 9)

        system_prompt = self._build_system_prompt(style, add_quality, quality_level, "positive")

        # 构建变体指令
        variant_descriptions = {
            'concise': '简洁版：只保留核心关键词，去除冗余修饰，适合快速尝试',
            'detailed': '详细版：添加丰富的细节描述、修饰词、光线和构图说明',
            'creative': '创意版：加入意想不到的元素、风格碰撞、独特视角或惊喜元素'
        }

        requested_variants = [v for v in variant_types if v in variant_descriptions]
        if not requested_variants:
            requested_variants = ['concise', 'detailed', 'creative']

        variants_instruction = f"""

**额外要求：生成多个表达变体**

请生成以下 {len(requested_variants)} 个不同表达方式的 prompt 变体：

"""
        for v in requested_variants:
            variants_instruction += f"- {variant_descriptions[v]}\n"

        variants_instruction += """

输出格式（必须是有效的 JSON）：
{"variants": [{"type": "concise", "prompt": "简洁版 prompt 内容", "description": "核心关键词精简"}, {"type": "detailed", "prompt": "详细版 prompt 内容", "description": "添加细节和修饰词"}, {"type": "creative", "prompt": "创意版 prompt 内容", "description": "加入创意元素"}], "comparison": "各版本适合不同场景，简洁版适合快速尝试，详细版追求质量，创意版探索新可能"}

只输出 JSON，不要有其他文字。
"""

        messages = [
            {"role": "system", "content": system_prompt + variants_instruction},
            {"role": "user", "content": chinese_text}
        ]

        try:
            result = self._call_api(messages)
            import json

            # 清理 markdown 代码块标记
            result = result.strip()
            if result.startswith("```json"):
                result = result[7:]
            elif result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]
            result = result.strip()

            variants_data = json.loads(result)

            if "variants" not in variants_data:
                # 单个结果作为所有变体
                variants_data["variants"] = [
                    {"type": v, "prompt": result, "description": variant_descriptions.get(v, "")}
                    for v in requested_variants
                ]

            # 确保所有请求的变体类型都有
            existing_types = [v.get("type") for v in variants_data.get("variants", [])]
            for v in requested_variants:
                if v not in existing_types:
                    variants_data["variants"].append({
                        "type": v,
                        "prompt": self.generate(chinese_text, style, "positive"),
                        "description": variant_descriptions.get(v, "")
                    })

            if "comparison" not in variants_data:
                variants_data["comparison"] = "各变体适合不同使用场景"

            return variants_data

        except json.JSONDecodeError as e:
            print(f"[generate_variants] JSON 解析错误: {e}")
            single_result = self.generate(chinese_text, style, "positive")
            return {
                "variants": [
                    {"type": v, "prompt": single_result, "description": variant_descriptions.get(v, "")}
                    for v in requested_variants
                ],
                "comparison": f"JSON 解析错误，已生成单版本"
            }
        except Exception as e:
            print(f"[generate_variants] 错误: {e}")
            single_result = self.generate(chinese_text, style, "positive")
            return {
                "variants": [
                    {"type": v, "prompt": single_result, "description": variant_descriptions.get(v, "")}
                    for v in requested_variants
                ],
                "comparison": f"生成错误: {str(e)}"
            }

    def suggest_improvements(self, chinese_text: str, partial_prompt: str = "") -> dict:
        """
        实时建议改进

        Args:
            chinese_text: 用户输入的中文描述
            partial_prompt: 已生成的部分 prompt（可选）

        Returns:
            dict: 包含 suggestions (建议列表), keywords (关键词推荐)
        """
        system_prompt = """你是一个专业的 AI 绘画 prompt 建议专家。

你的任务是根据用户的中文描述，提供 prompt 改进建议和关键词推荐。

请遵循以下规则：
1. 分析用户描述中的关键元素
2. 建议可以添加的描述方向（光线、构图、情绪等）
3. 推荐具体的中文描述词汇（用户可以直接使用）

输出格式（必须是有效的 JSON）：
{"suggestions": [{"direction": "光线", "reason": "可以添加光线描述增强氛围", "example": "金色阳光"}, {"direction": "构图", "reason": "建议添加视角描述", "example": "低角度仰拍"}], "keywords": {"主体": ["年轻女孩", "女性", "儿童"], "动作": ["跳舞", "奔跑", "静坐"], "氛围": ["欢乐", "宁静", "戏剧性"]}}

注意：
1. 只输出 JSON，不要有其他文字
2. suggestions 列出 3-5 个建议方向，example 必须是中文
3. keywords 按类别分组推荐中文关键词
4. 所有推荐内容必须是中文，方便用户直接使用
"""

        user_message = f"""请根据以下描述提供建议：

中文描述：{chinese_text}
已有 Prompt：{partial_prompt if partial_prompt else "无"}

请给出改进建议和关键词推荐。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]

        try:
            result = self._call_api(messages)
            import json

            # 清理 markdown 代码块标记
            result = result.strip()
            if result.startswith("```json"):
                result = result[7:]
            elif result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]
            result = result.strip()

            suggest_data = json.loads(result)

            if "suggestions" not in suggest_data:
                suggest_data["suggestions"] = []
            if "keywords" not in suggest_data:
                suggest_data["keywords"] = {}

            return suggest_data

        except json.JSONDecodeError as e:
            print(f"[suggest_improvements] JSON 解析错误: {e}")
            return {
                "suggestions": [],
                "keywords": {}
            }
        except Exception as e:
            print(f"[suggest_improvements] 错误: {e}")
            return {
                "suggestions": [],
                "keywords": {}
            }

    # ==================== Inpainting 修复助手 ====================

    # 预设问题类型
    INPAINT_PROBLEM_TYPES = {
        "手部问题": {
            "keywords": ["hand", "finger", "arm", "palm", "fist", "gesture"],
            "positive_hint": "detailed hands, correct anatomy, natural pose",
            "negative_hint": "bad hands, extra fingers, missing fingers, malformed hands, deformed fingers",
            "subtypes": {
                "extra_fingers": {"positive": "exactly 5 fingers, correct finger count", "negative": "extra fingers, more than 5 fingers, additional digits"},
                "missing_fingers": {"positive": "complete hand with all fingers", "negative": "missing fingers, incomplete hand, fewer than 5 fingers"},
                "twisted_hand": {"positive": "natural hand pose, correct anatomy, relaxed hand", "negative": "twisted hand, contorted fingers, unnatural pose"},
                "bad_gesture": {"positive": "natural gesture, intended hand pose", "negative": "wrong gesture, unintended pose"}
            }
        },
        "面部问题": {
            "keywords": ["face", "eye", "nose", "mouth", "ear", "expression", "profile"],
            "positive_hint": "beautiful detailed face, symmetrical features, correct proportions",
            "negative_hint": "deformed face, asymmetrical, crossed eyes, bad proportions, disfigured",
            "subtypes": {
                "asymmetrical_face": {"positive": "symmetrical face, balanced features", "negative": "asymmetrical face, uneven features"},
                "deformed_face": {"positive": "normal face, correct facial structure", "negative": "deformed face, disfigured, malformed features"},
                "bad_expression": {"positive": "natural expression, intended emotion", "negative": "unnatural expression, stiff face"}
            }
        },
        "背景问题": {
            "keywords": ["background", "environment", "scenery", "surroundings"],
            "positive_hint": "clean background, detailed environment, cohesive atmosphere",
            "negative_hint": "cluttered background, unwanted objects, inconsistent style",
            "subtypes": {
                "extra_people": {"positive": "empty background, no people behind", "negative": "people in background, unwanted figures, extra person"},
                "extra_objects": {"positive": "clean scene, only intended elements", "negative": "unwanted objects, extra items, clutter"},
                "inconsistent_style": {"positive": "coherent style, matching atmosphere", "negative": "style mismatch, inconsistent rendering"}
            }
        },
        "肢体问题": {
            "keywords": ["body", "leg", "foot", "torso", "pose", "anatomy"],
            "positive_hint": "correct anatomy, natural pose, proper proportions",
            "negative_hint": "extra limbs, missing limbs, bad anatomy, floating limbs",
            "subtypes": {
                "extra_limbs": {"positive": "correct number of limbs, normal body", "negative": "extra arm, extra leg, additional limb"},
                "missing_limbs": {"positive": "complete body, all limbs present", "negative": "missing arm, missing leg, incomplete body"},
                "bad_pose": {"positive": "natural pose, anatomically correct position", "negative": "unnatural pose, impossible position, contorted body"}
            }
        },
        "服装问题": {
            "keywords": ["clothes", "dress", "shirt", "outfit", "costume", "fabric"],
            "positive_hint": "detailed clothing, proper fit, realistic fabric",
            "negative_hint": "clothing mesh, incorrect fit, torn fabric",
            "subtypes": {
                "clothing_mesh": {"positive": "clothing separate from skin, proper layering", "negative": "clothes fused with body, mesh artifact, clipping"},
                "wrong_color": {"positive": "correct color as described, accurate hue", "negative": "wrong color, different color than intended"},
                "missing_clothes": {"positive": "complete outfit, all clothing items", "negative": "missing clothing, partial outfit"}
            }
        },
        "头发问题": {
            "keywords": ["hair", "hairstyle", "bangs", "strands"],
            "positive_hint": "detailed hair, natural flow, proper volume",
            "negative_hint": "bad hair, floating strands, unnatural volume",
            "subtypes": {
                "floating_hair": {"positive": "hair attached to head, natural connection", "negative": "floating hair, disconnected strands, hair not touching head"},
                "bad_hairline": {"positive": "natural hairline, proper forehead boundary", "negative": "wrong hairline, receding hairline, unnatural edge"},
                "unnatural_hair": {"positive": "realistic hair flow, natural volume", "negative": "unnatural hair, stiff strands, impossible flow"}
            }
        },
        "眼睛问题": {
            "keywords": ["eye", "pupil", "iris", "eyelash", "gaze"],
            "positive_hint": "beautiful detailed eyes, symmetrical, sparkling, correct position",
            "negative_hint": "crossed eyes, asymmetrical eyes, misaligned gaze, dead eyes",
            "subtypes": {
                "crossed_eyes": {"positive": "eyes looking forward, aligned gaze", "negative": "crossed eyes, squint, misaligned eyes"},
                "asymmetrical_eyes": {"positive": "symmetrical eyes, matching size and shape", "negative": "uneven eyes, different sized eyes, asymmetrical"},
                "dead_eyes": {"positive": "lively eyes, sparkling, expressive gaze", "negative": "dead eyes, empty stare, lifeless look"}
            }
        },
        "其他问题": {
            "keywords": ["fix", "correct", "repair", "issue", "problem"],
            "positive_hint": "high quality, detailed, correct, natural",
            "negative_hint": "low quality, bad, deformed, wrong",
            "subtypes": {}
        }
    }

    def generate_inpaint_prompt(self, original_prompt: str, problem_type: str,
                                problem_description: str = "", style: str = "无",
                                problem_subtype: str = "") -> dict:
        """
        生成 Inpainting 修复 Prompt

        Args:
            original_prompt: 原 Prompt
            problem_type: 问题类型（手部问题、面部问题等）
            problem_description: 用户描述的具体问题
            style: 原图风格
            problem_subtype: 细分问题类型

        Returns:
            {
                "positive": "修复用 positive prompt",
                "negative": "修复用 negative prompt",
                "tips": "使用建议",
                "denoising_strength": "推荐的重绘强度"
            }
        """
        # 获取问题类型配置
        problem_config = self.INPAINT_PROBLEM_TYPES.get(problem_type, {
            "keywords": [],
            "positive_hint": "high quality, detailed, correct",
            "negative_hint": "low quality, bad, deformed",
            "subtypes": {}
        })

        # 获取细分问题配置
        subtype_config = {}
        if problem_subtype and problem_config.get("subtypes"):
            subtype_config = problem_config["subtypes"].get(problem_subtype, {})

        # 确定要使用的关键词
        keywords = problem_config.get("keywords", [])[:5]

        # 构建系统提示
        subtype_info = f"\n具体问题: {problem_subtype}" if problem_subtype else ""
        system_prompt = f"""你是一个 Stable Diffusion Inpainting 专家。用户需要修复生成图片中的问题。

原始 Prompt: {original_prompt}
风格: {style}
问题类型: {problem_type}{subtype_info}
用户描述的问题: {problem_description or "未提供具体描述"}

请生成适合 Inpainting 修复的 Prompt。要求：
1. Positive prompt 应该描述修复区域应该是什么样子，而不是整张图
2. 保持与原图风格一致
3. 使用精确、具体的描述词
4. 长度适中（30-60 个英文单词）
5. 包含以下关键词有助于修复: {', '.join(keywords) if keywords else 'detailed, correct, natural'}

请以 JSON 格式返回：
{{
    "positive": "修复用的 positive prompt",
    "negative": "修复用的 negative prompt",
    "tips": "使用建议（如遮罩范围、重绘强度等）",
    "denoising_strength": 推荐的重绘强度(0.0-1.0之间的小数，通常0.4-0.7)
}}"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"请为{problem_type}{' - ' + problem_subtype if problem_subtype else ''}生成修复 Prompt"}
        ]

        try:
            result = self._call_api(messages)

            # 清理 Markdown 代码块
            if result.startswith("```json"):
                result = result[7:]
            elif result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]
            result = result.strip()

            inpaint_data = json.loads(result)

            # 如果有细分问题配置，增强默认值
            default_positive = subtype_config.get("positive", problem_config.get("positive_hint", "high quality, detailed"))
            default_negative = subtype_config.get("negative", problem_config.get("negative_hint", "low quality, bad"))

            # 确保必要字段存在
            if "positive" not in inpaint_data:
                inpaint_data["positive"] = default_positive
            if "negative" not in inpaint_data:
                inpaint_data["negative"] = default_negative
            if "tips" not in inpaint_data:
                inpaint_data["tips"] = f"建议遮罩问题区域，使用中等重绘强度"
            if "denoising_strength" not in inpaint_data:
                inpaint_data["denoising_strength"] = 0.5

            return inpaint_data

        except json.JSONDecodeError as e:
            print(f"[generate_inpaint_prompt] JSON 解析错误: {e}")
            # 返回基于问题类型的默认值
            default_positive = subtype_config.get("positive", problem_config.get("positive_hint", "high quality, detailed"))
            default_negative = subtype_config.get("negative", problem_config.get("negative_hint", "low quality, bad"))
            return {
                "positive": f"{default_positive}, matching the original style",
                "negative": default_negative,
                "tips": f"遮罩{problem_type}区域，调整重绘强度直到满意",
                "denoising_strength": 0.5
            }
        except Exception as e:
            print(f"[generate_inpaint_prompt] 错误: {e}")
            return {
                "positive": "detailed, high quality, correct anatomy",
                "negative": "low quality, bad anatomy, deformed",
                "tips": "遮罩问题区域进行修复",
                "denoising_strength": 0.5
            }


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
