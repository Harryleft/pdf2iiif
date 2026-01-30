# -*- coding: utf-8 -*-
"""
元数据管理器

提供统一的元数据管理功能。
"""

from typing import List, Dict, Any, Union, Optional
import re


class MetadataManager:
    """元数据管理器 - 统一管理元数据格式和验证"""

    # 默认元数据模板
    DEFAULT_METADATA = [
        {"label": "来源", "value": "韬奋纪念馆"}
    ]

    # 元数据验证规则
    VALIDATION_RULES = {
        'label': {
            'required': True,
            'min_length': 1,
            'max_length': 100,
            'pattern': r'^[a-zA-Z0-9\u4e00-\u9fa5\s\-_.,:;()]+$'
        },
        'value': {
            'required': True,
            'min_length': 1,
            'max_length': 500,
            'pattern': r'^[a-zA-Z0-9\u4e00-\u9fa5\s\-_.,:;()\/]+$'
        }
    }

    def __init__(self):
        """初始化元数据管理器"""
        self._compiled_patterns = {
            field: re.compile(rule['pattern'])
            for field, rule in self.VALIDATION_RULES.items()
        }

    def standardize_metadata(self, metadata: List[Any]) -> List[Dict[str, str]]:
        """
        将各种格式的元数据标准化为统一格式

        Args:
            metadata: 原始元数据列表

        Returns:
            标准化的元数据列表
        """
        standardized = []

        for item in metadata:
            if isinstance(item, dict):
                standardized_item = self._standardize_dict_item(item)
            elif isinstance(item, (list, tuple)) and len(item) == 2:
                standardized_item = {
                    "label": str(item[0]).strip(),
                    "value": str(item[1]).strip()
                }
            else:
                continue

            if self._is_valid_standardized_item(standardized_item):
                standardized.append(standardized_item)

        return standardized

    def _standardize_dict_item(self, item: Dict[str, Any]) -> Dict[str, str]:
        """标准化字典格式的元数据项"""
        label = item.get('label', '')
        value = item.get('value', '')

        if 'key' in item and not label:
            label = item['key']
        if 'content' in item and not value:
            value = item['content']

        return {
            "label": str(label).strip(),
            "value": str(value).strip()
        }

    def _is_valid_standardized_item(self, item: Dict[str, str]) -> bool:
        """验证标准化后的元数据项是否有效"""
        label = item.get('label', '')
        value = item.get('value', '')

        if not label or not value:
            return False

        for field, field_value in [('label', label), ('value', value)]:
            rules = self.VALIDATION_RULES.get(field, {})

            if rules.get('required', False) and not field_value:
                return False

            min_len = rules.get('min_length', 0)
            max_len = rules.get('max_length', float('inf'))
            if not (min_len <= len(field_value) <= max_len):
                return False

            pattern = self._compiled_patterns.get(field)
            if pattern and not pattern.match(field_value):
                return False

        return True

    def validate_metadata(self, metadata: List[Any]) -> Dict[str, Any]:
        """验证元数据列表"""
        result = {
            'valid': True,
            'errors': [],
            'standardized': []
        }

        try:
            standardized = self.standardize_metadata(metadata)
            result['standardized'] = standardized

            if len(standardized) != len(metadata):
                result['errors'].append("部分元数据项因格式无效被过滤")
                result['valid'] = False

        except Exception as e:
            result['valid'] = False
            result['errors'].append(f"元数据验证失败: {str(e)}")

        return result

    def get_default_metadata(self) -> List[Dict[str, str]]:
        """获取默认元数据"""
        return self.DEFAULT_METADATA.copy()

    def add_default_metadata(self, metadata: List[Any]) -> List[Dict[str, str]]:
        """添加默认元数据到现有元数据中"""
        standardized = self.standardize_metadata(metadata)
        default_meta = self.get_default_metadata()

        existing_labels = {item['label'] for item in standardized}
        for default_item in default_meta:
            if default_item['label'] not in existing_labels:
                standardized.append(default_item)

        return standardized

    def merge_metadata(self, metadata1: List[Any], metadata2: List[Any]) -> List[Dict[str, str]]:
        """合并两个元数据列表"""
        standardized1 = self.standardize_metadata(metadata1)
        standardized2 = self.standardize_metadata(metadata2)

        merged_dict = {item['label']: item['value'] for item in standardized1}
        for item in standardized2:
            merged_dict[item['label']] = item['value']

        return [{"label": label, "value": value} for label, value in merged_dict.items()]

    def export_to_tuples(self, metadata: List[Any]) -> List[tuple]:
        """将元数据导出为元组格式"""
        standardized = self.standardize_metadata(metadata)
        return [(item['label'], item['value']) for item in standardized]

    def import_from_tuples(self, tuples: List[tuple]) -> List[Dict[str, str]]:
        """从元组格式导入元数据"""
        return self.standardize_metadata(tuples)
