# 成绩册（Python 解析素材）

一个小型、无 Bug 的 Python 命令行项目。代码分层为脚本入口、命令层、业务层和基础层，下面按实际运行顺序说明调用路径与模块关系。

## 功能

- 录入学生的课程成绩；
- 计算某个学生的平均分与等级；
- 按课程计算学生排名；
- 计算带权重的平均分；
- 把成绩保存为本地 JSON 文件。

## 结构

```text
python_gradebook/
├── main.py                  # 脚本入口：main guard → main() → cli.main()
├── pyproject.toml           # pytest 配置
├── gradebook/
│   ├── __init__.py
│   ├── models.py            # Grade：数据模型、序列化
│   ├── storage.py           # JsonStorage：读写 JSON
│   ├── analytics.py         # average / weighted_average / letter_grade
│   ├── service.py           # GradeService：业务编排
│   └── cli.py               # build_parser / main：命令行界面
└── tests/
    ├── test_analytics.py
    └── test_service.py
```

## 运行

```powershell
cd D:\AAA\人工智能应用与开发\RepoPilot\demo_projects\python_gradebook

python main.py --db grades.json add 张三 数学 92
python main.py --db grades.json summary 张三
python main.py --db grades.json ranking 数学
python -m pytest -q
```

`--db` 省略时使用当前工作目录下的 `grades.json`。

## 架构与模块依赖

```text
main.py
└── gradebook.cli
    ├── gradebook.service
    │   ├── gradebook.analytics
    │   ├── gradebook.models
    │   └── gradebook.storage
    └── gradebook.storage
```

- `main.py` 只导入 `gradebook.cli.main`，作为脚本入口，不直接导入其他业务模块。
- `gradebook/cli.py` 负责构造 argparse、分发子命令，并创建 `JsonStorage` 与 `GradeService` 对象；`JsonStorage` 实例由 `cli.main` 注入 `GradeService`。
- `gradebook/service.py` 是业务编排层：通过 `self.storage` 读写数据，通过 `analytics` 计算平均分与等级，通过 `models` 创建和还原 `Grade`。
- `gradebook/analytics.py` 只包含纯计算函数，不依赖其他包内模块。
- `gradebook/models.py` 定义 `Grade` 数据类及其 `to_dict`、`from_dict`。
- `gradebook/storage.py` 只负责 JSON 文件的读取与保存。
- `tests/` 是独立的测试入口，不在命令行运行路径中。

## 真实执行路径

### 共同入口

执行任意命令时，前几步相同：

1. `main.py` 执行模块级代码，导入 `gradebook.cli.main`。
2. `if __name__ == "__main__"` 成立，调用 `main()`，随后 `raise SystemExit(main())`。
3. `main.py` 的 `main()` 调用 `cli_main(argv)`，进入 `gradebook/cli.py` 的 `main()`。
4. `cli.main()` 调用 `build_parser()` 创建参数解析器，再调用 `parse_args(argv)` 得到 `args`。
5. `cli.main()` 先执行 `JsonStorage(args.db)`，再执行 `GradeService(storage)` 创建服务对象。
6. 根据 `args.command` 进入 `add`、`summary` 或 `ranking` 分支；处理完成后返回 `0`，由 `SystemExit` 结束进程。

如果子命令或参数不合法，`argparse` 会在 `parse_args` 阶段直接报错并退出，不会创建 `JsonStorage` 和 `GradeService`。

### `add` 命令

实际调用链：

```text
main.main
  → gradebook.cli.main
    → build_parser
    → argparse.ArgumentParser.parse_args
    → JsonStorage.__init__
    → GradeService.__init__
    → GradeService.add_grade
      → Grade.__init__
      → GradeService.list_grades
        → JsonStorage.load
          → Path.exists
          → Path.read_text / json.loads
        → Grade.from_dict（每条已有记录一次）
      → list.append
      → GradeService._persist
        → Grade.to_dict（每条记录一次）
        → JsonStorage.save
          → Path.mkdir
          → json.dumps
          → Path.write_text
    → print
```

要点：

