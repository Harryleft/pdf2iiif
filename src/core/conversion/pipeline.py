# -*- coding: utf-8 -*-
"""
转换管道模块

提供转换流程的管道化处理。
"""

from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
import logging

logger = logging.getLogger(__name__)


class ConversionPipeline:
    """转换管道

    业务目标: 提供可配置的转换流程管道
    设计原则: 支持中间件模式，便于扩展
    """

    def __init__(self):
        """初始化转换管道"""
        self.logger = logging.getLogger(f"{__name__}.ConversionPipeline")
        self._steps: List[Callable] = []

    def add_step(self, step: Callable, name: Optional[str] = None) -> 'ConversionPipeline':
        """
        添加处理步骤

        Args:
            step: 处理函数，签名为 (context) -> context
            name: 步骤名称（可选）

        Returns:
            自身，支持链式调用
        """
        self._steps.append((step, name))
        return self

    def execute(self, initial_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行管道

        Args:
            initial_context: 初始上下文

        Returns:
            最终上下文
        """
        context = initial_context.copy()

        for step, name in self._steps:
            try:
                step_name = name or step.__name__
                self.logger.debug(f"执行步骤: {step_name}")

                # 检查是否被取消
                if context.get('_cancelled', False):
                    self.logger.info("管道已取消")
                    break

                context = step(context)

                # 检查步骤是否失败
                if not context.get('_continue', True):
                    self.logger.warning(f"步骤 {step_name} 失败，停止管道")
                    break

            except Exception as e:
                self.logger.error(f"步骤 {step_name} 执行失败: {e}")
                context['_error'] = e
                context['_continue'] = False
                break

        return context


class ConversionContext:
    """转换上下文

    业务目标: 在管道各步骤间传递数据
    设计原则: 使用字典包装，提供类型安全的访问
    """

    def __init__(self, **kwargs):
        """初始化上下文"""
        self._data = kwargs

    def get(self, key: str, default: Any = None) -> Any:
        """获取值"""
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """设置值"""
        self._data[key] = value

    def update(self, data: Dict[str, Any]) -> None:
        """更新多个值"""
        self._data.update(data)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return self._data.copy()

    @property
    def pdf_path(self) -> Optional[str]:
        """获取PDF路径"""
        return self.get('pdf_path')

    @property
    def collection_label(self) -> Optional[str]:
        """获取集合标签"""
        return self.get('collection_label')

    @property
    def issue_number(self) -> Optional[str]:
        """获取期号"""
        return self.get('issue_number')

    @property
    def images(self) -> Optional[List]:
        """获取图像列表"""
        return self.get('images')

    @property
    def manifest_info(self) -> Optional[Dict]:
        """获取清单信息"""
        return self.get('manifest_info')

    def mark_cancelled(self) -> None:
        """标记为已取消"""
        self.set('_cancelled', True)

    def mark_failed(self, error: Exception) -> None:
        """标记为失败"""
        self.set('_error', error)
        self.set('_continue', False)

    def is_continue(self) -> bool:
        """是否继续执行"""
        return self.get('_continue', True)
