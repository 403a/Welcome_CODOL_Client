"""1649370 聊天接收：把已确认的聊天和广播交给原版消息构造与场景分派。"""
import hashlib
import struct
from datetime import datetime

CAPACITY = 65536
MESSAGE_READY = 4
# 前 20 字节与广播发送确认共用；其后按原版 0x72F090 的 cdecl 参数顺序排列。
ARGUMENTS_OFFSET = 20
RECEIVE_ARGUMENTS = struct.Struct('<QIQIIIqIIiII')
RECEIVE_MESSAGE = 0x72F090
CHAT_VIEW_READY = 0x842556F
CONTRACT = {
    RECEIVE_MESSAGE: bytes.fromhex('558bec83ec50535683ceff33db'),
    # FetchReservedChatMessageAll 置位；接收入口先查此位，再取当前电影。
    0x727E48: bytes.fromhex('c6056f55420801'),
    0x72F0AE: bytes.fromhex('381d6f5542080f84e2040000a198bb770c'),
    # 原版按 menuType 选择大厅/对局控制器，再调用 cppOnMessageReceived。
    0x72F563: bytes.fromhex('681c60dd008d7803e800100000'),
    0xDD601C: b'cppOnMessageReceived\0',
    0xB9A0F0: bytes.fromhex('8d81d8000000c3'),
}


def read_word(read, address):
    """读取已核对 ABI 的 32 位指针或整数。"""
    return struct.unpack('<I', read(address, 4))[0]


def native_sender_id(read, sender_id, local_player_id):
    """本人沿用原生玩家编号，其他玩家沿用房间成员的显示编号映射。"""
    if sender_id == local_player_id:
        identity_object = read_word(read, 0x84ABB08) or read_word(read, 0x84ABB14)
        return struct.unpack('<Q', read(identity_object + 0xF8, 8))[0] if identity_object else 0
    return int.from_bytes(hashlib.sha256(sender_id.encode('utf-8')).digest()[:8], 'little') or 1


def encode_message(message, sender_id, state, channel_id, speaker_type):
    """准备实时通知参数。时间取自服务端，目标身份沿用原版普通频道和喇叭的发送者。"""
    sent_at = datetime.fromisoformat(message['sentAt'])
    message_buffer = bytearray(ARGUMENTS_OFFSET + RECEIVE_ARGUMENTS.size)

    def append_string(text):
        if '\0' in text:
            raise ValueError('原生聊天字符串不能包含空字符')
        string_address = state + len(message_buffer)
        message_buffer.extend(text.encode('utf-8') + b'\0')
        return string_address

    name_pointer = append_string(message['senderName'])
    message_pointer = append_string(message['text'])
    time_pointer = append_string(sent_at.astimezone().strftime('%H:%M'))
    if len(message_buffer) > CAPACITY:
        raise ValueError('聊天内容超过原生发布缓冲区')
    # targetID/name、senderID/name、正文、频道、时间戳/显示时间、新消息、
    # 喇叭类型、系统消息和侦探身份。普通房间与喇叭原生调用方均传相同的两组身份。
    RECEIVE_ARGUMENTS.pack_into(message_buffer, ARGUMENTS_OFFSET, sender_id, name_pointer,
                                sender_id, name_pointer, message_pointer, channel_id,
                                int(sent_at.timestamp()), time_pointer, 1, speaker_type, 0, 0)
    struct.pack_into('<I', message_buffer, MESSAGE_READY, 1)
    return bytes(message_buffer)


def build_message_poll(entry, state):
    """聊天视图就绪才向宿主要一条消息；原版函数完成对象创建、控制器选择和释放。"""
    instructions = bytearray(b'\x9c')  # pushfd
    instructions.extend(b'\x80\x3d' + struct.pack('<I', CHAT_VIEW_READY) + b'\x00')
    instructions.extend(b'\x74\x00')
    view_not_ready = len(instructions) - 1
    poll_trap = entry + len(instructions)
    instructions.extend(b'\xcc')
    instructions.extend(b'\x83\x3d' + struct.pack('<I', state + MESSAGE_READY) + b'\x00')
    instructions.extend(b'\x74\x00')
    no_message = len(instructions) - 1
    instructions.extend(b'\xc7\x05' + struct.pack('<II', state + MESSAGE_READY, 0))
    # 保存寄存器，将连续的 15 个参数字复制到对齐的调用栈，由调用者收栈。
    instructions.extend(bytes.fromhex('60 8bec 83e4f0 83ec40 8bfc fc'))
    instructions.extend(b'\xbe' + struct.pack('<I', state + ARGUMENTS_OFFSET))
    instructions.extend(b'\xb9' + struct.pack('<I', RECEIVE_ARGUMENTS.size // 4))
    instructions.extend(bytes.fromhex('f3a5'))
    instructions.extend(b'\xe8' + struct.pack('<i', RECEIVE_MESSAGE - entry - len(instructions) - 5))
    instructions.extend(bytes.fromhex('8be5 61'))
    for branch in (view_not_ready, no_message):
        instructions[branch] = len(instructions) - branch - 1
    instructions.extend(bytes.fromhex('9d c3'))
    return bytes(instructions), poll_trap
