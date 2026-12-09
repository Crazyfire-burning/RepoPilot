# 笔记应用（JavaScript 项目理解）

演示 ES Module 的 import/export、入口识别与模块依赖。

```text
src/
├── index.js       # 入口（package.json main）
├── noteStore.js   # 笔记仓库
├── storage.js     # 本地存储
└── cli.js         # 命令行
```

`npm test` 使用 Node 内置 test runner；未安装依赖时 RepoPilot 会默认禁用该命令。
