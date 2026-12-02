# SPDX-License-Identifier: AGPL-3.0-or-later
"""独立运行目录的 Windows ACL 保护：授予当前用户完全控制并设置低完整性级别。"""
from __future__ import annotations
import os
import stat
import subprocess
from pathlib import Path
from codol_rebuild.platform.win32 import current_sid


def prepare_native_log(program_directory: Path) -> None:
    """仅为当前独占槽位的原生日志设置低完整性标签，复用已有内容。"""
    if program_directory.resolve() != program_directory:
        raise ValueError('运行程序目录不可重定向')
    log_path = program_directory / '_co.tlg'
    try:
        log_file = log_path.open('xb')
    except FileExistsError:
        metadata = log_path.lstat()
        if (not stat.S_ISREG(metadata.st_mode)
                or metadata.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError('原生日志必须为普通文件')
        log_file = log_path.open('rb')
    with log_file:
        # Windows 路径 stat 不提供可靠的硬链接计数，使用打开的文件句柄。
        if os.fstat(log_file.fileno()).st_nlink != 1:
            raise ValueError('原生日志不可与其他文件共用硬链接')
        result = subprocess.run(['icacls', str(log_path), '/setintegritylevel', 'L', '/L'],
                                stdin=subprocess.DEVNULL, capture_output=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode:
            raise RuntimeError('设置原生日志完整性失败：' + (result.stdout + result.stderr).decode('mbcs', errors='replace'))


def apply_runtime_acl(stage: Path) -> None:
    """对独立 runtime 目录套用固定 ACL 规则；失败抛出 RuntimeError。"""
    # 先替换授权为当前用户完全控制，再设置低完整性级别，防止继承宽授权。
    for options in [('/grant:r', '*' + current_sid() + ':(OI)(CI)F'), ('/setintegritylevel', '(OI)(CI)L')]:
        acl = subprocess.run(['icacls', str(stage), *options], stdin=subprocess.DEVNULL,
                             capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        if acl.returncode:
            raise RuntimeError('独立运行目录ACL失败: ' + (acl.stdout + acl.stderr).decode('mbcs', errors='replace'))
