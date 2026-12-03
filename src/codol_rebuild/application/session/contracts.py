"""会话端口与身份记录；房间只接收已确认身份，不执行登录。"""
from dataclasses import dataclass
from typing import Protocol
from codol_rebuild.application.errors import OnlineError


@dataclass(frozen=True)
class IdentityRecord:
    """本机保存的玩家身份。"""
    player_id: str


class IdentityStore(Protocol):
    """服务器身份的原子持久化端口。"""
    def load(self, server: str) -> IdentityRecord | None:
        """读取身份；损坏时拒绝自动创建新身份。"""
        ...

    def save(self, server: str, record: IdentityRecord) -> None:
        """保存已确认的玩家身份。"""
        ...


@dataclass(frozen=True)
class LoginCompletion:
    """启动登录的完成结果，与房间操作结果分开消费。"""
    data: dict | None = None
    error: OnlineError | None = None


class LoginGateway(Protocol):
    """获取服务端身份与当前昵称。"""
    def login(self, fingerprint: str, username: str, player_id: str | None) -> dict:
        """认证已有身份或创建首次身份。"""
        ...


class RoomLifecycle(Protocol):
    """会话通过公开入口交接身份并管理房间工作线程。"""
    def bind_identity(self, identity: IdentityRecord) -> None:
        """在房间工作线程接收本次登录确认的玩家身份。"""
        ...

    def disconnect(self) -> None:
        """使断开连接的房间会话立即失效，停止接受操作。"""
        ...

    def close(self) -> None:
        """完成房间清理并释放房间工作线程。"""
        ...


class SessionPort(Protocol):
    """原生会话协调使用的登录用例接口。"""
    def begin_login(self, username: str) -> bool:
        """启动一次后台登录，有在途结果时拒绝重复提交。"""
        ...

    def poll_login(self) -> LoginCompletion | None:
        """非阻塞消费一次登录结果。"""
        ...

    def poll_disconnect(self) -> bool:
        """消费一次已登录会话的意外断线结果。"""
        ...
