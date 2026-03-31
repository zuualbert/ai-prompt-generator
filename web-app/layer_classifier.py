# -*- coding: utf-8 -*-
"""
Layer Classifier - Prompt 分层模块
将用户输入分类为主体、环境、光线、构图、质量五层
"""

from typing import Dict, Optional
import json
from prompt_generator import PromptGenerator


class LayerClassifier:
    """Prompt 分层分类器"""

    LAYER_SYSTEM_PROMPT = """你是一个专业的 AI 绘画 prompt 分析师。你的任务是将用户的中文描述分解成五个层次：

1. **主体层 (subject)**：主要人物、物体、角色
2. **环境层 (environment)**：背景、场景、天气、地点
3. **光线层 (lighting)**：光源、时间、氛围、光影效果
4. **构图层 (composition)**：视角、景别、布局、动态
5. **质量层 (quality)**：画质、风格、细节程度

请分析用户的描述，为每个层次生成对应的英文 prompt。
如果用户描述中没有明确提到某个层次，请根据上下文补充合理的描述。

输出格式（JSON）：
{
  "subject": "主体描述（英文）",
  "environment": "环境描述（英文）",
  "lighting": "光线描述（英文）",
  "composition": "构图描述（英文）",
  "quality": "质量描述（英文）"
}

只输出 JSON，不要其他解释。
"""

    OPTIMIZE_SYSTEM_PROMPT = """你是一个专业的 AI 绘画 prompt 优化师。你的任务是增强用户的五个层次描述，使其更加详细、专业。

优化规则：
1. **主体层**：添加外貌细节、服装、表情、姿态
2. **环境层**：添加背景细节、氛围元素、天气效果
3. **光线层**：添加光源类型、色温、光影效果
4. **构图层**：添加视角、景深、动态感
5. **质量层**：添加质量词、风格词、渲染技术

输出格式（JSON）：
{
  "subject": "增强后的主体描述",
  "environment": "增强后的环境描述",
  "lighting": "增强后的光线描述",
  "composition": "增强后的构图描述",
  "quality": "增强后的质量描述",
  "combined": "合并后的完整 prompt"
}

只输出 JSON，不要其他解释。
"""

    def __init__(self, generator: PromptGenerator):
        self.generator = generator

    def classify(self, chinese_text: str) -> Dict[str, str]:
        """
        将中文描述分类成五个层次

        Args:
            chinese_text: 用户输入的中文描述

        Returns:
            包含五个层次的字典
        """
        import requests

        endpoint = self.generator.API_ENDPOINTS.get(
            self.generator.provider,
            self.generator.API_ENDPOINTS["deepseek"]
        )

        headers = {
            "Authorization": f"Bearer {self.generator.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.generator.model,
            "messages": [
                {"role": "system", "content": self.LAYER_SYSTEM_PROMPT},
                {"role": "user", "content": chinese_text}
            ],
            "temperature": 0.3,
            "max_tokens": 1000
        }

        try:
            response = requests.post(endpoint, headers=headers, json=payload, timeout=30)
            response.raise_for_status()

            content = response.json()["choices"][0]["message"]["content"]

            # 解析 JSON
            # 移除可能的 markdown 代码块标记
            content = content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]

            layers = json.loads(content)

            # 确保所有层次都存在
            default_layers = {
                "subject": "",
                "environment": "",
                "lighting": "",
                "composition": "",
                "quality": ""
            }
            default_layers.update({k: v for k, v in layers.items() if k in default_layers})

            return default_layers

        except json.JSONDecodeError:
            # 解析失败，返回空层
            return {
                "subject": chinese_text,
                "environment": "",
                "lighting": "",
                "composition": "",
                "quality": ""
            }
        except Exception as e:
            raise RuntimeError(f"分层失败: {str(e)}")

    def optimize(self, layers: Dict[str, str]) -> Dict[str, str]:
        """
        一键优化各层次描述

        Args:
            layers: 五个层次的字典

        Returns:
            优化后的层次字典
        """
        import requests

        endpoint = self.generator.API_ENDPOINTS.get(
            self.generator.provider,
            self.generator.API_ENDPOINTS["deepseek"]
        )

        headers = {
            "Authorization": f"Bearer {self.generator.api_key}",
            "Content-Type": "application/json"
        }

        # 构建优化请求
        user_input = f"""请优化以下 prompt 层次：
主体层：{layers.get('subject', '')}
环境层：{layers.get('environment', '')}
光线层：{layers.get('lighting', '')}
构图层：{layers.get('composition', '')}
质量层：{layers.get('quality', '')}
"""

        payload = {
            "model": self.generator.model,
            "messages": [
                {"role": "system", "content": self.OPTIMIZE_SYSTEM_PROMPT},
                {"role": "user", "content": user_input}
            ],
            "temperature": 0.5,
            "max_tokens": 1500
        }

        try:
            response = requests.post(endpoint, headers=headers, json=payload, timeout=45)
            response.raise_for_status()

            content = response.json()["choices"][0]["message"]["content"]

            # 解析 JSON
            content = content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]

            optimized = json.loads(content)

            return optimized

        except json.JSONDecodeError:
            # 解析失败，返回原始层次
            return layers
        except Exception as e:
            raise RuntimeError(f"优化失败: {str(e)}")

    def combine_layers(self, layers: Dict[str, str]) -> str:
        """
        合并各层次为完整 prompt

        Args:
            layers: 五个层次的字典

        Returns:
            合并后的完整 prompt
        """
        parts = []
        for layer_name in ["subject", "environment", "lighting", "composition", "quality"]:
            if layers.get(layer_name):
                parts.append(layers[layer_name])

        return ", ".join(parts)