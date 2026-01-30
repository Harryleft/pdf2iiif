# -*- coding: utf-8 -*-
"""
共享工具模块

提供通用的工具函数。
"""

import shutil
from pathlib import Path
from typing import List


def ensure_dirs(path) -> Path:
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


def copy_images_for_batch(images: List[Path], image_dir: Path) -> bool:
    """
    批处理模式：直接复制图片文件

    Args:
        images: 图像路径列表
        image_dir: 目标目录

    Returns:
        是否成功
    """
    image_dir = Path(image_dir)
    image_dir.mkdir(parents=True, exist_ok=True)

    try:
        for image_path in images:
            print(f"复制图片 {image_path.name}...")
            target_path = image_dir / image_path.name
            shutil.copy2(image_path, target_path)

            if target_path.exists() and target_path.stat().st_size > 0:
                print(f"  - 成功复制: {image_path.name}")
            else:
                print(f"  - 复制失败: {image_path.name}")
                return False

        print(f"批处理模式完成，共复制 {len(images)} 个图片文件")
        return True

    except Exception as e:
        print(f"复制图片时出错: {e}")
        return False
