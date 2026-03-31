# -*- coding: utf-8 -*-
"""
Style Merger - 风格融合模块
检测风格冲突，智能融合多种风格
"""

from typing import List, Tuple, Optional, Dict
from prompt_generator import PromptGenerator


class StyleMerger:
    """风格融合器"""

    # 风格冲突规则
    CONFLICT_PAIRS = [
        # (风格1, 风格2或列表, 冲突原因)
        ("极简", "繁复", "风格对立"),
        ("极简", "洛可可风格", "风格对立"),
        ("暗黑", ["明亮", "童话风格", "梦幻风格", "田园"], "氛围冲突"),
        ("写实照片", ["动漫风格", "像素艺术", "赛璐璐风格", "日系插画"], "技法冲突"),
        ("恐怖风格", ["童话风格", "梦幻风格", "儿童插画"], "氛围冲突"),
        ("赛博朋克", ["童话风格", "中国风", "田园"], "主题冲突"),
        ("蒸汽朋克", ["日系插画", "韩漫风格", "Niji风格"], "主题冲突"),
        ("哥特风格", ["童话风格", "儿童插画", "梦幻风格"], "氛围冲突"),
    ]

    # 风格推荐规则（基于主题关键词）
    TOPIC_STYLE_MAP = {
        "少女": ["日系插画", "赛璐璐风格", "动漫风格", "Niji风格", "Pixiv热门"],
        "男孩": ["动漫风格", "美漫风格", "日系插画"],
        "风景": ["写实照片", "油画", "水彩画", "印象派", "电影感"],
        "城市": ["写实照片", "赛博朋克", "3D 渲染", "电影感"],
        "森林": ["幻想风格", "水彩画", "油画", "童话风格"],
        "海洋": ["水彩画", "油画", "幻想风格", "梦幻风格"],
        "夜晚": ["赛博朋克", "恐怖风格", "电影感", "梦幻风格"],
        "战斗": ["美漫风格", "游戏原画", "概念设计", "动漫风格"],
        "可爱": ["儿童插画", "日系插画", "扁平插画", "童话风格"],
        "科幻": ["科幻写实", "赛博朋克", "概念设计", "3D 渲染"],
        "古风": ["中国风", "现代水墨", "油画", "水彩画"],
        "人物": ["写实照片", "动漫风格", "游戏原画", "油画"],
    }

    def __init__(self, generator: PromptGenerator):
        self.generator = generator

    def detect_conflicts(self, styles: List[str]) -> List[Tuple[str, str, str]]:
        """
        检测风格冲突

        Args:
            styles: 用户选择的风格列表

        Returns:
            冲突列表，每个元素为 (风格1, 风格2, 冲突原因)
        """
        conflicts = []

        for style1, style2_or_list, reason in self.CONFLICT_PAIRS:
            if style1 in styles:
                target_styles = [style2_or_list] if isinstance(style2_or_list, str) else style2_or_list
                for style2 in target_styles:
                    if style2 in styles:
                        conflicts.append((style1, style2, reason))

        return conflicts

    def recommend_styles(self, chinese_text: str, max_recommendations: int = 5) -> List[Dict]:
        """
        基于用户描述推荐风格

        Args:
            chinese_text: 用户输入的中文描述
            max_recommendations: 最大推荐数量

        Returns:
            推荐风格列表，每个元素包含 name, reason, confidence
        """
        import requests

        recommendations = []

        # 基于关键词匹配
        for keyword, matched_styles in self.TOPIC_STYLE_MAP.items():
            if keyword in chinese_text:
                for style in matched_styles:
                    recommendations.append({
                        "name": style,
                        "reason": f"检测到关键词「{keyword}」",
                        "confidence": 0.8
                    })

        # 去重并排序
        seen = set()
        unique_recommendations = []
        for rec in recommendations:
            if rec["name"] not in seen:
                seen.add(rec["name"])
                unique_recommendations.append(rec)

        return unique_recommendations[:max_recommendations]

    def merge_styles_prompt(self, styles: List[str]) -> str:
        """
        生成风格融合的 prompt

        Args:
            styles: 要融合的风格列表

        Returns:
            融合后的风格 prompt
        """
        import requests

        if len(styles) <= 1:
            # 单一风格，直接返回预设
            from style_store import StyleStore
            store = StyleStore()
            all_styles = store.get_all()
            for style in all_styles:
                if style.name == styles[0]:
                    return style.prompt
            return ""

        # 多风格，使用 AI 融合
        system_prompt = """你是一个专业的 AI 绘画风格融合师。你的任务是将多个艺术风格融合成一个和谐的 prompt。

规则：
1. 保留每个风格的核心特征
2. 确保风格之间不冲突
3. 输出融合后的英文风格描述（50-100词）
4. 只输出融合后的 prompt，不要解释"""

        user_prompt = f"请融合以下艺术风格：{', '.join(styles)}"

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
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.5,
            "max_tokens": 200
        }

        try:
            response = requests.post(endpoint, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            # 失败时简单拼接
            return ", ".join(styles)

    def get_style_suggestion(self, chinese_text: str, current_styles: List[str]) -> Dict:
        """
        获取风格建议（包含推荐和冲突检测）

        Args:
            chinese_text: 用户输入的中文描述
            current_styles: 当前已选择的风格

        Returns:
            包含推荐风格和冲突警告的字典
        """
        # 检测冲突
        conflicts = self.detect_conflicts(current_styles)

        # 获取推荐
        recommendations = self.recommend_styles(chinese_text)

        # 过滤已选择的风格
        recommendations = [r for r in recommendations if r["name"] not in current_styles]

        return {
            "conflicts": conflicts,
            "recommendations": recommendations,
            "has_conflicts": len(conflicts) > 0
        }