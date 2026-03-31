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
    description: str = ""  # 风格说明文字

    @classmethod
    def create(cls, name: str, prompt: str, description: str = "") -> "StyleItem":
        """创建新的自定义风格"""
        import uuid
        return cls(
            id=str(uuid.uuid4()),
            name=name,
            prompt=prompt,
            created_at=datetime.now().isoformat(),
            is_builtin=False,
            category="自定义",
            description=description
        )


class StyleStore:
    """风格存储器"""

    # 内建风格列表（与 main.py 中的 STYLE_PROMPTS 对应）
    # 格式：{风格名：{prompt: 提示词，category: 分类，description: 说明}}
    # 参考 Gemini 深度研究报告（2026-03-30）
    BUILTIN_STYLES = {
        "无": {"prompt": "", "category": "无", "description": "不添加任何风格提示词"},
        # ======== 动漫细分类（基于研究报告）========
        # 经典日系动画风格
        "赛璐璐风格": {"prompt": "cel shading, flat colors, clean lineart, crisp edges, anime aesthetic", "category": "动漫细分", "description": "经典动画上色技法，平涂色彩、清晰轮廓线，像传统手绘动画"},
        "吉卜力风格": {"prompt": "Studio Ghibli style, hand-drawn animation, soft watercolor backgrounds, warm colors, whimsical atmosphere", "category": "动漫细分", "description": "宫崎骏吉卜力工作室风格，温馨梦幻、水彩背景、细腻手绘感"},
        "新海诚风格": {"prompt": "Makoto Shinkai style, hyper-detailed backgrounds, lens flare, atmospheric lighting, sunset colors, emotional atmosphere", "category": "动漫细分", "description": "新海诚电影风格，超精细背景、光影氛围、夕阳色调"},
        "京阿尼风格": {"prompt": "Kyoto Animation style, soft shading, detailed character art, warm lighting, Violet Evergarden aesthetic, delicate features", "category": "动漫细分", "description": "京都动画风格，柔美渲染、细腻角色、精致光影，《紫罗兰永恒花园》品质"},
        "90年代动漫": {"prompt": "90s anime aesthetic, cel animation, classic anime coloring, nostalgic, VHS grain", "category": "动漫细分", "description": "90年代经典动漫风格，复古手绘、怀旧质感、VHS录像带美学"},
        # 视觉特征分类
        "萌系画风": {"prompt": "moe style, big eyes, soft rounded features, pastel colors, kawaii", "category": "动漫细分", "description": "萌系可爱风格，大眼睛、圆润柔和、粉嫩色调"},
        "燃系画风": {"prompt": "hot-blooded anime style, dynamic action poses, bold lines, intense expressions, dramatic shading, shounen aesthetic", "category": "动漫细分", "description": "热血少年漫风格，动感姿势、粗犷线条、激烈表情"},
        "暗黑动漫": {"prompt": "dark anime aesthetic, gloomy atmosphere, desaturated colors, psychological horror, mysterious shadows", "category": "动漫细分", "description": "暗黑压抑风格，阴郁氛围、低饱和度、心理惊悚美学"},
        "少女漫风格": {"prompt": "shoujo manga style, delicate linework, flowery backgrounds, sparkles, romantic atmosphere, soft coloring", "category": "动漫细分", "description": "少女漫画风格，纤细线条、花朵背景、浪漫氛围、闪亮效果"},
        "少年漫风格": {"prompt": "shounen manga style, dynamic action lines, dramatic poses, intense expressions, battle scenes", "category": "动漫细分", "description": "少年漫画风格，动作线、动感姿势、热血战斗场面"},
        # ======== Pixiv 热门画师风格（基于研究报告）========
        # 高人气画师
        "Wlop风格": {"prompt": "Wlop style, semi-realistic anime, detailed rendering, dramatic lighting, polished digital art, Ghostblade aesthetic", "category": "Pixiv画师", "description": "Wlop画师风格，半写实动漫、精细渲染、戏剧光影，《鬼刀》美学"},
        "Ask风格": {"prompt": "Ask style, vibrant colors, dynamic composition, anime illustration, detailed character design, expressive poses, high contrast", "category": "Pixiv画师", "description": "Ask画师风格，鲜艳色彩、动感构图、高对比度插画"},
        "KE-TA风格": {"prompt": "KE-TA style, soft atmospheric lighting, dreamy backgrounds, pastel color palette, delicate brushwork, ethereal mood", "category": "Pixiv画师", "description": "KE-TA画师风格，柔光氛围、梦幻背景、粉彩色调"},
        "hiten风格": {"prompt": "hiten style, vibrant anime art, clean rendering, expressive characters, detailed backgrounds, polished illustration", "category": "Pixiv画师", "description": "hiten画师风格，鲜明动漫、干净渲染、细节背景"},
        "Rella风格": {"prompt": "Rella style, cute anime characters, soft shading, pastel tones, detailed costumes, kawaii aesthetic, expressive eyes", "category": "Pixiv画师", "description": "Rella画师风格，萌系角色、柔和渲染、精致服装"},
        "RedJuice风格": {"prompt": "RedJuice style, intricate mechanical details, sci-fi anime, cyberpunk aesthetic, precise lineart, futuristic design, Guilty Crown art", "category": "Pixiv画师", "description": "RedJuice画师风格，精密机械细节、科幻动漫，《罪恶王冠》原画"},
        "Tiv风格": {"prompt": "Tiv style, soft moe aesthetic, cute characters, gentle coloring, detailed clothing, light novel illustration style, warm atmosphere", "category": "Pixiv画师", "description": "Tiv画师风格，柔萌美学、轻小说插画风格"},
        "深崎暮人风格": {"prompt": "Misaki Kurehito style, realistic anime hybrid, detailed skin rendering, sharp features, mature aesthetic, Saekano art style", "category": "Pixiv画师", "description": "深崎暮人风格，写实与动漫融合、精细皮肤渲染，《不起眼女主角培育法》"},
        "望月けい风格": {"prompt": "Mochizuki Kei style, soft coloring, gentle atmosphere, delicate features, moe illustration, pastel palette, light novel aesthetic", "category": "Pixiv画师", "description": "望月けい风格，柔和上色、温柔氛围、轻小说美学"},
        # ======== Niji Journey 风格 ========
        "Niji-Cute": {"prompt": "Niji Journey style, cute aesthetic, pastel colors, soft features, kawaii, sweet expression, gentle mood", "category": "Niji参数", "description": "Niji Journey可爱模式，粉嫩色调、萌系角色、温柔氛围"},
        "Niji-Expressive": {"prompt": "Niji Journey style, expressive, dynamic poses, bold colors, strong contrast, dramatic composition", "category": "Niji参数", "description": "Niji Journey表现力模式，动感姿势、强烈色彩对比、戏剧性构图"},
        "Niji-Scenic": {"prompt": "Niji Journey style, scenic, detailed backgrounds, atmospheric environment, landscape focus, wide composition", "category": "Niji参数", "description": "Niji Journey风景模式，精细背景、环境氛围、宽幅构图"},
        "Niji-Original": {"prompt": "Niji Journey style, balanced anime style, clean rendering, vibrant colors, detailed characters", "category": "Niji参数", "description": "Niji Journey默认模式，平衡动漫风格、干净渲染"},
        # ======== Midjourney 风格 ========
        "MJ-Raw": {"prompt": "Midjourney raw style, photorealistic, documentary photography, natural lighting, unfiltered", "category": "MJ参数", "description": "MJ Raw模式，最小化艺术处理、接近照片写实"},
        "MJ-HighStyle": {"prompt": "Midjourney stylized, highly artistic, stylized rendering, creative composition, artistic freedom", "category": "MJ参数", "description": "MJ高风格化，高度艺术化、创意构图"},
        # ======== 摄影类 ========
        "写实照片": {"prompt": "photorealistic, highly detailed, professional photography, natural lighting, 8K resolution, RAW photo", "category": "摄影", "description": "写实摄影风格，8K分辨率、专业相机质感"},
        "电影摄影": {"prompt": "cinematic photography, anamorphic lens, 35mm film, color grading, dramatic lighting, film grain", "category": "摄影", "description": "电影摄影风格，变形宽银幕镜头、胶片质感、调色"},
        "胶片摄影": {"prompt": "film photography, vintage aesthetic, Fujifilm, grainy texture, warm tones, nostalgic feel, analog camera", "category": "摄影", "description": "胶片摄影风格，复古色调、颗粒质感、富士胶片美学"},
        "人像摄影": {"prompt": "portrait photography, professional lighting, shallow depth of field, bokeh, studio setup, Canon 85mm f/1.2", "category": "摄影", "description": "人像摄影风格，专业灯光、浅景深虚化、85mm人像镜头"},
        # ======== 艺术绘画 ========
        "油画": {"prompt": "oil painting, textured brushstrokes, classical art style, rich colors, visible texture, canvas grain", "category": "艺术绘画", "description": "油画风格，厚涂笔触、丰富色彩、可见画布纹理"},
        "水彩画": {"prompt": "watercolor painting, soft edges, translucent layers, delicate brushwork, dreamy atmosphere, wet-on-wet technique", "category": "艺术绘画", "description": "水彩画风格，柔和边缘、透明层叠、梦幻氛围"},
        "素描": {"prompt": "pencil sketch, graphite drawing, fine lines, shading, cross-hatching, hand drawn, traditional sketching", "category": "艺术绘画", "description": "铅笔素描风格，石墨线条、阴影渲染、传统手绘"},
        "中国画": {"prompt": "Chinese traditional painting, ink wash, guohua style, elegant brushwork, East Asian aesthetic, mountain and water, bamboo ink", "category": "艺术绘画", "description": "中国传统水墨画，山水意境、竹墨笔法"},
        "印象派": {"prompt": "Impressionism, Claude Monet style, visible brushstrokes, emphasis on light and color, outdoor scenes", "category": "艺术绘画", "description": "印象派风格，莫奈美学、可见笔触、光色强调"},
        "超现实主义": {"prompt": "surrealism, Salvador Dalí inspired, dreamlike, impossible geometry, mind-bending, subconscious imagery", "category": "艺术绘画", "description": "超现实主义风格，达利美学、梦幻扭曲、不可能几何"},
        "哥特风格": {"prompt": "gothic art, dark atmosphere, ornate details, medieval aesthetic, mysterious shadows, Gothic cathedral style", "category": "艺术绘画", "description": "哥特艺术风格，阴暗氛围、华丽细节、中世纪美学"},
        "洛可可风格": {"prompt": "Rococo, Jean-Honoré Fragonard style, ornate decoration, pastel colors, elegant, 18th century French, romantic scenes", "category": "艺术绘画", "description": "洛可可风格，华丽装饰、粉彩色调、18世纪法式浪漫"},
        "装饰艺术": {"prompt": "Art Deco, geometric patterns, luxurious materials, 1920s elegance, gold accents, symmetrical design, The Great Gatsby aesthetic", "category": "艺术绘画", "description": "装饰艺术风格，几何图案、奢华材质、《了不起的盖茨比》美学"},
        # ======== 现代设计 ========
        "极简主义": {"prompt": "minimalist, clean composition, simple shapes, negative space, modern design", "category": "现代设计", "description": "极简设计风格，简洁构图、留白美学"},
        "赛博朋克": {"prompt": "cyberpunk, neon lights, futuristic city, high tech low life, blade runner aesthetic, holographic displays, rainy night city", "category": "现代设计", "description": "赛博朋克风格，霓虹灯光、未来都市、《银翼杀手》美学"},
        "蒸汽朋克": {"prompt": "steampunk, brass and copper, gears and clockwork, Victorian era, industrial aesthetic, mechanical devices, Jules Verne inspired", "category": "现代设计", "description": "蒸汽朋克风格，黄铜齿轮、维多利亚工业美学"},
        "波普艺术": {"prompt": "pop art, Andy Warhol style, bold colors, comic book aesthetic, graphic design, vibrant patterns", "category": "现代设计", "description": "波普艺术风格，沃霍尔美学、大胆色彩、大众文化图像"},
        "低多边形": {"prompt": "low-poly, geometric shapes, faceted surfaces, clean polygons, abstract geometric art", "category": "现代设计", "description": "低多边形风格，几何面片、简约3D、抽象几何"},
        # ======== 3D 渲染 ========
        "3D写实渲染": {"prompt": "3D render, Octane Render, Unreal Engine 5, high poly, PBR materials, ray tracing, photorealistic CGI, studio lighting", "category": "3D渲染", "description": "3D写实渲染，UE5引擎、光线追踪、PBR材质"},
        "3D风格化": {"prompt": "stylized 3D, Pixar aesthetic, Disney style, smooth shading, vibrant colors, cartoon 3D, appealing character design", "category": "3D渲染", "description": "风格化3D，皮克斯迪士尼美学、平滑渲染"},
        "Blender渲染": {"prompt": "Blender render, Cycles engine, 3D modeling, procedural materials, volumetric lighting, procedural textures", "category": "3D渲染", "description": "Blender Cycles渲染，程序化材质、体积光"},
        # ======== 插画风格 ========
        "像素艺术": {"prompt": "pixel art, 8-bit style, retro game aesthetic, limited color palette, pixelated, nostalgic gaming, SNES era", "category": "插画风格", "description": "像素艺术风格，8位复古游戏、限制色彩"},
        "日系插画": {"prompt": "Japanese illustration, cel shading, vibrant colors, detailed lineart, Pixiv style", "category": "插画风格", "description": "日系插画风格，平涂上色、赛璐璐渲染"},
        "韩漫风格": {"prompt": "Korean manhwa, webtoon aesthetic, clean lines, soft coloring, detailed character art", "category": "插画风格", "description": "韩国条漫风格，网漫美学、柔和上色"},
        "美漫风格": {"prompt": "American comic, Marvel DC style, bold lines, dynamic poses, vibrant colors, graphic novel, superhero aesthetic", "category": "插画风格", "description": "美式漫画风格，漫威DC美学、粗犷线条"},
        "儿童插画": {"prompt": "children's book illustration, cute characters, soft colors, whimsical, friendly and warm, storybook art", "category": "插画风格", "description": "儿童绘本插画，可爱角色、温馨柔和"},
        "扁平插画": {"prompt": "flat illustration, vector art, clean shapes, no shading, bold colors, modern graphic design, minimalist", "category": "插画风格", "description": "扁平插画风格，矢量图形、无阴影、现代设计"},
        # ======== 画法技法 ========
        "厚涂": {"prompt": "thick painting, heavy brushwork, textured strokes, visible brushstrokes, painterly style", "category": "画法技法", "description": "厚涂技法，厚重笔触、可见纹理、数字绘画"},
        "薄涂": {"prompt": "glazing technique, thin layers, smooth blending, translucent colors, refined finish, delicate application", "category": "画法技法", "description": "薄涂技法，透明层叠、平滑过渡"},
        "半厚涂": {"prompt": "semi-realistic painting, moderate texture, visible brushwork with smooth areas, balanced painterly, digital painting", "category": "画法技法", "description": "半厚涂技法，适度纹理、数字绘画"},
        "细腻画法": {"prompt": "refined painting, smooth blending, fine details, delicate brushwork, polished finish, high precision, studio quality", "category": "画法技法", "description": "细腻画法，精细细节、平滑过渡、工作室品质"},
        "干刷技法": {"prompt": "dry brush technique, scratchy texture, rough edges, expressive strokes, weathered appearance, textured marks", "category": "画法技法", "description": "干刷技法，粗糙纹理、表现性笔触"},
        # ======== 游戏设计 ========
        "游戏原画": {"prompt": "game concept art, Blizzard Riot Games style, detailed design, stylized realism, professional game industry", "category": "游戏设计", "description": "游戏原画风格，暴雪拳头美学、风格化写实"},
        "概念设计": {"prompt": "concept art, rough sketch style, exploratory design, mood-focused, quick visualization, industry standard", "category": "游戏设计", "description": "概念设计风格，草图探索、氛围导向"},
        "角色设计": {"prompt": "character design sheet, multiple angles, turnaround reference, clean lineart", "category": "游戏设计", "description": "角色设计，多角度展示、设计稿"},
        "场景设计": {"prompt": "environment design, game background, detailed scenery, atmospheric perspective, concept environment", "category": "游戏设计", "description": "场景设计，游戏背景、大气透视"},
        # ======== 氛围风格 ========
        "幻想风格": {"prompt": "fantasy art, magical, ethereal, dreamy atmosphere, fantasy world, mystical elements, enchanted landscape", "category": "氛围风格", "description": "幻想风格，魔法氛围、神秘元素"},
        "电影感": {"prompt": "cinematic, dramatic lighting, color graded, wide aspect ratio, film grain, movie poster aesthetic", "category": "氛围风格", "description": "电影感风格，戏剧灯光、宽银幕比例"},
        "梦幻风格": {"prompt": "dreamy style, soft focus, pastel colors, ethereal lighting, fairy tale, magical atmosphere, gentle mood", "category": "氛围风格", "description": "梦幻风格，柔焦效果、粉彩色调"},
        "恐怖风格": {"prompt": "horror aesthetic, dark shadows, eerie atmosphere, unsettling, Gothic horror, psychological horror, creepy", "category": "氛围风格", "description": "恐怖风格，阴暗压抑、哥特惊悚"},
        "童话风格": {"prompt": "fairy tale, whimsical, bright colors, storybook illustration, magical, enchanted, Disney fairy tale", "category": "氛围风格", "description": "童话风格，明亮色彩、迪士尼美学"},
        # ======== 题材风格 ========
        "科幻写实": {"prompt": "hard sci-fi, realistic technology, spacecraft, space station, scientific accuracy, NASA aesthetic", "category": "题材风格", "description": "硬科幻写实风格，太空站、NASA美学"},
        "废土风格": {"prompt": "post-apocalyptic, wasteland, ruined buildings, survival gear, Mad Max inspired, desolate environment", "category": "题材风格", "description": "废土后启示录风格，《疯狂的麦克斯》美学"},
        # ======== 现代水墨 ========
        "现代水墨": {"prompt": "modern ink wash, contemporary Chinese art, bold strokes mixed with digital coloring, trendy East Asian aesthetic, fusion style", "category": "现代水墨", "description": "现代水墨风格，传统与数字融合、当代东方美学"},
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
                category=data.get("category", "其他"),
                description=data.get("description", "")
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
