# -*- coding: utf-8 -*-
"""
Manifest字段管理器

提供统一的Manifest字段管理功能。
"""

from typing import Dict, List, Any, Optional, Union, TYPE_CHECKING
from pathlib import Path

if TYPE_CHECKING:
    from iiif_prezi3 import Manifest

from .metadata_manager import MetadataManager
from .label_generator import LabelGenerator


class ManifestFieldManager:
    """Manifest字段管理器 - 统一管理所有Manifest相关字段和常量"""

    # IIIF配置常量
    LANGUAGE = "zh"
    API_VERSION = "3.0"

    # 权限和许可
    LICENSE = "https://rightsstatements.org/vocab/CNE/1.0/"

    # 图像服务配置
    IMAGE_SERVICE_TYPE = "ImageService3"
    IMAGE_SERVICE_LEVEL = "level0"

    # 阅读行为和方向
    BEHAVIOR = ["paged"]
    VIEWING_DIRECTION = "left-to-right"

    # 缩略图配置
    THUMBNAIL_EXTRAS = [
        '/full/90,/0/default.jpg',
        '/full/200,/0/default.jpg',
        '/full/max/0/default.jpg'
    ]

    # 提供者信息
    PROVIDER = {
        "id": "https://zoutaofen.com",
        "type": "Agent",
        "label": {"zh-CN": ["韬奋纪念馆"]}
    }

    # 必需声明
    REQUIRED_STATEMENT = {
        "label": {"zh-CN": ["提供者"]},
        "value": {"zh-CN": [
            "本资源来自韬奋纪念馆，供上海图书馆开放数据竞赛研究与展示使用。"
        ]}
    }

    # 参考链接
    SEE_ALSO = [
        {
            "id": "https://www.zoutaofen.com/resource/show/101.html",
            "type": "Dataset",
            "label": {"zh-CN": ["主要刊物"]},
            "format": "text/html"
        }
    ]

    # 默认Manifest字段
    DEFAULT_MANIFEST_LABEL = "PDF转换的IIIF清单"
    DEFAULT_MANIFEST_SUMMARY = "由PDF生成的IIIF清单"

    def __init__(self):
        """初始化Manifest字段管理器"""
        self.metadata_manager = MetadataManager()
        self.label_generator = LabelGenerator()

    def create_manifest(
        self,
        manifest_id: str,
        label: Union[str, Dict[str, List[str]]],
        summary: Union[str, Dict[str, List[str]]],
        pdf_path: str,
        metadata: Optional[List[Any]] = None
    ):
        """
        创建一个完整的IIIF Manifest对象

        Args:
            manifest_id: Manifest的唯一标识符
            label: Manifest标签（字符串或语言映射字典）
            summary: Manifest摘要（字符串或语言映射字典）
            pdf_path: PDF文件路径
            metadata: 元数据列表（可选）

        Returns:
            配置完整的Manifest对象
        """
        # 延迟导入 iiif_prezi3 以避免 pydantic 版本兼容性问题
        from iiif_prezi3 import Manifest

        # 标准化标签格式
        if isinstance(label, str):
            label_dict = {self.LANGUAGE: [label]}
        else:
            label_dict = label

        # 创建Manifest基础对象
        manifest = Manifest(id=manifest_id, label=label_dict)

        # 设置基础字段
        self._set_basic_fields(manifest)

        # 添加卷/期元数据
        self._add_volume_issue_metadata(manifest, pdf_path)

        # 添加自定义元数据
        if metadata:
            standardized_metadata = self.metadata_manager.standardize_metadata(metadata)
            self._add_metadata_to_manifest(manifest, standardized_metadata)

        return manifest

    def _set_basic_fields(self, manifest: Manifest) -> None:
        """设置Manifest的基础字段"""
        manifest.license = self.LICENSE
        manifest.requiredStatement = self.REQUIRED_STATEMENT
        manifest.behavior = self.BEHAVIOR
        manifest.viewingDirection = self.VIEWING_DIRECTION
        manifest.provider = self.PROVIDER
        manifest.seeAlso = self.SEE_ALSO

    def _add_volume_issue_metadata(self, manifest: Manifest, pdf_path: str) -> None:
        """添加卷/期元数据"""
        pdf_name = Path(pdf_path).stem
        manifest.add_metadata(label="卷/期", value=pdf_name)

    def _add_metadata_to_manifest(self, manifest: Manifest, metadata: List[Dict[str, str]]) -> None:
        """向Manifest添加标准化元数据"""
        for item in metadata:
            if isinstance(item, dict) and 'label' in item and 'value' in item:
                manifest.add_metadata(label=item['label'], value=item['value'])

    def generate_batch_labels(self, collection_label: str, issue_number: str) -> Dict[str, str]:
        """
        为批处理生成标准的标签和摘要

        Args:
            collection_label: 集合标签
            issue_number: 期号

        Returns:
            包含label和summary的字典
        """
        return self.label_generator.generate_batch_labels(collection_label, issue_number)

    def generate_label_from_pdf_path(self, pdf_path: str) -> str:
        """
        从PDF路径生成标准标签

        Args:
            pdf_path: PDF文件路径

        Returns:
            生成的标签
        """
        return self.label_generator.generate_from_pdf_path(pdf_path)

    def validate_manifest_fields(self, manifest_data: Dict[str, Any]) -> List[str]:
        """
        验证Manifest字段的有效性

        Args:
            manifest_data: Manifest数据字典

        Returns:
            错误信息列表，空列表表示验证通过
        """
        errors = []

        # 验证必需字段
        required_fields = ['id', 'label']
        for field in required_fields:
            if field not in manifest_data or not manifest_data[field]:
                errors.append(f"缺少必需字段: {field}")

        # 验证URI格式
        if 'id' in manifest_data:
            if not self._is_valid_uri(manifest_data['id']):
                errors.append("Manifest ID格式无效")

        # 验证标签格式
        if 'label' in manifest_data:
            if not self._is_valid_label(manifest_data['label']):
                errors.append("Manifest标签格式无效")

        return errors

    def _is_valid_uri(self, uri: str) -> bool:
        """验证URI格式"""
        if not uri or not isinstance(uri, str):
            return False

        try:
            from urllib.parse import urlparse
            result = urlparse(uri)
            return all([result.scheme, result.netloc]) and result.scheme in ['http', 'https']
        except Exception:
            return False

    def _is_valid_label(self, label: Any) -> bool:
        """验证标签格式"""
        if isinstance(label, str):
            return bool(label.strip())
        elif isinstance(label, dict):
            return any(isinstance(v, list) and v for v in label.values())
        return False

    def get_field_info(self) -> Dict[str, Any]:
        """
        获取所有字段信息，用于UI显示和配置

        Returns:
            字段信息字典
        """
        return {
            'language': self.LANGUAGE,
            'api_version': self.API_VERSION,
            'license': self.LICENSE,
            'image_service_type': self.IMAGE_SERVICE_TYPE,
            'image_service_level': self.IMAGE_SERVICE_LEVEL,
            'behavior': self.BEHAVIOR,
            'viewing_direction': self.VIEWING_DIRECTION,
            'provider': self.PROVIDER,
            'required_statement': self.REQUIRED_STATEMENT,
            'see_also': self.SEE_ALSO,
            'default_manifest_label': self.DEFAULT_MANIFEST_LABEL,
            'default_manifest_summary': self.DEFAULT_MANIFEST_SUMMARY
        }

    @staticmethod
    def get_constants_for_config() -> Dict[str, Any]:
        """
        获取用于配置类的常量

        Returns:
            配置常量字典
        """
        return {
            'DEFAULT_MANIFEST_LABEL': ManifestFieldManager.DEFAULT_MANIFEST_LABEL,
            'DEFAULT_MANIFEST_SUMMARY': ManifestFieldManager.DEFAULT_MANIFEST_SUMMARY,
            'LICENSE': ManifestFieldManager.LICENSE,
            'BEHAVIOR': ManifestFieldManager.BEHAVIOR,
            'VIEWING_DIRECTION': ManifestFieldManager.VIEWING_DIRECTION,
            'PROVIDER': ManifestFieldManager.PROVIDER,
            'REQUIRED_STATEMENT': ManifestFieldManager.REQUIRED_STATEMENT,
            'SEE_ALSO': ManifestFieldManager.SEE_ALSO,
            'LANGUAGE': ManifestFieldManager.LANGUAGE,
            'IMAGE_SERVICE_TYPE': ManifestFieldManager.IMAGE_SERVICE_TYPE,
            'IMAGE_SERVICE_LEVEL': ManifestFieldManager.IMAGE_SERVICE_LEVEL,
            'THUMBNAIL_EXTRAS': ManifestFieldManager.THUMBNAIL_EXTRAS
        }
