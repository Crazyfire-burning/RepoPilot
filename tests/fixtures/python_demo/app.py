"""Python 测试样例项目。"""

from services.user_service import UserService


def main() -> None:
    service = UserService()
    print(service.login("alice", "secret"))


if __name__ == "__main__":
    main()
