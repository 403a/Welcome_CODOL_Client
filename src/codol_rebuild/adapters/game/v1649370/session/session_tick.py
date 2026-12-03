"""1649370 帧调度：大厅业务，以及大厅和对局共用的实时消息交付。"""
import struct
from codol_rebuild.adapters.game.v1649370.rooms.room import READY_RECEIVE_ONLY, SETTINGS_READY_OFFSET
from codol_rebuild.adapters.game.v1649370.native_state import (
    POLL, ACTION, ROOM, SESSION, LEAVE_ARG, UNDEFINED, MESSAGE,
)


# 两种菜单分别由 0x5EE944 和 0x5EEA12 调用同一个电影更新函数。电影非空且
# root.cppUpdate 返回后才到此 CALL；原函数 0xBEC840 无参数，仍在每帧调用一次。
MOVIE_FRAME_CALL = 0x5EC81A
MOVIE_FRAME_TARGET = 0xBEC840
MOVIE_FRAME_ORIGINAL = bytes.fromhex('e821006000')


def build_message_tick(entry, frame_counter, profile_ready, message_polls, fatal_arguments=None):
    """在共用 UI 帧消费宿主已发布的消息。"""
    instructions = bytearray.fromhex('9c 60 8bec')  # 保存标志与通用寄存器，EBP 记录原栈。
    instructions.extend(b'\x83\x3d' + struct.pack('<I', profile_ready) + b'\x01\x75\x00')
    skip_unready = len(instructions) - 1
    instructions.extend(b'\xff\x05' + struct.pack('<I', frame_counter))
    instructions.extend(b'\x83\x3d' + struct.pack('<I', frame_counter) + b'\x06\x72\x00')
    skip_between_polls = len(instructions) - 1
    instructions.extend(b'\xc7\x05' + struct.pack('<II', frame_counter, 0))
    instructions.extend(bytes.fromhex('83e4f0'))  # 保持子调用所需的栈对齐。
    if fatal_arguments is not None:
        # 沿用原生通知包装器对大厅和战斗控制器的选择及战斗界面准备顺序。
        def call_native(target):
            instructions.append(0xE8)
            instructions.extend(struct.pack('<i', target - entry - len(instructions) - 4))

        def skip_if(opcode):
            instructions.extend((opcode, 0))
            return len(instructions) - 1

        def resolve(branch):
            instructions[branch] = len(instructions) - branch - 1

        instructions.extend(b'\x83\x3d' + struct.pack('<I', fatal_arguments - 4) + b'\x01')
        no_fatal_message = skip_if(0x75)
        call_native(0x5EE820)  # 当前电影，1 为大厅，2 为战斗。
        instructions.extend(bytes.fromhex('bf12000000 83f801'))
        lobby_movie = skip_if(0x74)
        instructions.extend(bytes.fromhex('83f802'))
        movie_unavailable = skip_if(0x75)
        call_native(0x53EC50)
        instructions.extend(bytes.fromhex('50 6a00'))
        call_native(0x5F09E0)
        instructions.extend(bytes.fromhex('83c408 bf13000000'))
        resolve(lobby_movie)
        instructions.extend(b'\x6a\x03\x68' + struct.pack('<I', fatal_arguments))
        instructions.extend(b'\x6a\x00\x68' + struct.pack('<I', 0xDD60F0))
        call_native(0x730570)
        instructions.extend(bytes.fromhex('83c410 84c0'))
        controller_unavailable = skip_if(0x74)
        instructions.extend(b'\xc7\x05' + struct.pack('<II', fatal_arguments - 4, 0))
        for branch in (no_fatal_message, movie_unavailable, controller_unavailable):
            resolve(branch)
    for poll_address in message_polls:
        instructions.append(0xE8)
        instructions.extend(struct.pack('<I', (poll_address - entry - len(instructions) - 4) & 0xffffffff))
    for displacement in (skip_unready, skip_between_polls):
        instructions[displacement] = len(instructions) - displacement - 1
    instructions.extend(bytes.fromhex('8be5 61 9d e9'))
    instructions.extend(struct.pack('<I', (MOVIE_FRAME_TARGET - entry - len(instructions) - 4) & 0xffffffff))
    return bytes(instructions)


