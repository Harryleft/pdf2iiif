# -*- coding: utf-8 -*-
"""
资源监控模块

提供系统资源监控功能。
"""

import os
from typing import Dict, Any
import logging

# 条件导入psutil模块
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

logger = logging.getLogger(__name__)


class ResourceMonitor:
    """资源监控器

    业务目标: 实时监控系统资源使用情况
    设计原则: 轻量级监控，不影响主流程性能
    """

    def __init__(self):
        """初始化资源监控器"""
        self.logger = logging.getLogger(f"{__name__}.ResourceMonitor")
        self._has_psutil = HAS_PSUTIL

    def get_memory_info(self) -> Dict[str, float]:
        """
        获取内存信息

        Returns:
            内存信息字典，包含 total, available, used, percent 等
        """
        if not self._has_psutil:
            # 使用os模块获取基本内存信息
            try:
                import shutil
                total, used, free = shutil.disk_usage(os.getcwd())
                return {
                    'total': total,
                    'used': used,
                    'free': free,
                    'percent': (used / total) * 100 if total > 0 else 0
                }
            except Exception:
                return {}

        try:
            memory = psutil.virtual_memory()
            return {
                'total': memory.total,
                'available': memory.available,
                'used': memory.used,
                'percent': memory.percent
            }
        except Exception as e:
            self.logger.error(f"获取内存信息失败: {e}")
            return {}

    def get_cpu_info(self) -> Dict[str, Any]:
        """
        获取CPU信息

        Returns:
            CPU信息字典
        """
        info = {
            'cpu_count': os.cpu_count() or 0,
        }

        if self._has_psutil:
            try:
                info['cpu_percent'] = psutil.cpu_percent(interval=0.1)
                info['cpu_freq'] = psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None
            except Exception as e:
                self.logger.error(f"获取CPU信息失败: {e}")

        return info

    def get_disk_info(self, path: str = None) -> Dict[str, float]:
        """
        获取磁盘信息

        Args:
            path: 路径（默认为当前工作目录）

        Returns:
            磁盘信息字典
        """
        if path is None:
            path = os.getcwd()

        try:
            if self._has_psutil:
                disk = psutil.disk_usage(path)
                return {
                    'total': disk.total,
                    'used': disk.used,
                    'free': disk.free,
                    'percent': disk.percent
                }
            else:
                import shutil
                total, used, free = shutil.disk_usage(path)
                return {
                    'total': total,
                    'used': used,
                    'free': free,
                    'percent': (used / total) * 100 if total > 0 else 0
                }
        except Exception as e:
            self.logger.error(f"获取磁盘信息失败: {e}")
            return {}

    def check_resources(self, min_memory_gb: float = 1.0, min_disk_gb: float = 10.0) -> Dict[str, Any]:
        """
        检查资源是否满足要求

        Args:
            min_memory_gb: 最小所需内存（GB）
            min_disk_gb: 最小所需磁盘空间（GB）

        Returns:
            检查结果字典，包含 passed 和 details
        """
        result = {
            'passed': True,
            'details': {}
        }

        # 检查内存
        memory_info = self.get_memory_info()
        available_memory_gb = memory_info.get('available', 0) / (1024**3)
        result['details']['memory'] = {
            'available_gb': available_memory_gb,
            'required_gb': min_memory_gb,
            'passed': available_memory_gb >= min_memory_gb
        }

        if available_memory_gb < min_memory_gb:
            result['passed'] = False

        # 检查磁盘
        disk_info = self.get_disk_info()
        available_disk_gb = disk_info.get('free', 0) / (1024**3)
        result['details']['disk'] = {
            'available_gb': available_disk_gb,
            'required_gb': min_disk_gb,
            'passed': available_disk_gb >= min_disk_gb
        }

        if available_disk_gb < min_disk_gb:
            result['passed'] = False

        return result

    def get_process_info(self) -> Dict[str, Any]:
        """
        获取当前进程信息

        Returns:
            进程信息字典
        """
        if not self._has_psutil:
            return {}

        try:
            process = psutil.Process()
            return {
                'pid': process.pid,
                'memory_info': process.memory_info()._asdict(),
                'cpu_percent': process.cpu_percent(),
                'num_threads': process.num_threads(),
                'num_fds': process.num_fds() if hasattr(process, 'num_fds') else None
            }
        except Exception as e:
            self.logger.error(f"获取进程信息失败: {e}")
            return {}
