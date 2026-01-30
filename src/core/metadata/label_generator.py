# -*- coding: utf-8 -*-
"""
标签生成器

提供统一的Manifest标签生成功能。
"""

from typing import Dict, Optional
from pathlib import Path
import re
import logging

# 设置基本日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("LabelGenerator")


class LabelGenerator:
    """标签生成器 - 标准化Manifest标签生成逻辑"""

    # 标签生成模式
    LABEL_PATTERNS = {
        'default': "{collection} - {issue}",
        'simple': "{collection}_{issue}",
        'formal': "{collection} 第{issue}期",
        'volume_issue': "第{volume}卷第{issue}期",
        'date': "{year}年{month}月{day}日",
        'special': "{special_name}"
    }

    # 正则表达式模式
    VOLUME_ISSUE_PATTERN = re.compile(r'第([0]?\d+|[一二三四五六七八九十百千万零〇]+)卷第([0]?\d+|[一二三四五六七八九十百千万零〇]+)期')
    SIMPLE_ISSUE_PATTERN = re.compile(r'(\d+)')
    ISSUE_PATTERN = re.compile(r'第([0]?\d+|[一二三四五六七八九十百千万零〇]+)期')
    ISSUE_NO_PATTERN = re.compile(r'第([0]?\d+|[一二三四五六七八九十百千万零〇]+)号')
    NEW_ISSUE_PATTERN = re.compile(r'新([0]?\d+|[一二三四五六七八九十百千万零〇]+)号')
    SPECIAL_ISSUE_PATTERN = re.compile(r'(创刊号|试刊号|特刊号|纪念号|号外)')
    DATE_PATTERN = re.compile(r'(\d{4})年(\d{1,2})月(\d{1,2})日')
    YEAR_MONTH_PATTERN = re.compile(r'(\d{4})年(\d{1,2})月')
    YEAR_PATTERN = re.compile(r'(\d{4})年')
    VOLUME_ISSUE_SEP_PATTERN = re.compile(r'(\d+)[_\-](\d+)')
    PADDED_VOLUME_ISSUE_PATTERN = re.compile(r'第0*(\d+)卷第0*(\d+)期')

    # 中文数字映射表
    CHINESE_DIGIT_MAP = {
        '零': '0', '〇': '0', '一': '1', '二': '2', '两': '2', '三': '3', '四': '4', '五': '5',
        '六': '6', '七': '7', '八': '8', '九': '9', '十': '10', '百': '100', '千': '1000', '万': '10000'
    }

    def __init__(self, pattern: str = 'default'):
        """
        初始化标签生成器

        Args:
            pattern: 标签生成模式，默认为'default'
        """
        self.pattern = pattern if pattern in self.LABEL_PATTERNS else 'default'

    def generate_batch_labels(self, collection_label: str, issue_number: str) -> Dict[str, str]:
        """
        为批处理生成标准的标签和摘要

        Args:
            collection_label: 集合标签
            issue_number: 期号

        Returns:
            包含label和summary的字典
        """
        label = self._generate_label(collection_label, issue_number)
        summary = self._generate_summary(collection_label, issue_number)

        return {
            'label': label,
            'summary': summary
        }

    def generate_from_pdf_path(self, pdf_path: str) -> str:
        """
        从PDF路径生成标准标签

        Args:
            pdf_path: PDF文件路径

        Returns:
            生成的标签
        """
        path = Path(pdf_path)

        # 从路径解析信息
        collection_label = path.parent.name if path.parent.name != path.parent.parent.name else ""
        issue_number = path.stem

        return self._generate_label(collection_label, issue_number)

    def _generate_label(self, collection_label: str, issue_number: str) -> str:
        """生成标签"""
        # 清理输入
        collection = self._clean_label(collection_label)
        issue = self._clean_label(issue_number)

        # 尝试从期号中提取卷号信息
        volume_info = self._extract_volume_info(issue)

        if volume_info and self.pattern == 'volume_issue':
            return self.LABEL_PATTERNS['volume_issue'].format(
                volume=volume_info['volume'],
                issue=volume_info['issue']
            )
        else:
            return self.LABEL_PATTERNS[self.pattern].format(
                collection=collection,
                issue=issue
            )

    def _generate_summary(self, collection_label: str, issue_number: str) -> str:
        """生成摘要"""
        # 清理输入
        collection = self._clean_label(collection_label)
        issue = self._clean_label(issue_number)

        # 摘要通常比标签更详细
        return f"{collection}的数字化版本，第{issue}期"

    def _clean_label(self, label: str) -> str:
        """清理标签文本"""
        if not label:
            return ""

        # 移除文件扩展名
        label = Path(label).stem

        # 移除特殊字符，保留中文、英文、数字和基本标点
        label = re.sub(r'[^\w\u4e00-\u9fa5\s\-_.,:;()]', '', label)

        # 清理多余的空格
        label = re.sub(r'\s+', ' ', label).strip()

        return label

    def _extract_volume_info(self, issue_text: str) -> Optional[Dict[str, str]]:
        """
        从期号文本中提取卷号信息

        Args:
            issue_text: 期号文本

        Returns:
            包含卷号和期号的字典，如果无法提取则返回None
        """
        try:
            if not issue_text or not issue_text.strip():
                return self._fallback_extraction(issue_text)

            # 尝试匹配各种模式
            patterns = [
                (self.VOLUME_ISSUE_PATTERN, 'volume_issue'),
                (self.PADDED_VOLUME_ISSUE_PATTERN, 'padded_volume_issue'),
                (self.ISSUE_PATTERN, 'issue'),
                (self.ISSUE_NO_PATTERN, 'issue_no'),
                (self.NEW_ISSUE_PATTERN, 'new_issue'),
                (self.SPECIAL_ISSUE_PATTERN, 'special'),
                (self.DATE_PATTERN, 'date'),
                (self.YEAR_MONTH_PATTERN, 'year_month'),
                (self.YEAR_PATTERN, 'year'),
                (self.VOLUME_ISSUE_SEP_PATTERN, 'sep'),
            ]

            for pattern, pattern_type in patterns:
                match = pattern.search(issue_text)
                if match:
                    return self._process_match(match, pattern_type)

            # 尝试从其他格式中提取数字
            numbers = self.SIMPLE_ISSUE_PATTERN.findall(issue_text)
            if len(numbers) >= 2:
                return {'volume': numbers[0], 'issue': numbers[1]}
            elif numbers:
                return {'volume': '1', 'issue': numbers[0]}

            return self._fallback_extraction(issue_text)

        except Exception as e:
            logger.warning(f"解析期号文本'{issue_text}'时出错: {e}")
            return self._fallback_extraction(issue_text)

    def _process_match(self, match, pattern_type: str) -> Dict[str, str]:
        """处理匹配结果"""
        if pattern_type in ['volume_issue', 'padded_volume_issue', 'sep']:
            volume = self._convert_chinese_number(match.group(1))
            issue = self._convert_chinese_number(match.group(2))
            return {'volume': volume, 'issue': issue}
        elif pattern_type in ['issue', 'issue_no', 'new_issue']:
            issue = self._convert_chinese_number(match.group(1))
            if pattern_type == 'new_issue':
                issue = f"新{issue}"
            return {'volume': '1', 'issue': issue}
        elif pattern_type == 'special':
            return {'volume': '1', 'issue': match.group(1), 'special_type': True}
        elif pattern_type == 'date':
            return {'year': match.group(1), 'month': match.group(2), 'day': match.group(3), 'date_type': True}
        elif pattern_type == 'year_month':
            return {'year': match.group(1), 'month': match.group(2), 'day': '1', 'date_type': True}
        elif pattern_type == 'year':
            return {'year': match.group(1), 'month': '1', 'day': '1', 'date_type': True}
        return {}

    def _fallback_extraction(self, text: str) -> Dict[str, str]:
        """对无规则格式进行后备提取"""
        if not text:
            return {'volume': '1', 'issue': 'unknown'}

        # 尝试简单数字分段
        segments = re.split(r'[^\d]+', text)
        digits = [seg for seg in segments if seg.isdigit()]
        if digits:
            return {'volume': '1', 'issue': digits[-1], 'fallback': True}

        # 尝试提取非空白字符
        cleaned_text = text.strip()
        if cleaned_text:
            cleaned_text = re.sub(r'\.pdf|\.jpg|\.png|\.tif+$', '', cleaned_text, flags=re.IGNORECASE)
            return {'volume': '1', 'issue': cleaned_text, 'fallback': True}

        return {'volume': '1', 'issue': 'unknown', 'fallback': True}

    def _convert_chinese_number(self, number_str: str) -> str:
        """将中文数字转换为阿拉伯数字"""
        if number_str.isdigit():
            return number_str

        # 单个中文数字
        if len(number_str) == 1 and number_str in self.CHINESE_DIGIT_MAP:
            return self.CHINESE_DIGIT_MAP[number_str]

        # 处理"十"
        if '十' in number_str:
            if number_str.startswith('十'):
                if len(number_str) == 1:
                    return '10'
                rest = self._convert_chinese_number(number_str[1:])
                return f"1{rest}"
            else:
                parts = number_str.split('十', 1)
                tens = self._convert_chinese_number(parts[0]) if parts[0] else '1'
                ones = self._convert_chinese_number(parts[1]) if parts[1] else '0'
                return f"{tens}{ones}"

        # 处理"百"、"千"、"万"
        for unit in ['百', '千', '万']:
            if unit in number_str:
                parts = number_str.split(unit, 1)
                base = self._convert_chinese_number(parts[0]) if parts[0] else '1'
                unit_value = self.CHINESE_DIGIT_MAP[unit].count('0')
                result = base + '0' * unit_value
                if parts[1]:
                    suffix = self._convert_chinese_number(parts[1])
                    suffix = suffix.zfill(unit_value)
                    result = base + suffix[-unit_value:]
                return result

        # 复杂情况：逐字转换
        result = ""
        for char in number_str:
            if char in self.CHINESE_DIGIT_MAP:
                result += self.CHINESE_DIGIT_MAP[char]
            else:
                result += char
        return result

    def validate_label(self, label: str) -> bool:
        """验证标签格式"""
        if not label or not isinstance(label, str):
            return False

        if len(label.strip()) < 2 or len(label) > 200:
            return False

        if not re.match(r'^[\w\u4e00-\u9fa5\s\-_.,:;()]+$', label):
            return False

        return True
