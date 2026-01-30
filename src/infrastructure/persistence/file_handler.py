# -*- coding: utf-8 -*-
"""
文件处理模块

提供文件操作的工具函数。
"""

import shutil
from pathlib import Path
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


class FileHandler:
    """文件处理器

    业务目标: 提供常用的文件操作工具
    设计原则: 确保操作的原子性和安全性
    """

    def __init__(self):
        """初始化文件处理器"""
        self.logger = logging.getLogger(f"{__name__}.FileHandler")

    def ensure_dir(self, path: Path) -> Path:
        """
        确保目录存在，如果不存在则创建

        Args:
            path: 目录路径

        Returns:
            目录路径
        """
        path = Path(path)
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
        return path

    def atomic_write(self, file_path: Path, content: str, encoding: str = 'utf-8') -> bool:
        """
        原子性写入文件

        业务目标: 避免写入过程中发生错误导致文件损坏
        技术策略: 使用临时文件+重命名的方式确保原子性

        Args:
            file_path: 文件路径
            content: 文件内容
            encoding: 文件编码

        Returns:
            是否成功
        """
        temp_path = file_path.with_suffix('.tmp')

        try:
            # 确保父目录存在
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # 写入临时文件
            with open(temp_path, 'w', encoding=encoding) as f:
                f.write(content)

            # 原子性替换
            temp_path.replace(file_path)

            self.logger.debug(f"原子性写入成功: {file_path}")
            return True

        except Exception as e:
            self.logger.error(f"原子性写入失败 {file_path}: {e}")

            # 清理临时文件
            if temp_path.exists():
                temp_path.unlink()

            return False

    def safe_copy(self, src: Path, dst: Path) -> bool:
        """
        安全复制文件

        Args:
            src: 源文件路径
            dst: 目标文件路径

        Returns:
            是否成功
        """
        try:
            # 确保目标目录存在
            dst.parent.mkdir(parents=True, exist_ok=True)

            # 使用原子性写入方式复制
            temp_dst = dst.with_suffix('.tmp')
            shutil.copy2(src, temp_dst)
            temp_dst.replace(dst)

            self.logger.debug(f"安全复制成功: {src} -> {dst}")
            return True

        except Exception as e:
            self.logger.error(f"安全复制失败 {src} -> {dst}: {e}")
            return False

    def safe_move(self, src: Path, dst: Path) -> bool:
        """
        安全移动文件

        Args:
            src: 源文件路径
            dst: 目标文件路径

        Returns:
            是否成功
        """
        try:
            # 确保目标目录存在
            dst.parent.mkdir(parents=True, exist_ok=True)

            # 使用临时文件方式移动
            temp_dst = dst.with_suffix('.tmp')
            shutil.move(str(src), str(temp_dst))
            temp_dst.replace(dst)

            self.logger.debug(f"安全移动成功: {src} -> {dst}")
            return True

        except Exception as e:
            self.logger.error(f"安全移动失败 {src} -> {dst}: {e}")
            return False

    def read_file(self, file_path: Path, encoding: str = 'utf-8') -> Optional[str]:
        """
        读取文件内容

        Args:
            file_path: 文件路径
            encoding: 文件编码

        Returns:
            文件内容，失败时返回None
        """
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return f.read()
        except Exception as e:
            self.logger.error(f"读取文件失败 {file_path}: {e}")
            return None

    def backup_file(self, file_path: Path, backup_suffix: str = '.bak') -> bool:
        """
        备份文件

        Args:
            file_path: 文件路径
            backup_suffix: 备份文件后缀

        Returns:
            是否成功
        """
        if not file_path.exists():
            return False

        backup_path = file_path.with_suffix(file_path.suffix + backup_suffix)
        return self.safe_copy(file_path, backup_path)

    def clean_temp_files(self, directory: Path, pattern: str = '*.tmp') -> int:
        """
        清理临时文件

        Args:
            directory: 目录路径
            pattern: 文件匹配模式

        Returns:
            清理的文件数量
        """
        count = 0
        try:
            for temp_file in directory.glob(pattern):
                temp_file.unlink()
                count += 1
                self.logger.debug(f"已清理临时文件: {temp_file}")
        except Exception as e:
            self.logger.error(f"清理临时文件失败: {e}")

        return count
