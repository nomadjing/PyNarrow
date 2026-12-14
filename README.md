# PyNarrow

面向 Python 核心子集的流敏感并集与交集类型检查器。通过控制流图和 Occurrence Typing 推导每个程序点的变量类型。

[问题背景与类型格示例](docs/background.md) · [类型系统的设计与实现](docs/type-system.md)

## 本地开发

使用 Python 3.11 或更高版本。在项目根目录执行以下命令。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
pynarrow --help
python -m pynarrow --version
python -m pytest
```

## 模块划分

- `frontend` 解析 Python AST、作用域和类型注解。
- `typesys` 定义类型、子类型关系和交并运算。
- `cfg` 构建带条件边的函数内控制流图。
- `checker` 传播类型环境并生成诊断。
- `cli` 提供命令行入口。
