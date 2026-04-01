# -*- coding: utf-8 -*-
"""
Inpaint Generator - 图片修复 Prompt 生成器
根据问题类型生成适合 inpainting 的 prompt
"""

from typing import Tuple, Optional


# 修复 Prompt 模板
INPAINT_PROMPTS = {
    "anatomy": {
        "hand": "correct hand anatomy, 5 fingers, natural hand pose, detailed fingers, realistic hands",
        "face": "correct facial features, symmetrical face, natural expression, beautiful face, detailed eyes",
        "body": "correct body proportions, natural pose, anatomically correct, proper anatomy",
        "arm": "correct arm anatomy, natural arm position, proper arm proportions",
        "leg": "correct leg anatomy, natural leg position, proper leg proportions",
        "general": "correct anatomy, anatomically correct, proper proportions, natural pose"
    },
    "background": {
        "person": "clean background, remove unwanted figures, empty background, no people",
        "object": "clean background, remove clutter, minimal background, simple background",
        "text": "clean background, no text, no watermark, smooth background",
        "general": "clean and coherent background, smooth background, simple background"
    },
    "lighting": {
        "artifact": "natural lighting, remove light artifacts, clean lighting, even illumination",
        "glare": "soft natural lighting, no harsh glare, balanced exposure, gentle shadows",
        "shadow": "natural shadows, coherent light source, realistic lighting",
        "general": "balanced lighting, coherent light source, natural shadows, soft lighting"
    },
    "artifact": {
        "watermark": "clean image, no watermark, no text overlay, pristine image",
        "noise": "clean sharp image, high quality, no noise, clear details",
        "blur": "sharp detailed image, high quality, clear focus",
        "distortion": "correct perspective, no distortion, proper geometry",
        "general": "clean high quality image, no artifacts, pristine condition"
    }
}

# 负向 Prompt
INPAINT_NEGATIVE = (
    "low quality, blurry, distorted, deformed, watermark, text, signature, "
    "bad anatomy, extra fingers, missing fingers, ugly, duplicate, "
    "morbid, mutilated, mutated hands, poorly drawn hands, poorly drawn face, "
    "mutation, out of frame, extra limbs, gross proportions, malformed limbs, "
    "missing arms, missing legs, extra arms, extra legs, fused fingers, too many fingers"
)

# 问题关键词映射
PROBLEM_KEYWORDS = {
    "anatomy": {
        "keywords": ["手指", "手", "脸", "身体", "胳膊", "腿", "finger", "hand", "face", "body", "arm", "leg", "手指多了", "多指", "畸形", "anatomy"],
        "subtypes": {
            "手指": "hand", "手": "hand", "finger": "hand", "hand": "hand", "手指多了": "hand", "多指": "hand",
            "脸": "face", "face": "face", "面部": "face",
            "身体": "body", "body": "body", "躯体": "body",
            "胳膊": "arm", "arm": "arm", "手臂": "arm",
            "腿": "leg", "leg": "leg", "腿部": "leg",
        }
    },
    "background": {
        "keywords": ["背景", "人物", "杂物", "文字", "background", "person", "object", "text", "多余的", "背景里"],
        "subtypes": {
            "人物": "person", "人": "person", "person": "person", "people": "person",
            "杂物": "object", "物体": "object", "object": "object",
            "文字": "text", "水印": "text", "text": "text", "watermark": "text",
        }
    },
    "lighting": {
        "keywords": ["光", "光线", "阴影", "曝光", "lighting", "light", "shadow", "glare", "光斑", "太亮", "太暗"],
        "subtypes": {
            "光斑": "artifact", "光点": "artifact", "artifact": "artifact",
            "曝光": "glare", "太亮": "glare", "glare": "glare",
            "阴影": "shadow", "shadow": "shadow",
        }
    },
    "artifact": {
        "keywords": ["水印", "噪点", "模糊", "变形", "watermark", "noise", "blur", "distortion", "瑕疵", "artifact"],
        "subtypes": {
            "水印": "watermark", "watermark": "watermark",
            "噪点": "noise", "noise": "noise", "颗粒": "noise",
            "模糊": "blur", "blur": "blur", "不清楚": "blur",
            "变形": "distortion", "distortion": "distortion",
        }
    }
}


