"""本机只保存一个玩家身份。"""
import json
import os
from pathlib import Path
import re
import tempfile
from codol_rebuild.application.session.contracts import IdentityRecord


class JsonIdentityStore:
    """一次客户端运行使用一个写入者。"""
    def __init__(self, path: Path):
        self.path = Path(path)

    def load(self, server):
        if not self.path.exists():
            return None
        data = json.loads(self.path.read_text(encoding='utf-8'))
        if (not isinstance(data, dict) or not isinstance(data.get('player_id'), str)
                or not re.fullmatch(r'pl_[A-Za-z0-9_-]{1,96}', data['player_id'])):
            raise ValueError('保存的服务器身份记录无效')
        return IdentityRecord(data['player_id'])

    def save(self, server, record):
        existing = self.load(server)
        if existing and existing.player_id != record.player_id:
            raise ValueError('保存的玩家身份与登录结果不一致')
        if existing is None:
            self._write(self.path, {'player_id': record.player_id})

    @staticmethod
    def _write(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, name = tempfile.mkstemp(prefix=path.name + '.', suffix='.tmp', dir=path.parent)
        try:
            with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(name, path)
        finally:
            if os.path.exists(name):
                os.unlink(name)
