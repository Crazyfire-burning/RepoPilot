"""命令行接口。"""

from __future__ import annotations

import argparse
from pathlib import Path

from taskmanager.service import TaskService
from taskmanager.storage import TaskStorage

DEFAULT_DB = Path("tasks.json")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="taskmanager", description="简易任务管理器")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="数据文件路径")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="列出任务")
    add_parser = sub.add_parser("add", help="添加任务")
    add_parser.add_argument("title")
    done_parser = sub.add_parser("done", help="完成任务")
    done_parser.add_argument("task_id")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    service = TaskService(TaskStorage(args.db))
    if args.command == "list":
        for task in service.list_tasks():
            mark = "x" if task.done else " "
            print(f"[{mark}] {task.task_id}  {task.title}")
    elif args.command == "add":
        task = service.add(args.title)
        print(f"已添加：{task.task_id} {task.title}")
    elif args.command == "done":
        task = service.complete(args.task_id)
        print("已完成" if task else "未找到任务")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
