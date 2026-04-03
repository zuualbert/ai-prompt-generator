# -*- coding: utf-8 -*-
"""
History Store - 历史记录存储模块
自动保存生成的 prompt 历史记录，支持搜索、收藏、清理
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict


@dataclass
class HistoryItem:
    """历史记录项"""
    id: str
    input_zh: str
    output_en: str
    negative: str = ""  # Negative Prompt
    style: str = "无"
    name: str = ""  # 用户自定义名称
    timestamp: str = ""
    is_favorite: bool = False
    tags: List[str] = None  # 标签列表

    def __post_init__(self):
        if self.tags is None:
            self.tags = []

    @classmethod
    def create(cls, input_zh: str, output_en: str, negative: str = "", style: str = "无", name: str = "") -> "HistoryItem":
        """创建新的历史记录"""
        import uuid
        return cls(
            id=str(uuid.uuid4()),
            input_zh=input_zh,
            output_en=output_en,
            negative=negative or "",
            style=style,
            name=name or "",
            timestamp=datetime.now().isoformat(),
            is_favorite=False,
            tags=[]
        )


class HistoryStore:
    """历史记录存储器"""

    MAX_HISTORY = 1000  # 最大历史记录数

    def __init__(self, history_path: Optional[str] = None):
        """
        初始化历史存储器

        Args:
            history_path: 历史文件路径，默认与 main.py 同目录
        """
        if history_path is None:
            # 获取 main.py 所在目录
            import sys
            if getattr(sys, 'frozen', False):
                self.data_dir = os.path.dirname(sys.executable)
            else:
                self.data_dir = os.path.dirname(os.path.abspath(__file__))
            self.history_path = os.path.join(self.data_dir, "history.json")
        else:
            self.history_path = history_path

        self.history: List[HistoryItem] = []
        self.load()
        self._cleanup_if_needed()

    def load(self) -> None:
        """加载历史记录"""
        if not os.path.exists(self.history_path):
            self.history = []
            return

        try:
            with open(self.history_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.history = [HistoryItem(**item) for item in data]
        except (json.JSONDecodeError, KeyError, TypeError):
            # 文件损坏，从头开始
            self.history = []

    def save(self) -> None:
        """保存历史记录"""
        try:
            with open(self.history_path, "w", encoding="utf-8") as f:
                json.dump([asdict(item) for item in self.history], f, ensure_ascii=False, indent=2)
        except PermissionError:
            raise RuntimeError('保存失败：没有文件写入权限')
        except OSError as e:
            raise RuntimeError(f'保存失败：{str(e)}')

    def add(self, input_zh: str, output_en: str, negative: str = "", style: str = "无") -> HistoryItem:
        """
        添加新的历史记录

        Args:
            input_zh: 中文输入
            output_en: 英文输出 (Positive Prompt)
            negative: Negative Prompt
            style: 使用的风格

        Returns:
            新创建的历史记录项
        """
        item = HistoryItem.create(input_zh, output_en, negative, style)
        self.history.insert(0, item)  # 新记录在前
        self.save()
        return item

    def get_all(self) -> List[HistoryItem]:
        """获取所有历史记录（按时间倒序）"""
        return self.history.copy()

    def search(self, query: str) -> List[HistoryItem]:
        """
        搜索历史记录

        Args:
            query: 搜索关键词（支持中文或英文）

        Returns:
            匹配的历史记录列表
        """
        query_lower = query.lower()
        return [
            item for item in self.history
            if query_lower in item.input_zh.lower() or query_lower in item.output_en.lower()
        ]

    def get_favorites(self) -> List[HistoryItem]:
        """获取收藏的历史记录"""
        return [item for item in self.history if item.is_favorite]

    def toggle_favorite(self, item_id: str) -> Optional[HistoryItem]:
        """
        切换收藏状态

        Args:
            item_id: 历史记录 ID

        Returns:
            更新后的历史记录项，如果未找到则返回 None
        """
        for item in self.history:
            if item.id == item_id:
                item.is_favorite = not item.is_favorite
                self.save()
                return item
        return None

    def delete(self, item_id: str) -> bool:
        """
        删除历史记录

        Args:
            item_id: 历史记录 ID

        Returns:
            是否删除成功
        """
        for i, item in enumerate(self.history):
            if item.id == item_id:
                self.history.pop(i)
                self.save()
                return True
        return False

    def clear_all(self) -> int:
        """
        清空所有历史记录（但保留收藏项）

        Returns:
            删除的记录数量
        """
        deleted = len([item for item in self.history if not item.is_favorite])
        self.history = [item for item in self.history if item.is_favorite]
        self.save()
        return deleted

    def _cleanup_if_needed(self) -> None:
        """
        如果历史记录超过限制，自动清理最旧的非收藏记录
        """
        if len(self.history) <= self.MAX_HISTORY:
            return

        # 分离收藏和非收藏
        favorites = [item for item in self.history if item.is_favorite]
        non_favorites = [item for item in self.history if not item.is_favorite]

        # 保留最新的 (MAX_HISTORY - 收藏数) 条非收藏记录
        keep_count = max(0, self.MAX_HISTORY - len(favorites))
        self.history = favorites + non_favorites[:keep_count]

        # 按时间排序（新的在前）
        self.history.sort(key=lambda x: x.timestamp, reverse=True)
        self.save()

    def get_recent_days(self, days: int = 7) -> List[HistoryItem]:
        """
        获取最近 N 天的历史记录

        Args:
            days: 天数

        Returns:
            最近 N 天的历史记录列表
        """
        from datetime import timedelta
        cutoff = datetime.now() - timedelta(days=days)
        return [
            item for item in self.history
            if datetime.fromisoformat(item.timestamp) >= cutoff
        ]

    @property
    def count(self) -> int:
        """历史记录总数"""
        return len(self.history)

    def add_tag(self, item_id: str, tag: str) -> Optional[HistoryItem]:
        """
        为历史记录添加标签

        Args:
            item_id: 历史记录 ID
            tag: 标签名称

        Returns:
            更新后的历史记录项，如果未找到则返回 None
        """
        if not tag or not tag.strip():
            return None
        tag = tag.strip()
        for item in self.history:
            if item.id == item_id:
                if tag not in item.tags:
                    item.tags.append(tag)
                    self.save()
                return item
        return None

    def remove_tag(self, item_id: str, tag: str) -> Optional[HistoryItem]:
        """
        从历史记录移除标签

        Args:
            item_id: 历史记录 ID
            tag: 标签名称

        Returns:
            更新后的历史记录项，如果未找到则返回 None
        """
        for item in self.history:
            if item.id == item_id:
                if tag in item.tags:
                    item.tags.remove(tag)
                    self.save()
                return item
        return None

    def rename(self, item_id: str, name: str) -> Optional[HistoryItem]:
        """
        重命名历史记录

        Args:
            item_id: 历史记录 ID
            name: 新名称

        Returns:
            更新后的历史记录项，如果未找到则返回 None
        """
        if not name or not name.strip():
            name = ""
        else:
            name = name.strip()[:100]  # 限制名称长度

        for item in self.history:
            if item.id == item_id:
                item.name = name
                self.save()
                return item
        return None

    def get_by_tag(self, tag: str) -> List[HistoryItem]:
        """
        获取包含指定标签的历史记录

        Args:
            tag: 标签名称

        Returns:
            包含该标签的历史记录列表
        """
        return [item for item in self.history if tag in item.tags]

    def search_by_tags(self, tags: List[str]) -> List[HistoryItem]:
        """
        搜索包含任意指定标签的历史记录（OR 逻辑）

        Args:
            tags: 标签列表

        Returns:
            包含任意标签的历史记录列表
        """
        if not tags:
            return []
        return [item for item in self.history if any(tag in item.tags for tag in tags)]

    def get_all_tags(self) -> List[str]:
        """
        获取所有已使用的标签（按使用频率排序）

        Returns:
            标签列表，按使用频率降序排列
        """
        tag_counts = {}
        for item in self.history:
            for tag in item.tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        # 按使用频率降序排序
        sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)
        return [tag for tag, count in sorted_tags]
