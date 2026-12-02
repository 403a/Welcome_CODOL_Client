"""编译 Windows 图形宿主，装配独立程序包；游戏资源单独部署。"""
import argparse
import json
import msvcrt
import os
import re
from importlib.resources import files
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from uuid import uuid4

CLIENT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CLIENT_ROOT / 'src'))
from codol_rebuild.resources.packed_view import PACKED_READER_FILES
from codol_rebuild import version_series


def version_number(tag: str) -> tuple[int, int, int]:
    if not isinstance(tag, str) or not re.fullmatch(r'v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', tag):
        raise ValueError('发行版本号无效')
    return tuple(map(int, tag[1:].split('.')))


def compile_host(build_directory: Path) -> Path:
    build_environment = os.environ.copy()
    build_environment['PYTHONPATH'] = str(CLIENT_ROOT / 'src')
    subprocess.run([
        sys.executable, '-m', 'nuitka', '--mode=standalone', '--msvc=latest',
        '--python-flag=isolated',
        '--assume-yes-for-downloads', '--output-filename=CODOL.exe',
        '--windows-console-mode=attach',
        f'--windows-icon-from-exe={CLIENT_ROOT / "bin/v1649370/codol1649370-offline.exe"}',
        f'--output-dir={build_directory}',
        f'--report={build_directory / "compilation-report.xml"}',
        str(CLIENT_ROOT / 'tools' / 'launch_client.py'),
    ], cwd=CLIENT_ROOT, env=build_environment, check=True)
    compiled_directory = build_directory / 'launch_client.dist'
    # Capstone 通过 ctypes 动态加载此 DLL，须保留 wheel 中的相对目录。
    library_directory = compiled_directory / 'capstone/lib'
    library_directory.mkdir(parents=True, exist_ok=True)
    shutil.copy2(files('capstone').joinpath('lib', 'capstone.dll'),
                 library_directory / 'capstone.dll')
    return compiled_directory


def assemble_release(compiled_directory: Path, destination: Path) -> None:
    shutil.copytree(compiled_directory, destination)
    runtime_files = (
        'bin/match_endpoint_guard.exe', 'bin/v1649370/codol1649370-offline.exe', 'config/server.ini',
        'manifests/offline-menu-patches.json',
        *(f'bin/v1649370/packed-reader/{name}' for name in PACKED_READER_FILES),
    )
    for relative_path in runtime_files:
        source = CLIENT_ROOT / relative_path
        target = destination / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    for path in destination.rglob('*'):
        if path.suffix.lower() in {'.py', '.pyw', '.pyi', '.pyc', '.pyo'}:
            raise ValueError(f'发行目录含 Python 源文件或字节码：{path}')
    # --help 会加载编译入口，又允许完全没有游戏资源的开发机发布程序。
    subprocess.run([destination / 'CODOL.exe', '--help'], stdout=subprocess.DEVNULL,
                   cwd=destination.parent, check=True)


def publish_versioned_directory(staged_release: Path, output: Path, tag: str) -> None:
    """版本标记随整个程序目录一起发布，直接解压也能读到版本。"""
    (staged_release / 'installed-version.json').write_text(json.dumps({'version': tag}), encoding='utf-8')
    staged_release.rename(output)


def publish_local_build(staged_release: Path, output: Path, build_root: Path, series: str) -> None:
    """编译完成后串行分号，目录发布失败时恢复计数，进程退出自动释放文件锁。"""
    state_path = build_root / 'last-local-version.txt'
    pending_state = state_path.with_suffix('.tmp')
    with (build_root / 'local-version.lock').open('a+b') as version_lock:
        version_lock.seek(0)
        msvcrt.locking(version_lock.fileno(), msvcrt.LK_LOCK, 1)
        previous = state_path.read_text(encoding='ascii') if state_path.exists() else ''
        prefix = 'v' + series + '.'
        build_number = version_number(previous)[2] + 1 if previous.startswith(prefix) else 0
        tag = prefix + str(build_number)
        pending_state.write_text(tag, encoding='ascii')
        pending_state.replace(state_path)
        try:
            publish_versioned_directory(staged_release, output, tag)
        except BaseException:
            pending_state.write_text(previous, encoding='ascii')
            pending_state.replace(state_path)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='独立程序发行目录，指定尚不存在的新目录')
    parser.add_argument('--release-tag', help='正式发布流程为本提交预留的版本标签')
    options = parser.parse_args()
    build_root = CLIENT_ROOT / 'workspaces/host-build'
    build_root.mkdir(parents=True, exist_ok=True)
    if options.output is None:
        if options.release_tag is not None:
            parser.error('--release-tag 需要 --output')
        print(compile_host(build_root))
        return
    series = version_series(CLIENT_ROOT)
    if options.release_tag is not None:
        version_number(options.release_tag)
        if not options.release_tag.startswith('v' + series + '.'):
            parser.error('正式发布标签与 config/version.ini 中的系列不一致')
    output = options.output.resolve()
    if output.exists() or output.is_relative_to(CLIENT_ROOT / 'resources'):
        parser.error('请指定资源目录以外、尚不存在的发行目录')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=build_root, prefix='compile-') as build_directory:
        compiled_directory = compile_host(Path(build_directory))
        # 普通目录继承交付位置的 ACL，提权守卫与普通宿主才能交换回执。
        staging = output.parent / ('.codol-stage-' + uuid4().hex)
        staging.mkdir()
        try:
            staged_release = staging / 'release'
            assemble_release(compiled_directory, staged_release)
            if options.release_tag is None:
                publish_local_build(staged_release, output, build_root, series)
            else:
                publish_versioned_directory(staged_release, output, options.release_tag)
        finally:
            shutil.rmtree(staging)
    print(f'发行目录：{output}')


if __name__ == '__main__':
    raise SystemExit(main())