def detect_problem_type(description: str) -> Tuple[str, str]:
    """
    从描述中检测问题类型

    Args:
        description: 用户描述的问题

    Returns:
        (problem_type: str, subtype: str)
        - problem_type: "anatomy" | "background" | "lighting" | "artifact"
        - subtype: 具体子类型，如 "hand", "face" 等
    """
    description_lower = description.lower()

    # 遍历问题类型
    for ptype, pdata in PROBLEM_KEYWORDS.items():
        # 检查关键词
        for keyword in pdata["keywords"]:
            if keyword in description_lower:
                # 尝试找到子类型
                subtype = "general"
                for sub_keyword, sub_value in pdata.get("subtypes", {}).items():
                    if sub_keyword in description_lower:
                        subtype = sub_value
                        break
                return ptype, subtype

    # 默认返回 general
    return "artifact", "general"


def generate_inpaint_prompt(
    problem_type: str,
    subtype: str = "general",
    description: str = "",
    style: str = ""
) -> Tuple[str, str]:
    """
    生成 Inpainting Prompt

    Args:
        problem_type: 问题类型 "anatomy" | "background" | "lighting" | "artifact"
        subtype: 子类型 "hand" | "face" | "body" 等
        description: 用户描述（可选，用于智能检测）
        style: 风格提示词（可选）

    Returns:
        (positive_prompt: str, negative_prompt: str)
    """
    # 如果有描述但没有指定类型，尝试检测
    if description and (not problem_type or problem_type == "auto"):
        problem_type, subtype = detect_problem_type(description)

    # 确保 problem_type 有效
    if problem_type not in INPAINT_PROMPTS:
        problem_type = "artifact"

    # 获取子类型的 prompt
    type_prompts = INPAINT_PROMPTS[problem_type]
    if subtype not in type_prompts:
        subtype = "general"

    positive_prompt = type_prompts[subtype]

    # 添加风格
    if style and style != "无":
        positive_prompt = f"{positive_prompt}, {style}"

    # 添加质量词
    positive_prompt = f"{positive_prompt}, high quality, detailed, best quality"

    return positive_prompt, INPAINT_NEGATIVE


def get_problem_type_options() -> dict:
    """
    获取问题类型选项（用于前端下拉菜单）

    Returns:
        {type_name: {subtypes: [subtype_names], label: "显示名称"}}
    """
    return {
        "anatomy": {
            "label": "解剖结构问题",
            "subtypes": ["hand", "face", "body", "arm", "leg", "general"],
            "subtype_labels": {
                "hand": "手/手指",
                "face": "面部",
                "body": "身体",
                "arm": "手臂",
                "leg": "腿部",
                "general": "通用修复"
            }
        },
        "background": {
            "label": "背景问题",
            "subtypes": ["person", "object", "text", "general"],
            "subtype_labels": {
                "person": "多余人物",
                "object": "多余物体",
                "text": "文字/水印",
                "general": "通用背景"
            }
        },
        "lighting": {
            "label": "光线问题",
            "subtypes": ["artifact", "glare", "shadow", "general"],
            "subtype_labels": {
                "artifact": "光斑/光点",
                "glare": "过曝/反光",
                "shadow": "阴影问题",
                "general": "通用光线"
            }
        },
        "artifact": {
            "label": "瑕疵问题",
            "subtypes": ["watermark", "noise", "blur", "distortion", "general"],
            "subtype_labels": {
                "watermark": "水印",
                "noise": "噪点",
                "blur": "模糊",
                "distortion": "变形",
                "general": "通用瑕疵"
            }
        }
    }