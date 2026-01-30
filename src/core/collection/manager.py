# -*- coding: utf-8 -*-
"""
集合管理模块

提供IIIF Collection的创建和管理功能。
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional, TYPE_CHECKING
import logging

if TYPE_CHECKING:
    from iiif_prezi3 import Collection, Manifest

from ..config import PathConfig
from ...infrastructure.i18n.pinyin import to_pinyin

logger = logging.getLogger(__name__)


class CollectionManager:
    """集合管理器

    业务目标: 管理IIIF Collection的创建和更新
    设计原则: 线程安全，支持并发访问
    """

    def __init__(self):
        """初始化集合管理器"""
        self.logger = logging.getLogger(f"{__name__}.CollectionManager")

    def create_collection(
        self,
        collection_id: str,
        collection_label: str
    ):
        """
        创建一个新的IIIF Collection

        Args:
            collection_id: Collection的ID
            collection_label: Collection的标签

        Returns:
            Collection对象
        """
        from iiif_prezi3 import Collection
        return Collection(id=collection_id, label=collection_label)

    def load_collection(self, collection_path: Path) -> Optional[Any]:
        """
        从文件加载Collection

        Args:
            collection_path: Collection文件路径

        Returns:
            Collection对象，如果加载失败则返回None
        """
        from iiif_prezi3 import Collection
        try:
            with open(collection_path, "r", encoding="utf-8") as f:
                collection_data = json.load(f)

            if 'id' not in collection_data or 'type' not in collection_data or collection_data['type'] != 'Collection':
                self.logger.warning(f"{collection_path} 不是一个有效的Collection")
                return None

            return Collection.parse_obj(collection_data)

        except Exception as e:
            self.logger.error(f"加载Collection失败 {collection_path}: {e}")
            return None

    def save_collection(self, collection: Any, collection_path: Path) -> bool:
        """
        保存Collection到文件

        Args:
            collection: Collection对象
            collection_path: 保存路径

        Returns:
            是否成功
        """
        try:
            collection_path.parent.mkdir(parents=True, exist_ok=True)

            with open(collection_path, "w", encoding="utf-8") as f:
                f.write(collection.json(indent=2))

            self.logger.info(f"已保存Collection: {collection_path}")
            return True

        except Exception as e:
            self.logger.error(f"保存Collection失败 {collection_path}: {e}")
            return False

    def add_manifest_to_collection(
        self,
        collection: Any,
        manifest_id: str,
        manifest_label: str
    ) -> bool:
        """
        向Collection添加Manifest引用

        Args:
            collection: Collection对象
            manifest_id: Manifest的ID
            manifest_label: Manifest的标签

        Returns:
            是否添加成功（False表示已存在）
        """
        from iiif_prezi3 import Manifest
        # 检查是否已存在
        for item in collection.items:
            if hasattr(item, 'id') and item.id == manifest_id:
                self.logger.info(f"Manifest {manifest_id} 已存在于Collection中")
                return False

        # 添加Manifest引用
        manifest_ref = Manifest(id=manifest_id, label=manifest_label)
        collection.add_item(manifest_ref)

        self.logger.info(f"已将Manifest '{manifest_label}' 添加到Collection")
        return True

    def add_collection_to_collection(
        self,
        parent: Any,
        child_id: str,
        child_label: str
    ) -> bool:
        """
        向Collection添加子Collection

        Args:
            parent: 父Collection对象
            child_id: 子Collection的ID
            child_label: 子Collection的标签

        Returns:
            是否添加成功（False表示已存在）
        """
        from iiif_prezi3 import Collection
        # 检查是否已存在
        for item in parent.items:
            if hasattr(item, 'id') and item.id == child_id:
                self.logger.info(f"Collection {child_id} 已存在于Collection中")
                return False

        # 添加Collection引用
        child_ref = Collection(id=child_id, label=child_label)
        parent.add_item(child_ref)

        self.logger.info(f"已将Collection '{child_label}' 添加到父Collection")
        return True

    def sort_collection_items(self, collection: Any) -> None:
        """
        对Collection中的项目按卷期排序

        业务需求: 按照卷号和期号升序排列，无法解析的放末尾

        Args:
            collection: Collection对象
        """
        import re

        def _get_label_texts(lbl):
            """兼容多种标签结构"""
            if hasattr(lbl, 'value'):
                data = getattr(lbl, 'value')
            else:
                data = lbl
            if isinstance(data, dict):
                for lang in ['zh-CN', 'zh', 'en']:
                    if lang in data and isinstance(data[lang], list) and data[lang]:
                        return str(data[lang][0])
                for v in data.values():
                    if isinstance(v, list) and v:
                        return str(v[0])
            elif isinstance(data, str):
                return data
            return ""

        def _parse_vol_issue_from_label_text(text):
            """从标签文本解析卷期"""
            m = re.search(r"第\s*(\d+)\s*卷\s*第\s*(\d+)\s*期", text)
            if not m:
                return None
            try:
                return int(m.group(1)), int(m.group(2))
            except Exception:
                return None

        def _parse_vol_issue_from_id_text(id_text):
            """从ID文本解析卷期"""
            m = re.search(r"di(\d+)juandi(\d+)qi", id_text)
            if not m:
                return None
            try:
                return int(m.group(1)), int(m.group(2))
            except Exception:
                return None

        def _item_sort_key(item):
            """生成排序键"""
            item_id = getattr(item, 'id', '') or ''
            label_text = _get_label_texts(getattr(item, 'label', ''))
            vol_issue = _parse_vol_issue_from_label_text(label_text)
            if vol_issue is None:
                vol_issue = _parse_vol_issue_from_id_text(item_id)
            if vol_issue is None:
                return (float('inf'), float('inf'), item_id)
            vol, issue = vol_issue
            return (vol, issue, item_id)

        try:
            if hasattr(collection, 'items'):
                collection.items = sorted(list(collection.items), key=_item_sort_key)
        except Exception as e:
            self.logger.warning(f"排序Collection.items失败: {e}")

    def auto_discover_publications(
        self,
        output_dir: Path,
        base_uri: str
    ) -> List[Dict[str, Any]]:
        """
        自动发现输出目录中的所有刊物

        Args:
            output_dir: 输出目录路径
            base_uri: 基础URI

        Returns:
            发现的刊物列表，每个刊物包含(name, slug, collection_id)
        """
        manifests_dir = PathConfig.get_manifests_dir(output_dir)
        publications = []

        if not manifests_dir.exists():
            self.logger.warning(f"manifests目录不存在: {manifests_dir}")
            return publications

        self.logger.info(f"扫描刊物目录: {manifests_dir}")

        # 扫描manifests目录下的所有子目录
        for item in manifests_dir.iterdir():
            if item.is_dir():
                collection_file = item / PathConfig.COLLECTION_FILENAME
                if collection_file.exists():
                    try:
                        with open(collection_file, 'r', encoding='utf-8') as f:
                            collection_data = json.load(f)

                        # 提取刊物名称
                        label = collection_data.get('label', {})
                        if isinstance(label, dict):
                            publication_name = label.get('zh', [item.name])[0]
                        else:
                            publication_name = str(label) if label else item.name

                        slug = item.name
                        collection_id = f"{base_uri}/{PathConfig.IIIF_DIR_NAME}/{PathConfig.MANIFEST_DIR_NAME}/{slug}/{PathConfig.COLLECTION_FILENAME}"

                        publications.append({
                            'name': publication_name,
                            'slug': slug,
                            'collection_id': collection_id,
                            'path': collection_file
                        })

                        self.logger.info(f"发现刊物: {publication_name} ({slug})")

                    except Exception as e:
                        self.logger.error(f"读取刊物collection失败 {collection_file}: {e}")
                        continue

        self.logger.info(f"总共发现 {len(publications)} 个刊物")
        return publications
