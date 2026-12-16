"""成绩册命令行界面。"""

from __future__ import annotations

import argparse
from pathlib import Path

from gradebook.service import GradeService
from gradebook.storage import JsonStorage

DEFAULT_DB = Path("grades.json")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gradebook", description="简易成绩册")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="成绩数据文件")
    sub = parser.add_subparsers(dest="command", required=True)

    add_parser = sub.add_parser("add", help="录入一条成绩")
    add_parser.add_argument("student")
    add_parser.add_argument("course")
    add_parser.add_argument("score", type=float)

    summary_parser = sub.add_parser("summary", help="查看学生成绩汇总")
    summary_parser.add_argument("student")

    ranking_parser = sub.add_parser("ranking", help="查看课程排名")
    ranking_parser.add_argument("course")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    service = GradeService(JsonStorage(args.db))
    if args.command == "add":
        grade = service.add_grade(args.student, args.course, args.score)
        print(f"已录入：{grade.student} {grade.course} {grade.score:.1f}")
    elif args.command == "summary":
        summary = service.summary(args.student)
        print(f"{summary['student']} 平均分 {summary['average']:.1f}，等级 {summary['grade']}")
    elif args.command == "ranking":
        rows = service.course_ranking(args.course)
        for rank, (student, score) in enumerate(rows, start=1):
            print(f"{rank}. {student} {score:.1f}")
    return 0
