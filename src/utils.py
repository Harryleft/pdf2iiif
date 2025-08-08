from pathlib import Path

from pypinyin import pinyin, Style


def to_pinyin(text):
    """将文本转换为拼音字符串，用作URL slug"""
    return "".join(item[0] for item in pinyin(text, style=Style.NORMAL))


def ensure_dirs(path):
    """确保目录存在，如果不存在则创建"""
    path = Path(path)
    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)
    return path
