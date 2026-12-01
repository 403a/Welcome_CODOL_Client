"""终版电影接线和基础款筛选回归。行为测试需 Redtamarin 0.4.1、ASC 1.0 和 Java。"""
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from codol_rebuild.adapters.game.v1649370 import movie_identity
from codol_rebuild.adapters.game.v1649370.frontend import ui_weapon_filter
from codol_rebuild.adapters.game.v1649370.session import ui_movie


ROOT = Path(__file__).resolve().parents[2]
WORKSPACES = ROOT / 'verification/client/workspaces'
FIXTURES = Path(__file__).parent / 'fixtures/weapon-filter'


def read_original_movie():
    """CODOL_MAIN_MOVIE 可指向提取出的 codo.gfx，也支持仓库已归档的同版本副本。"""
    relative_path = Path('research/client/ui-investigation/codo.gfx')
    configured = os.environ.get('CODOL_MAIN_MOVIE')
    candidates = [Path(configured)] if configured else [ROOT / relative_path, *WORKSPACES.glob(f'*/{relative_path.as_posix()}')]
    for candidate in candidates:
        if candidate.is_file():
            movie = candidate.read_bytes()
            if hashlib.sha256(movie).hexdigest() != ui_movie.RESOURCE_SHA256:
                raise AssertionError(f'终版原始电影指纹不匹配：{candidate}')
            return movie
    raise unittest.SkipTest('需要终版电影，可通过 CODOL_MAIN_MOVIE 指定解压后的 codo.gfx')


def read_filter_abc(movie):
    """沿真实电影标签长度前进，检查独立 DoABC 的位置、唯一性和最终帧。"""
    offset = 8 + (5 + 4 * (movie[8] >> 3) + 7) // 8 + 4
    tag_types = []
    filter_payloads = []
    while offset < len(movie):
        header, = struct.unpack_from('<H', movie, offset)
        offset += 2
        tag_type, size = divmod(header, 64)
        if size == 63:
            size, = struct.unpack_from('<I', movie, offset)
            offset += 4
        payload = movie[offset:offset + size]
        if len(payload) != size:
            raise AssertionError('标签长度溢出')
        tag_types.append(tag_type)
        prefix = b'\x01\x00\x00\x00weaponFamilyFilter\x00'
        if tag_type == 82 and payload.startswith(prefix):
            filter_payloads.append(payload[len(prefix):])
        offset += size
    if tag_types[-3:] != [82, 1, 0] or len(filter_payloads) != 1:
        raise AssertionError('筛选 ABC、ShowFrame 和 End 的登记不完整')
    return filter_payloads[0]


class WeaponFilterMovieTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = read_original_movie()
        cls.patched = ui_movie.patch_movie(cls.original)

    def test_single_filter_tag_and_resource_capacity(self):
        self.assertEqual(read_filter_abc(self.patched), ui_weapon_filter.build_filter_abc())
        self.assertEqual(struct.unpack_from('<I', self.patched, 4)[0], len(self.patched))
        self.assertLessEqual(len(movie_identity.compress_movie(self.patched)), ui_movie.COMPRESSED_SIZE)

    def test_only_three_grid_call_sites_and_stack_limits_change(self):
        with patch.object(ui_weapon_filter, 'replacements', return_value=[]):
            expected = bytearray(ui_movie.patch_movie(self.original))
        # 原版三个 UI 方法在此取 grid/参数、发出调用。明确字节范围还保护了其后的 refresh。
        for offset, maximum_stack in ((840053, 5), (3187603, 8), (3187757, 3)):
            expected[offset] = maximum_stack
        for offset, call_bytes in (
            (840081, '5d31 d0 d1 d2 d3 463104'),
            (3187722, '5dd901 d0 0202 d1 d2 d3 26 6204 6205 46d90107'),
            (3187779, '5ddc01 d0 0202 d1 46dc0102'),
        ):
            call = bytes.fromhex(call_bytes)
            expected[offset:offset + len(call)] = call
        self.assertEqual(self.patched, bytes(expected))


class WeaponFilterExecutionTests(unittest.TestCase):
    def test_shipping_abc_with_native_items_and_grouped_lists(self):
        """用替身提供显示树接口，在 AVM2 上直接运行客户端交付的 ABC。"""
        sdk = Path(os.environ.get('CODOL_AVM_SDK', WORKSPACES / 'weapon-filter-avm')).resolve()
        compiler = sdk / 'asc.jar'
        builtins = sdk / 'redtamarin.abc'
        virtual_machine = sdk / 'redshell_dd.exe'
        java = shutil.which('java')
        if not java and os.environ.get('JAVA_HOME'):
            java = shutil.which('java', path=str(Path(os.environ['JAVA_HOME']) / 'bin'))
        if not java or not all(path.is_file() for path in (compiler, builtins, virtual_machine)):
            self.skipTest('需要 Java 和 CODOL_AVM_SDK 目录中的 asc.jar、redtamarin.abc、redshell_dd.exe')

        def run(command, folder):
            result = subprocess.run(command, cwd=folder, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=45, check=False)
            self.assertEqual(result.returncode, 0, result.stdout.decode(errors='replace'))
            return result.stdout

        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            for filename in ('stubs.as', 'scenarios.as'):
                shutil.copyfile(FIXTURES / filename, folder / filename)
            compile_command = [java, '-jar', compiler, '-AS3', '-import', builtins]
            run([*compile_command, 'stubs.as'], folder)
            (folder / 'weapon_filter.abc').write_bytes(ui_weapon_filter.build_filter_abc())
            run([*compile_command, '-import', 'stubs.abc', '-import', 'weapon_filter.abc', 'scenarios.as'], folder)
            output = run([virtual_machine, '-Dinterp', 'stubs.abc', 'weapon_filter.abc', 'scenarios.abc'], folder)
            self.assertIn(b'weapon filter scenarios passed', output)