- `add_grade` 先构造新的 `Grade`，再调用 `self.list_grades()` 读取已有数据。
- `list_grades()` 调用 `self.storage.load()`；如果 `grades.json` 尚不存在，`Path.exists()` 返回 `False`，`load()` 直接返回空列表。
- 如果文件存在，`load()` 用 `json.loads` 解析，并用 `Grade.from_dict` 逐条还原为 `Grade`。
- 新成绩通过 `grades.append(grade)` 加入列表。
- `_persist` 先调用每个 `Grade.to_dict()`，再由 `JsonStorage.save` 创建父目录并写入 JSON。
- `add_grade` 返回新成绩对象，`cli.main` 打印录入结果后返回 `0`。

### `summary` 命令

实际调用链：

```text
main.main
  → gradebook.cli.main
    → build_parser
    → argparse.ArgumentParser.parse_args
    → JsonStorage.__init__
    → GradeService.__init__
    → GradeService.summary
      → GradeService.student_average
        → GradeService.list_grades
          → JsonStorage.load
          → Grade.from_dict（每条已有记录一次）
        → analytics.average
          → sum / len
      → analytics.letter_grade
    → print
```

要点：

- `student_average` 先从 `list_grades()` 取出全部成绩，筛出该学生的分数列表。
- `analytics.average` 在列表为空时返回 `0.0`；否则计算 `sum(scores) / len(scores)` 并返回。
- `summary` 再调用 `letter_grade`：`>= 90` 为 `A`，`>= 80` 为 `B`，`>= 60` 为 `C`，其余为 `D`。
- 返回包含 `student`、`average`、`grade` 的字典，`cli.main` 打印汇总后返回 `0`。

### `ranking` 命令

实际调用链：

```text
main.main
  → gradebook.cli.main
    → build_parser
    → argparse.ArgumentParser.parse_args
    → JsonStorage.__init__
    → GradeService.__init__
    → GradeService.course_ranking
      → GradeService.list_grades
        → JsonStorage.load
        → Grade.from_dict（每条已有记录一次）
      → dict.setdefault / list.append
      → analytics.average（每名学生一次）
      → list.sort
    → enumerate / print
```

要点：

- `course_ranking` 先读取全部成绩，跳过不属于指定课程的成绩。
- 使用 `scores_by_student` 按学生归组，再对每名学生的分数调用 `average`。
- 结果按平均分从高到低排序，返回 `(student, average)` 列表。
- `cli.main` 用 `enumerate` 从 1 开始编号并逐行打印。

## 这些函数实际被谁调用

| 被调用函数 | 实际调用方 | 是否在命令行路径中 |
|---|---|---|
| `cli.main` | `main.main` | 是 |
| `build_parser` | `cli.main` | 是 |
| `GradeService.add_grade` | `cli.main`（`add`） | 是 |
| `GradeService.summary` | `cli.main`（`summary`） | 是 |
| `GradeService.course_ranking` | `cli.main`（`ranking`） | 是 |
| `GradeService.list_grades` | `add_grade`、`student_average`、`course_ranking` | 是 |
| `GradeService.student_average` | `summary` | 是 |
| `GradeService._persist` | `add_grade` | 是 |
| `Grade.from_dict` | `list_grades` 的列表推导 | 是 |
| `Grade.to_dict` | `_persist` 的列表推导 | 是 |
| `JsonStorage.load` | `list_grades` | 是 |
| `JsonStorage.save` | `_persist` | 是 |
| `analytics.average` | `student_average`、`course_ranking` | 是 |
| `analytics.letter_grade` | `summary` | 是 |
| `analytics.weighted_average` | `tests/test_analytics.py` | 否，当前 CLI 没有调用它 |

`print`、`sum`、`len`、`json.loads`、`json.dumps`、`Path.exists`、`Path.read_text`、`Path.write_text`、`Path.mkdir` 等标准库调用也在上述路径中实际执行；`weighted_average` 内部的 `zip` 循环只会在测试调用它时执行。

## 测试

- `tests/test_analytics.py` 直接调用 `average`、`weighted_average`、`letter_grade`。
- `tests/test_service.py` 在临时目录创建 `JsonStorage` 与 `GradeService`，调用 `add_grade`、`summary`、`course_ranking`，并断言计算结果与课程排名。
- 测试使用独立临时文件，不会读写项目目录下的 `grades.json`。
