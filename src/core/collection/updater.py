# -*- coding: utf-8 -*-
"""
集合更新模块

提供线程安全的IIIF Collection更新功能。
"""

import json
import threading
from pathlib import Path
from typing import Dict, Any, Optional, TYPE_CHECKING
import logging

if TYPE_CHECKING:
    from iiif_prezi3 import Collection, Manifest

from ..config import PathConfig
from .manager import CollectionManager
from ...infrastructure.i18n.pinyin import to_pinyin

logger = logging.getLogger(__name__)


# 全局锁，用于保护集合更新操作
_collection_locks: Dict[str, threading.Lock] = {}
_collection_locks_lock = threading.Lock()


# 条件导入fcntl模块（仅在Unix系统上可用）
try:
    import fcntl
    HAS_FCNTL = True
except ImportError:
    HAS_FCNTL = False


class CollectionUpdater:
    """集合更新器

    业务目标: 提供线程安全的Collection更新功能
    设计原则: 使用文件锁和线程锁确保并发安全
    """

    def __init__(self):
        """初始化集合更新器"""
        self.manager = CollectionManager()
        self.logger = logging.getLogger(f"{__name__}.CollectionUpdater")

    def update_newspaper_collection(
        self,
        collection_path: Path,
        collection_label: str,
        manifest_info: Dict[str, str],
        base_uri: str
    ) -> bool:
        """
        更新报纸的顶层Collection，添加新的Manifest

        Args:
            collection_path: Collection文件路径
            collection_label: Collection标签
            manifest_info: Manifest信息字典
            base_uri: 基础URI

        Returns:
            是否成功
        """
        collection_slug = to_pinyin(collection_label)
        collection_id = f"{base_uri}/{PathConfig.MANIFEST_DIR_NAME}/{collection_slug}/{PathConfig.COLLECTION_FILENAME}"

        from iiif_prezi3 import Manifest
        label_value = manifest_info.get("label", "")
        manifest_ref = Manifest(id=manifest_info["id"], label=label_value)

        return self._update_collection_with_lock(
            collection_path=collection_path,
            collection_id=collection_id,
            collection_label=collection_label,
            item_to_add=manifest_ref
        )

    def update_top_level_collection(
        self,
        output_dir: Path,
        base_uri: str,
        newspaper_label: Optional[str] = None,
        auto_discover: bool = False
    ) -> bool:
        """
        创建或更新顶级集合，指向各个报刊的子集合

        Args:
            output_dir: 输出目录路径
            base_uri: 基础URI
            newspaper_label: 报刊标签（单个报刊添加时使用，可选）
            auto_discover: 是否自动发现所有刊物

        Returns:
            是否成功
        """
        top_level_collection_file = PathConfig.get_collection_path(
            output_dir, ""  # 顶层collection在manifests根目录
        )
        top_level_collection_file = output_dir / PathConfig.IIIF_DIR_NAME / PathConfig.MANIFEST_DIR_NAME / PathConfig.COLLECTION_FILENAME
        top_level_collection_id = f"{base_uri}/{PathConfig.IIIF_DIR_NAME}/{PathConfig.MANIFEST_DIR_NAME}/{PathConfig.COLLECTION_FILENAME}"

        self.logger.info(f"更新顶级集合: {top_level_collection_file}")

        if auto_discover:
            # 自动发现模式：扫描所有刊物并重建顶级集合
            publications = self.manager.auto_discover_publications(output_dir, base_uri)

            if not publications:
                self.logger.warning("未发现任何刊物，跳过顶级集合更新")
                return False

            # 创建简化的顶层collection
            from iiif_prezi3 import Collection
            top_collection = Collection(
                id=top_level_collection_id,
                label={"zh": ["期刊刊物集合"]}
            )

            # 添加所有刊物
            for pub in publications:
                sub_collection_ref = Collection(
                    id=pub['collection_id'],
                    label={"zh": [pub['name']]}
                )
                top_collection.items.append(sub_collection_ref)

            # 保存顶级collection
            return self._save_collection_directly(top_level_collection_file, top_collection)

        else:
            # 传统模式：添加单个报刊（向后兼容）
            if not newspaper_label:
                self.logger.error("传统模式需要提供newspaper_label参数")
                return False

            newspaper_slug = to_pinyin(newspaper_label)
            newspaper_collection_id = f"{base_uri}/{PathConfig.MANIFEST_DIR_NAME}/{newspaper_slug}/{PathConfig.COLLECTION_FILENAME}"

            from iiif_prezi3 import Collection
            sub_collection_ref = Collection(id=newspaper_collection_id, label={"zh": [newspaper_label]})

            return self._update_collection_with_lock(
                collection_path=top_level_collection_file,
                collection_id=top_level_collection_id,
                collection_label="期刊刊物集合",
                item_to_add=sub_collection_ref
            )

    def _update_collection_with_lock(
        self,
        collection_path: Path,
        collection_id: str,
        collection_label: str,
        item_to_add
    ) -> bool:
        """带文件锁的线程安全集合更新"""
        lock = self._get_collection_lock(str(collection_path))

        with lock:
            temp_file = None
            try:
                # 确保目录存在
                collection_path.parent.mkdir(parents=True, exist_ok=True)

                # 读取或创建集合
                if collection_path.exists():
                    with open(collection_path, "r", encoding="utf-8") as f:
                        if HAS_FCNTL:
                            try:
                                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                            except (AttributeError, OSError):
                                pass

                        collection_data = json.load(f)
                        if 'id' not in collection_data or 'type' not in collection_data or collection_data['type'] != 'Collection':
                            self.logger.warning(f"{collection_path} 不是一个有效的Collection，将重新初始化")
                            from iiif_prezi3 import Collection
                            collection = Collection(id=collection_id, label=collection_label)
                        else:
                            from iiif_prezi3 import Collection
                            collection = Collection.parse_obj(collection_data)
                else:
                    from iiif_prezi3 import Collection
                    collection = Collection(id=collection_id, label=collection_label)

                # 检查项目是否已存在
                item_exists = any(
                    hasattr(item, 'id') and item.id == item_to_add.id
                    for item in collection.items
                )

                if not item_exists:
                    collection.add_item(item_to_add)
                    item_label = getattr(item_to_add.label, 'value', item_to_add.label)
                    coll_label = getattr(collection.label, 'value', collection.label)
                    self.logger.info(f"已将项目 '{item_label}' 添加到集合 '{coll_label}'")
                else:
                    self.logger.info(f"项目 {item_to_add.id} 已存在于集合 {collection.id} 中")

                # 排序items
                self.manager.sort_collection_items(collection)

                # 使用临时文件进行原子性写入
                temp_file = collection_path.with_suffix('.tmp')
                with open(temp_file, "w", encoding="utf-8") as f:
                    if HAS_FCNTL:
                        try:
                            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                        except (AttributeError, OSError):
                            pass
                    f.write(collection.json(indent=2))

                # 原子性替换文件
                temp_file.replace(collection_path)
                self.logger.info(f"已更新集合: {collection_path}")
                return True

            except Exception as e:
                # 清理临时文件
                if temp_file and temp_file.exists():
                    temp_file.unlink()
                self.logger.error(f"更新集合失败 {collection_id}: {e}")
                import traceback
                traceback.print_exc()
                return False

    def _save_collection_directly(
        self,
        collection_path: Path,
        collection: Any
    ) -> bool:
        """
        直接保存Collection到文件，用于重建整个集合

        Args:
            collection_path: Collection文件路径
            collection: Collection对象

        Returns:
            是否成功
        """
        temp_file = None
        try:
            collection_path.parent.mkdir(parents=True, exist_ok=True)

            temp_file = collection_path.with_suffix('.tmp')
            with open(temp_file, "w", encoding="utf-8") as f:
                if HAS_FCNTL:
                    try:
                        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                    except (AttributeError, OSError):
                        pass
                f.write(collection.json(indent=2))

            temp_file.replace(collection_path)
            self.logger.info(f"已保存集合: {collection_path}")
            return True

        except Exception as e:
            if temp_file and temp_file.exists():
                temp_file.unlink()
            self.logger.error(f"保存集合失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _get_collection_lock(self, collection_path: str) -> threading.Lock:
        """获取特定集合路径的锁"""
        with _collection_locks_lock:
            if collection_path not in _collection_locks:
                _collection_locks[collection_path] = threading.Lock()
            return _collection_locks[collection_path]
