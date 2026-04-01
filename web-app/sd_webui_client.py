# -*- coding: utf-8 -*-
"""
SD WebUI Client - Stable Diffusion WebUI API 客户端
封装 img2img、inpaint 等 API 调用
"""

import requests
import base64
from typing import Optional, Dict, List, Tuple
from io import BytesIO
import yaml


class SDWebUIClient:
    """Stable Diffusion WebUI API 客户端"""

    def __init__(self, url: str = "http://127.0.0.1:7860", timeout: int = 60):
        self.url = url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()

    def check_connection(self) -> Tuple[bool, List[str]]:
        """
        检查 SD WebUI 连接状态

        Returns:
            (connected: bool, models: List[str])
        """
        try:
            # 获取可用模型列表
            response = self.session.get(
                f"{self.url}/sdapi/v1/sd-models",
                timeout=5
            )
            if response.status_code == 200:
                models = [m.get('title', '') for m in response.json()]
                return True, models
            return False, []
        except requests.exceptions.RequestException:
            return False, []

    def get_current_model(self) -> Optional[str]:
        """获取当前加载的模型"""
        try:
            response = self.session.get(
                f"{self.url}/sdapi/v1/options",
                timeout=5
            )
            if response.status_code == 200:
                return response.json().get('sd_model_checkpoint', None)
            return None
        except requests.exceptions.RequestException:
            return None

    def inpaint(
        self,
        image_base64: str,
        mask_base64: str,
        prompt: str,
        negative_prompt: str = "",
        steps: int = 20,
        cfg_scale: float = 7.0,
        denoising_strength: float = 0.75,
        width: int = 512,
        height: int = 512,
        seed: int = -1,
        sampler: str = "Euler a",
        model: Optional[str] = None
    ) -> Tuple[bool, str, Optional[str]]:
        """
        执行 Inpainting 修复

        Args:
            image_base64: 原图 base64 编码（不含 data:image/... 前缀）
            mask_base64: 遮罩图 base64 编码（白色区域为修复区域）
            prompt: 正向提示词
            negative_prompt: 负向提示词
            steps: 采样步数
            cfg_scale: CFG 缩放
            denoising_strength: 重绘强度（0.0-1.0，越高修改越大）
            width: 输出宽度
            height: 输出高度
            seed: 随机种子（-1 为随机）
            sampler: 采样器名称
            model: 指定模型（可选）

        Returns:
            (success: bool, message: str, result_base64: Optional[str])
        """
        try:
            # 构建请求体
            payload = {
                "init_images": [image_base64],
                "mask": mask_base64,
                "prompt": prompt,
                "negative_prompt": negative_prompt,
                "steps": steps,
                "cfg_scale": cfg_scale,
                "denoising_strength": denoising_strength,
                "width": width,
                "height": height,
                "seed": seed,
                "sampler_name": sampler,
                "inpaint_full_res": True,  # 全分辨率重绘
                "inpaint_full_res_padding": 32,
                "inpainting_fill": 1,  # 0=fill, 1=original, 2=latent noise, 3=latent nothing
                "save_images": False,
                "send_images": True,
            }

            # 如果指定了模型，切换模型
            if model:
                self._set_model(model)

            # 发送请求
            response = self.session.post(
                f"{self.url}/sdapi/v1/img2img",
                json=payload,
                timeout=self.timeout
            )

            if response.status_code != 200:
                return False, f"SD WebUI 返回错误: {response.status_code}", None

            data = response.json()

            if not data.get('images'):
                return False, "SD WebUI 未返回图片", None

            # 返回第一张图片
            result_base64 = data['images'][0]
            return True, "修复成功", result_base64

        except requests.exceptions.Timeout:
            return False, "SD WebUI 请求超时", None
        except requests.exceptions.ConnectionError:
            return False, "无法连接到 SD WebUI，请确认服务已启动", None
        except Exception as e:
            return False, f"修复失败: {str(e)}", None

    def img2img(
        self,
        image_base64: str,
        prompt: str,
        negative_prompt: str = "",
        steps: int = 20,
        cfg_scale: float = 7.0,
        denoising_strength: float = 0.5,
        seed: int = -1,
        sampler: str = "Euler a"
    ) -> Tuple[bool, str, Optional[str]]:
        """
        图生图

        Args:
            image_base64: 原图 base64 编码
            prompt: 正向提示词
            negative_prompt: 负向提示词
            steps: 采样步数
            cfg_scale: CFG 缩放
            denoising_strength: 重绘强度
            seed: 随机种子
            sampler: 采样器

        Returns:
            (success: bool, message: str, result_base64: Optional[str])
        """
        try:
            payload = {
                "init_images": [image_base64],
                "prompt": prompt,
                "negative_prompt": negative_prompt,
                "steps": steps,
                "cfg_scale": cfg_scale,
                "denoising_strength": denoising_strength,
                "seed": seed,
                "sampler_name": sampler,
                "save_images": False,
                "send_images": True,
            }

            response = self.session.post(
                f"{self.url}/sdapi/v1/img2img",
                json=payload,
                timeout=self.timeout
            )

            if response.status_code != 200:
                return False, f"SD WebUI 返回错误: {response.status_code}", None

            data = response.json()

            if not data.get('images'):
                return False, "SD WebUI 未返回图片", None

            return True, "生成成功", data['images'][0]

        except Exception as e:
            return False, f"生成失败: {str(e)}", None

    def txt2img(
        self,
        prompt: str,
        negative_prompt: str = "",
        width: int = 512,
        height: int = 512,
        steps: int = 20,
        cfg_scale: float = 7.0,
        seed: int = -1,
        sampler: str = "Euler a"
    ) -> Tuple[bool, str, Optional[str]]:
        """
        文生图

        Returns:
            (success: bool, message: str, result_base64: Optional[str])
        """
        try:
            payload = {
                "prompt": prompt,
                "negative_prompt": negative_prompt,
                "width": width,
                "height": height,
                "steps": steps,
                "cfg_scale": cfg_scale,
                "seed": seed,
                "sampler_name": sampler,
                "save_images": False,
                "send_images": True,
            }

            response = self.session.post(
                f"{self.url}/sdapi/v1/txt2img",
                json=payload,
                timeout=self.timeout
            )

            if response.status_code != 200:
                return False, f"SD WebUI 返回错误: {response.status_code}", None

            data = response.json()

            if not data.get('images'):
                return False, "SD WebUI 未返回图片", None

            return True, "生成成功", data['images'][0]

        except Exception as e:
            return False, f"生成失败: {str(e)}", None

    def _set_model(self, model_name: str) -> bool:
        """切换模型"""
        try:
            response = self.session.post(
                f"{self.url}/sdapi/v1/options",
                json={"sd_model_checkpoint": model_name},
                timeout=30
            )
            return response.status_code == 200
        except Exception:
            return False

    def get_samplers(self) -> List[Dict]:
        """获取可用采样器列表"""
        try:
            response = self.session.get(
                f"{self.url}/sdapi/v1/samplers",
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
            return []
        except Exception:
            return []


# 全局客户端实例
_client: Optional[SDWebUIClient] = None


def get_sd_client(config_path: str = None) -> SDWebUIClient:
    """
    获取 SD WebUI 客户端实例

    Args:
        config_path: 配置文件路径，用于读取 SD WebUI URL
    """
    global _client

    if _client is not None:
        return _client

    # 从配置文件读取
    url = "http://127.0.0.1:7860"
    timeout = 60

    if config_path:
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                sd_config = config.get('sd_webui', {})
                url = sd_config.get('url', url)
                timeout = sd_config.get('timeout', timeout)
        except Exception:
            pass

    _client = SDWebUIClient(url=url, timeout=timeout)
    return _client