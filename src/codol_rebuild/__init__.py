"""CODOL build 1649370 重建工具：先验证输入，再进行独立实验。"""
import configparser
import json
import re
from pathlib import Path


def version_series(directory: Path) -> str:
    """读取开发者配置的发行系列，构建号由打包入口分配。"""
    configuration = configparser.ConfigParser(interpolation=None)
    with (directory / 'config/version.ini').open(encoding='utf-8') as source:
        configuration.read_file(source)
    series = configuration.get('client', 'version', fallback='')
    if not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', series):
        raise ValueError('config/version.ini 中的 version 应为大版本.小版本')
    return series


def installed_client_version(directory: Path) -> str:
    """发行包使用装配时写入的版本，源码运行使用所配置系列的起始版本。"""
    marker = directory / 'installed-version.json'
    if '__compiled__' not in globals() and not marker.exists():
        return version_series(directory) + '.0'
    try:
        tag = json.loads(marker.read_text(encoding='utf-8'))['version']
    except (FileNotFoundError, KeyError, TypeError, ValueError):
        return ''
    return tag[1:] if isinstance(tag, str) and tag.startswith('v') else ''
