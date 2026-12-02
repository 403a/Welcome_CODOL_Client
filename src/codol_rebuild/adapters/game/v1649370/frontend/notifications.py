"""固定版本原生单按钮通知：由调用方在主线程排队，前端帧负责发布。"""
from collections import deque
import struct


class NativeNotifications:
    """只拥有通知文本及发布标记，不解释房间事件或菜单命令。"""

    def __init__(self, process):
        self.process = process
        self.buffer = None
        self.pending_messages = deque()

    def install(self):
        """复用已确认的 cppShowNotification 包装入口，不修改其实现。"""
        if self.process.read(0x730920, 6) != bytes.fromhex('558bec83e4f8'):
            raise ValueError('原生通知 ABI 不匹配')
        if (self.process.read(0xDD60F0, 20) != b'cppShowNotification\0'
                or self.process.read(0x730570, 9) != bytes.fromhex('558bec83e4f883ec50')):
            raise ValueError('登录通知电影接口不匹配')
        self.buffer = self.process.allocate(4096)
        self.process.write(self.buffer, bytes(4096))
        publisher = self.process.allocate(4096)
        code = bytearray.fromhex('9c60 8bec 833d')
        code.extend(struct.pack('<I', self.buffer))
        code.extend(bytes.fromhex('00 7420 c705'))
        code.extend(struct.pack('<II', self.buffer, 0))
        code.extend(bytes.fromhex('83e4f0 b9'))
        code.extend(struct.pack('<I', self.buffer+128))
        code.append(0xe8)
        code.extend(struct.pack('<I', (0x730920-publisher-len(code)-4) & 0xffffffff))
        code.extend(bytes.fromhex('8be5 619d c3'))
        code[12] = len(code)-5-13
        self.process.write(publisher, bytes(code))
        self.process.executable(publisher, 4096)
        return publisher

    def message(self, text):
        """主线程排队一次通知；原生确认按钮沿用原有关闭行为。"""
        self.pending_messages.append(text)

    @property
    def login_error_arguments(self):
        """独立于大厅通知的三个 GFx 参数，前一字保存待显示标记。"""
        return self.buffer + 1200

    def show_login_error(self, text):
        """登录失败使用原版 FATAL 类型，原版按钮负责调用 CommonUtil.quit。"""
        arguments = bytearray(96)
        address = self.login_error_arguments
        for index, (value_type, value) in enumerate(((6, address + 96), (3, 0), (3, 3))):
            struct.pack_into('<IIIII', arguments, 32 * index, 0xffffffff, 0xffffffff, 0, value_type, value)
        encoded = text.encode('utf-8')[:2400].decode('utf-8', errors='ignore').encode('utf-8')
        self.process.write(address, bytes(arguments) + encoded + b'\0')
        self.process.write(address - 4, struct.pack('<I', 1))

    def prepare_next_message(self):
        """每个前端帧最多发布一条，避免多个完成结果覆写同一文本缓冲。"""
        if not self.pending_messages:
            return
        text = self.pending_messages.popleft()
        # 普通通知经 0x72FB20 转换：英语直接使用 UTF-8，其他语言按 CP936 解码。
        language_pointer = struct.unpack('<I', self.process.read(0x7ACE410, 4))[0]
        language_value = struct.unpack('<I', self.process.read(language_pointer+12, 4))[0]
        encoding = 'utf-8' if language_value == 0 else 'gbk'
        encoded_text = text.encode(encoding, errors='replace')[:1000].decode(encoding, errors='ignore').encode(encoding)+b'\0'
        self.process.write(self.buffer+128, encoded_text)
        self.process.write(self.buffer, struct.pack('<I', 1))