def build_tick(entry, state, ready, preview_entry, room_entries, list_publish=None, name_poll=None, broadcast_completion_poll=None, inventory_polls=(), login_error_arguments=None):
    """包装既有前端帧；网络等待时立即返回，仅就绪结果进入原生回调。"""
    code, labels, refs, traps = bytearray(), {}, [], {}
    def emit(value): code.extend(bytes.fromhex(value))
    def word(value): code.extend(struct.pack('<I', value))
    def label(name): labels[name] = len(code)
    def branch(op, name):
        emit(op); refs.append((len(code), name)); word(0)
    def call(address):
        emit('e8'); word((address-entry-len(code)-4) & 0xffffffff)
    def trap(name):
        emit('8be5'); traps[entry+len(code)] = name; emit('cc')
    emit('8d6424f4'); call(preview_entry); emit('8d64240c 9c60 8bec')
    emit('833d'); word(ready); emit('01')
    if login_error_arguments is not None:
        # 登录主电影的 cppShowNotification(msg, priority, type)，FATAL 类型沿用原版退出按钮。
        branch('0f84', 'profile_ready')
        emit('833d'); word(login_error_arguments - 4); emit('01'); branch('0f85', 'return')
        emit('c705'); word(login_error_arguments - 4); word(0)
        emit('83e4f0 6a03 68'); word(login_error_arguments); emit('6a00 68'); word(0xDD60F0)
        emit('bf'); word(18); call(0x730570); emit('8be5')
        branch('e9', 'return')
        label('profile_ready')
    else:
        branch('0f85', 'done')
    # 按前端帧节流，避免每帧跨进程暂停。开始请求时重置计数。
    emit('ff05'); word(state+36)
    emit('833d'); word(state+36); emit('06'); branch('0f82', 'done')
    emit('c705'); word(state+36); word(0)
    trap('session_poll')
    for inventory_poll in inventory_polls:
        if inventory_poll is not None:
            emit('83e4f0'); call(inventory_poll); emit('8be5')
    if broadcast_completion_poll is not None:
        emit('83e4f0'); call(broadcast_completion_poll); emit('8be5')
    if name_poll is not None:
        emit('83e4f0'); call(name_poll); emit('8be5')
    if 'settings_apply' in room_entries:
        trap('realtime')
        if 'notifications' in room_entries:
            emit('83e4f0'); call(room_entries['notifications']); emit('8be5')
        if 'members_apply' in room_entries:
            emit('a1'); word(state+52); emit('85c0')
            branch('0f84', 'members_done')
            emit('c705'); word(state+52); word(0)
            if 'ready_receive' in room_entries:
                emit('83f8'); code.append(READY_RECEIVE_ONLY)
                branch('0f84', 'receive_ready')
            emit('83e4f0'); call(room_entries['members_apply']); emit('8be5')
            if 'ready_receive' in room_entries:
                label('receive_ready')
                emit('83e4f0'); call(room_entries['ready_receive']); emit('8be5')
            trap('members_applied')
            label('members_done')
        if 'local_ready_notification' in room_entries:
            emit('833d'); word(state+56); emit('00')
            branch('0f84', 'ready_done')
            emit('c705'); word(state+56); word(0)
            emit('83e4f0'); call(room_entries['local_ready_notification']); emit('8be5')
            label('ready_done')
        emit('833d'); word(state+SETTINGS_READY_OFFSET); emit('00')
        branch('0f84', 'poll_command')
        emit('c705'); word(state+SETTINGS_READY_OFFSET); word(0)
        emit('83e4f0'); call(room_entries['settings_apply']); emit('8be5')
        trap('settings_applied')
        label('poll_command')
    emit('833d'); word(state+POLL); emit('00'); branch('0f84', 'done')
    trap('poll')
    if list_publish is not None:
        emit('83e4f0'); call(list_publish); emit('8be5')
    emit('a1'); word(state+ACTION)
    actions = [(1, 'created'), (2, 'create_failed'), (3, 'left'), (4, 'leave_failed'),
               (7, 'departed')]
    if 'join_complete' in room_entries:
        actions += [(5, 'joined'), (6, 'join_failed')]
    for value, target in actions:
        emit('83f8'+f'{value:02x}'); branch('0f84', target)
    branch('e9', 'done')
    if 'join_complete' in room_entries:
        label('joined')
        emit('83e4f0'); call(room_entries['join_complete'])
        branch('e9', 'completed')
        label('join_failed')
        emit('83e4f0'); call(room_entries['join_failed'])
        branch('e9', 'completed')
    label('created')
    emit('8b1d'); word(state+ROOM); emit('8b3d'); word(state+SESSION)
    emit('83e4f0'); call(room_entries['create_complete'])
    branch('e9', 'completed')
    label('create_failed')
    emit('83e4f0 83ec08 6a00 ff35'); word(state+SESSION); call(0x633FE0)
    branch('e9', 'completed')
    label('left')
    emit('83e4f0 83ec0c ff35'); word(state+LEAVE_ARG); call(room_entries['leave_complete'])
    emit('83c404 83ec0c 6a00 b9'); word(0xE69CB0); call(0x7CB7A0)
    branch('e9', 'completed')
    label('departed')
    # 被动离房没有等待中的任务；原生 listener+0x4C 已投递成功通知，不能重复投递。
    emit('83e4f0 83ec0c 6a00'); call(room_entries['leave_complete'])
    branch('e9', 'completed')
    label('leave_failed')
    # 仅完成离房任务的失败响应，不能调用会清空界面的成功通知。
    emit('83e4f0 68'); word(state+UNDEFINED)
    emit('68'); word(state+MESSAGE); emit('6a00 6a64'); call(0x730280)
    label('completed'); trap('completed')
    label('done')
    if 'match_evaluate' in room_entries:
        emit('833d'); word(ready); emit('01'); branch('0f85', 'return')
        if 'return_sync_flag' in room_entries:
            # 只暂停适配层补调的周期判断，直到返房名单的原生接收流程结束。
            emit('833d'); word(room_entries['return_sync_flag']); emit('00'); branch('0f85', 'return')
        emit('83e4f0'); call(room_entries['match_evaluate']); emit('8be5')
    label('return'); emit('8be5 619d c3')
    for offset, target in refs:
        struct.pack_into('<i', code, offset, labels[target]-offset-4)
    return {'code': bytes(code), 'traps': traps}


