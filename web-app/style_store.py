# -*- coding: utf-8 -*-
"""
Style Store - 自定义风格存储模块
支持用户自定义风格的 CRUD 操作，与内建风格合并显示
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict


@dataclass
class StyleItem:
    """风格项"""
    id: str
    name: str
    prompt: str
    created_at: str
    is_builtin: bool = False

    @classmethod
    def create(cls, name: str, prompt: str) -> "StyleItem":
        """创建新的自定义风格"""
        import uuid
        return cls(
            id=str(uuid.uuid4()),
            name=name,
            prompt=prompt,
            created_at=datetime.now().isoformat(),
            is_builtin=False
        )


class StyleStore:
    """风格存储器"""

    # 内建风格列表（与 main.py 中的 STYLE_PROMPTS 对应）
    BUILTIN_STYLES = {
        "无": "",
        "写实照片": "photorealistic, highly detailed, professional photography, natural lighting",
        "动漫风格": "anime style, vibrant colors, clean lines, Japanese animation style",
        "油画": "oil painting, textured brush strokes, classical art style",
        "赛博朋克": "cyberpunk, neon lights, futuristic, high tech, dark atmosphere",
        "幻想风格": "fantasy style, magical, ethereal, dreamy atmosphere",
        "极简主义": "minimalist, clean composition, simple shapes, negative space",
    }

    def __init__(self, styles_path: Optional[str] = None):
        """
        初始化风格存储器

        Args:
            styles_path: 风格文件路径，默认与 main.py 同目录
        """
        if styles_path is None:
            import sys
            if getattr(sys, 'frozen', False):
                self.data_dir = os.path.dirname(sys.executable)
            else:
                self.data_dir = os.path.dirname(os.path.abspath(__file__))
            self.styles_path = os.path.join(self.data_dir, "styles.json")
        else:
            self.styles_path = styles_path

        self.custom_styles: List[StyleItem] = []
        self.load()

    def load(self) -> None:
        """加载自定义风格"""
        if not os.path.exists(self.styles_path):
            self.custom_styles = []
            return

        try:
            with open(self.styles_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.custom_styles = [StyleItem(**item) for item in data]
        except (json.JSONDecodeError, KeyError, TypeError):
            # 文件损坏，从头开始
            self.custom_styles = []

    def save(self) -> None:
        """保存自定义风格"""
        with open(self.styles_path, "w", encoding="utf-8") as f:
            json.dump([asdict(item) for item in self.custom_styles], f, ensure_ascii=False, indent=2)

    def get_all(self) -> List[StyleItem]:
        """
        获取所有风格（内建 + 自定义）

        Returns:
            合并后的风格列表
        """
        # 内建风格
        builtin = [
            StyleItem(
                id=f"builtin_{name}",
                name=name,
                prompt=prompt,
                created_at="",
                is_builtin=True
            )
            for name, prompt in self.BUILTIN_STYLES.items()
        ]
        # 合并：内建在前，自定义在后
        return builtin + self.custom_styles

    def get_names(self) -> List[str]:
        """获取所有风格名称（用于 SegmentedButton）"""
        return [item.name for item in self.get_all()]

    def get_prompt(self, name: str) -> str:
        """
        根据风格名称获取 prompt

        Args:
            name: 风格名称

        Returns:
            对应的 prompt 字符串
        """
        for item in self.get_all():
            if item.name == name:
                return item.prompt
        return ""

    def add(self, name: str, prompt: str) -> StyleItem:
        """
        添加自定义风格

        Args:
            name: 风格名称
            prompt: 风格 prompt

        Returns:
            新创建的风格项
        """
        item = StyleItem.create(name, prompt)
        self.custom_styles.append(item)
        self.save()
        return item

    def update(self, style_id: str, name: Optional[str] = None, prompt: Optional[str] = None) -> Optional[StyleItem]:
        """
        更新自定义风格

        Args:
            style_id: 风格 ID
            name: 新的名称（可选）
            prompt: 新的 prompt（可选）

        Returns:
            更新后的风格项，如果未找到则返回 None
        """
        for item in self.custom_styles:
            if item.id == style_id:
                if name is not None:
                    item.name = name
                if prompt is not None:
                    item.prompt = prompt
                self.save()
                return item
        return None

    def delete(self, style_id: str) -> bool:
        """
        删除自定义风格

        Args:
            style_id: 风格 ID

        Returns:
            是否删除成功
        """
        for i, item in enumerate(self.custom_styles):
            if item.id == style_id:
                self.custom_styles.pop(i)
                self.save()
                return True
        return False

    def is_custom_style(self, name: str) -> bool:
        """判断是否为自定义风格"""
        return any(item.name == name and not item.is_builtin for item in self.get_all())

    @property
    def custom_count(self) -> int:
        """自定义风格数量"""
        return len(self.custom_styles)
