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
    category: str = "自定义"

    @classmethod
    def create(cls, name: str, prompt: str) -> "StyleItem":
        """创建新的自定义风格"""
        import uuid
        return cls(
            id=str(uuid.uuid4()),
            name=name,
            prompt=prompt,
            created_at=datetime.now().isoformat(),
            is_builtin=False,
            category="自定义"
        )


class StyleStore:
    """风格存储器"""

    # 内建风格列表（与 main.py 中的 STYLE_PROMPTS 对应）
    # 格式：{风格名：{prompt: 提示词，category: 分类}}
    BUILTIN_STYLES = {
        "无": {"prompt": "", "category": "无"},
        # 摄影类
        "写实照片": {"prompt": "photorealistic, highly detailed, professional photography, natural lighting", "category": "摄影"},
        # 艺术绘画
        "动漫风格": {"prompt": "anime style, vibrant colors, clean lines, Japanese animation style", "category": "艺术绘画"},
        "油画": {"prompt": "oil painting, textured brush strokes, classical art style", "category": "艺术绘画"},
        "水彩画": {"prompt": "watercolor painting, soft edges, translucent layers, delicate brushwork, dreamy atmosphere", "category": "艺术绘画"},
        "素描": {"prompt": "pencil sketch, black and white, fine lines, shading, hand drawn", "category": "艺术绘画"},
        "中国风": {"prompt": "Chinese traditional style, ink wash painting, elegant brushwork, oriental aesthetic", "category": "艺术绘画"},
        "印象派": {"prompt": "Impressionism style, visible brushstrokes, emphasis on light, Monet inspired", "category": "艺术绘画"},
        "超现实主义": {"prompt": "surrealism, dreamlike, impossible geometry, Salvador Dali style, mind-bending", "category": "艺术绘画"},
        "哥特风格": {"prompt": "gothic style, dark atmosphere, ornate details, medieval, mysterious", "category": "艺术绘画"},
        "洛可可风格": {"prompt": "Rococo style, ornate decoration, pastel colors, elegant, 18th century French", "category": "艺术绘画"},
        "装饰艺术": {"prompt": "Art Deco style, geometric patterns, luxurious materials, 1920s elegance", "category": "艺术绘画"},
        # 现代设计
        "极简主义": {"prompt": "minimalist, clean composition, simple shapes, negative space", "category": "现代设计"},
        "赛博朋克": {"prompt": "cyberpunk, neon lights, futuristic, high tech, dark atmosphere", "category": "现代设计"},
        "蒸汽朋克": {"prompt": "steampunk, brass and copper, gears, Victorian era, industrial aesthetic", "category": "现代设计"},
        "波普艺术": {"prompt": "pop art, bold colors, comic book style, Andy Warhol inspired, graphic design", "category": "现代设计"},
        "低多边形": {"prompt": "low poly style, geometric shapes, faceted surfaces, modern 3D aesthetic", "category": "现代设计"},
        # 3D 渲染
        "3D 渲染": {"prompt": "3D render, octane render, high poly, PBR materials, ray tracing", "category": "3D 渲染"},
        "像素艺术": {"prompt": "pixel art, 8-bit style, retro game aesthetic, limited color palette", "category": "3D 渲染"},
        # 氛围风格
        "幻想风格": {"prompt": "fantasy style, magical, ethereal, dreamy atmosphere", "category": "氛围风格"},
        "电影感": {"prompt": "cinematic, dramatic lighting, color graded, wide aspect ratio, film grain", "category": "氛围风格"},
        "梦幻风格": {"prompt": "dreamy style, soft focus, pastel colors, ethereal lighting, fairy tale", "category": "氛围风格"},
        "恐怖风格": {"prompt": "horror style, dark shadows, eerie atmosphere, unsettling, Gothic horror", "category": "氛围风格"},
        "童话风格": {"prompt": "fairy tale style, whimsical, bright colors, storybook illustration, magical", "category": "氛围风格"},
        # 题材风格
        "科幻写实": {"prompt": "hard sci-fi, realistic technology, spacecraft, space station, scientific accuracy", "category": "题材风格"},
        "废土风格": {"prompt": "post-apocalyptic, wasteland, ruined buildings, survival gear, Mad Max inspired", "category": "题材风格"},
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
                prompt=data["prompt"],
                created_at="",
                is_builtin=True,
                category=data.get("category", "其他")
            )
            for name, data in self.BUILTIN_STYLES.items()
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
