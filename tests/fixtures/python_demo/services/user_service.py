"""用户服务。"""

from __future__ import annotations

from models.user import User


class UserService:
    """处理用户登录与查询。"""

    def __init__(self, users: list[User] | None = None) -> None:
        self.users = users or [User("alice", "secret")]

    def login(self, username: str, password: str) -> bool:
        for user in self.users:
            if user.username == username and user.check_password(password):
                return True
        return False

    def find(self, username: str) -> User | None:
        return next((user for user in self.users if user.username == username), None)
