---
level: 进阶
tags: [模块, 包, 项目结构, 日志, 配置]
summary: import 到底做了什么，循环导入怎么来的，一个能交付的项目应该怎么摆目录、读配置、打日志。
---

# 模块、包与项目结构

> [!ABSTRACT] 一句话版本
> - 一个 `.py` 文件就是一个模块，第一次导入时**从上到下执行一遍**，之后走缓存。
> - 用 `src/` 布局加绝对导入，用 `python -m 包名` 运行，能避开大多数导入问题。
> - 模块顶层只放定义，不连数据库、不发请求；配置从环境变量来，日志用 `logging`。

## 一、import 做了什么

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 1：第一次 import 时查找并执行模块，之后从 sys.modules 直接取">
<rect class="b1" x="20" y="66" width="130" height="44" rx="8"/>
<text class="tm" x="85" y="88" text-anchor="middle" dominant-baseline="middle">import tariff</text>
<rect class="b3" x="210" y="66" width="150" height="44" rx="8"/>
<text class="t" x="285" y="88" text-anchor="middle" dominant-baseline="middle">sys.modules 有？</text>
<rect class="b2" x="430" y="16" width="310" height="44" rx="8"/>
<text class="t" x="585" y="38" text-anchor="middle" dominant-baseline="middle">有：直接把名字绑过来，不再执行</text>
<rect class="b" x="430" y="116" width="310" height="52" rx="8"/>
<text class="t" x="585" y="132" text-anchor="middle" dominant-baseline="middle">没有：按 sys.path 找到文件</text>
<text class="t" x="585" y="152" text-anchor="middle" dominant-baseline="middle">先登记，再从上到下执行一遍</text>
<line class="l" x1="150" y1="88" x2="210" y2="88" marker-end="url(#arr)"/>
<line class="l" x1="360" y1="80" x2="430" y2="42" marker-end="url(#arr)"/>
<line class="l" x1="360" y1="96" x2="430" y2="138" marker-end="url(#arr)"/>
</svg>
<figcaption>图 1：模块先登记再执行，这也是循环导入时能拿到「半成品」的原因</figcaption>
</figure>

先建一个模块看看执行次数：

```python
# 文件：tariff.py
print("tariff 被执行")
RATE = 0.6

def bill(kwh):
    return kwh * RATE
```

```python
import tariff
import tariff                 # 第二次什么都不打印
from tariff import RATE, bill

tariff.RATE = 0.8             # 改模块里的变量
print(RATE, tariff.RATE, bill(10))
```

```output
tariff 被执行
0.6 0.8 8.0
```

`from tariff import RATE` 是把**当时的对象**绑到本地名字，之后模块里改了，本地看不到。而 `bill` 执行时读的是自己模块的全局变量，所以用的是 0.8。因此配置这类会变的东西，要用 `模块.名字` 的方式访问。

模块天然是单例，所以全局唯一的对象直接写成模块级变量就行，不需要单例模式。

## 二、一个能交付的目录

<figure class="fig">
<svg viewBox="0 0 760 270" class="dg" role="img" aria-label="图 2：src 布局的项目目录，以及每个文件的作用">
<rect class="b1" x="20" y="16" width="220" height="28" rx="5"/>
<text class="tm" x="130" y="30" text-anchor="middle" dominant-baseline="middle">billing/</text>
<text class="t" x="350" y="30" dominant-baseline="middle">项目根目录</text>
<line class="ld" x1="240" y1="30" x2="342" y2="30"/>
<rect class="b" x="60" y="52" width="220" height="28" rx="5"/>
<text class="tm" x="170" y="66" text-anchor="middle" dominant-baseline="middle">pyproject.toml</text>
<text class="t" x="350" y="66" dominant-baseline="middle">依赖、元信息、工具配置</text>
<line class="ld" x1="280" y1="66" x2="342" y2="66"/>
<rect class="b1" x="60" y="88" width="220" height="28" rx="5"/>
<text class="tm" x="170" y="102" text-anchor="middle" dominant-baseline="middle">src/billing/</text>
<text class="t" x="350" y="102" dominant-baseline="middle">真正的包，名字就是 import 的名字</text>
<line class="ld" x1="280" y1="102" x2="342" y2="102"/>
<rect class="b" x="100" y="124" width="220" height="28" rx="5"/>
<text class="tm" x="210" y="138" text-anchor="middle" dominant-baseline="middle">__init__.py</text>
<text class="t" x="350" y="138" dominant-baseline="middle">导入包时执行；放对外公开的名字</text>
<line class="ld" x1="320" y1="138" x2="342" y2="138"/>
<rect class="b" x="100" y="160" width="220" height="28" rx="5"/>
<text class="tm" x="210" y="174" text-anchor="middle" dominant-baseline="middle">__main__.py</text>
<text class="t" x="350" y="174" dominant-baseline="middle">python -m billing 的入口</text>
<line class="ld" x1="320" y1="174" x2="342" y2="174"/>
<rect class="b" x="100" y="196" width="220" height="28" rx="5"/>
<text class="tm" x="210" y="210" text-anchor="middle" dominant-baseline="middle">config.py / tariff.py</text>
<text class="t" x="350" y="210" dominant-baseline="middle">按业务拆模块</text>
<line class="ld" x1="320" y1="210" x2="342" y2="210"/>
<rect class="b1" x="60" y="232" width="220" height="28" rx="5"/>
<text class="tm" x="170" y="246" text-anchor="middle" dominant-baseline="middle">tests/</text>
<text class="t" x="350" y="246" dominant-baseline="middle">测试，不会打进发布包</text>
<line class="ld" x1="280" y1="246" x2="342" y2="246"/>
</svg>
<figcaption>图 2：src 布局。包名、入口、测试各有固定位置</figcaption>
</figure>

为什么多套一层 `src/`：运行时当前目录会在 `sys.path` 里，如果包就放在根目录，测试导入的是「目录里的源码」而不是「安装好的包」。漏打包某个文件时，本地测试全过，装到服务器才报错。有了 `src/`，必须先安装才能导入，问题会提前暴露。

`uv` 会以可编辑方式安装当前项目，改了源码立即生效。

```python
# 文件：src/billing/__init__.py
from .rates import bill          # 对外公开的名字
__all__ = ["bill"]
```

```python
# 文件：src/billing/rates.py
def bill(kwh: float, rate: float = 0.6) -> float:
    return round(kwh * rate, 2)
```

```python
# 文件：src/billing/__main__.py
import argparse
from billing import bill

def main() -> None:
    p = argparse.ArgumentParser(prog="billing", description="计算电费")
    p.add_argument("kwh", type=float)
    p.add_argument("--rate", type=float, default=0.6)
    args = p.parse_args()
    print(f"电费 {bill(args.kwh, args.rate)} 元")

if __name__ == "__main__":
    main()
```

```python
import os, subprocess, sys
env = os.environ | {"PYTHONPATH": "src"}         # 演示用；实际项目应安装后再运行
def run(*args):
    r = subprocess.run([sys.executable, *args], env=env, capture_output=True, text=True, encoding="utf-8")
    return (r.stdout or r.stderr).strip().splitlines()[-1]

print(run("-m", "billing", "120", "--rate", "0.8"))
print(run("-m", "billing", "abc"))
```

```output
电费 96.0 元
billing: error: argument kwh: invalid float value: 'abc'
```

## 三、绝对导入、相对导入与 -m

```python
print(run("src/billing/__init__.py"))     # 直接运行包里的文件
```

```output
ImportError: attempted relative import with no known parent package
```

直接用路径运行时，Python 只把它当成一个孤立的脚本，不知道它属于哪个包，`from .rates` 就没有参照。用 `python -m billing.某模块` 运行，包的上下文才完整。

| 写法 | 什么时候用 |
| --- | --- |
| `from billing.rates import bill` | 默认，移动调用方文件也不受影响 |
| `from .rates import bill` | 同一个包内的相邻模块，整个包改名时不用动 |
| `from billing.rates import *` | 不用，看不出名字从哪来 |
| `sys.path.append("..")` | 不用，换个目录运行就坏；正确做法是安装这个包 |

## 四、配置与日志

配置从环境变量读，启动时一次性校验，缺了就立刻失败，不要等到第一次用才发现：

```python
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Settings:
    db_url: str = field(repr=False)              # 不出现在日志里
    timeout: float = 3.0

    @classmethod
    def from_env(cls, env):
        try:
            return cls(db_url=env["DB_URL"], timeout=float(env.get("TIMEOUT", 3)))
        except KeyError as e:
            raise SystemExit(f"缺少环境变量 {e}") from None

print(Settings.from_env({"DB_URL": "postgresql://…", "TIMEOUT": "5"}))
try:
    Settings.from_env({})
except SystemExit as e:
    print(e)
```

```output
Settings(timeout=5.0)
缺少环境变量 'DB_URL'
```

字段多时用 `pydantic-settings`，它能自动读 `.env` 文件并转换类型。`.env` 不提交 Git，只提交一份不含真实值的 `.env.example`。

日志的规则：**库里只取 logger，应用入口才配置一次**。

```python
import logging

logger = logging.getLogger("billing.import")     # 平时写 getLogger(__name__)

def setup(stream):                               # 只在程序入口调用
    h = logging.StreamHandler(stream)
    h.setFormatter(logging.Formatter("%(levelname)s %(name)s | %(message)s"))
    root = logging.getLogger("billing")
    root.handlers[:] = [h]
    root.setLevel(logging.INFO)

setup(sys.stdout)
logger.debug("级别不够，不输出")
logger.info("导入 %s 行，跳过 %s 行", 120, 3)       # 用占位符，不用 f-string
```

```output
INFO billing.import | 导入 120 行，跳过 3 行
```

用占位符有两个好处：级别不够时不会做字符串拼接；日志平台能按模板聚合，同一种日志只算一类。名字按点号分层，`billing.import` 会把记录交给 `billing` 的处理器，和 Logback 的层级是同一套思路。

## 例子：循环导入是怎么发生的

```python
# 文件：meter.py
import report                        # ① 执行到这里，转去执行 report
class Meter: name = "M1"
```

```python
# 文件：report.py
from meter import Meter              # ② meter 才执行了一行，还没有 Meter
def show(m): return m.name
```

```python
print(run("-c", "import meter")[:62])
```

```output
ImportError: cannot import name 'Meter' from partially initia...
```

| 步骤 | 正在执行 | `sys.modules` 里的 meter |
| --- | --- | --- |
| 1 | 开始执行 `meter.py` | 已登记，但**内容是空的** |
| 2 | 第一行转去执行 `report.py` | 空的 |
| 3 | `report` 要从 `meter` 取 `Meter` | 找到了模块，但里面没有这个名字，报错 |

解决办法按优先级：

1. **重新划分依赖**。`report` 只是读 `m.name`，根本不需要导入 `Meter`。两边真的都要用的东西，抽到第三个模块。
2. 只为了类型注解而导入的，放进 `if TYPE_CHECKING:`。
3. 实在不行，把导入挪到函数内部，调用时才执行。这是权宜之计。

循环导入多半说明两个模块的职责没分清，和 Spring 的循环依赖是同一种信号。

## 深化：导入时副作用

导入会执行代码，所以模块顶层写了什么很重要：

```python
# 示意
db = connect(os.environ["DB_URL"])      # 错误：导入就连库

_db = None
def get_db():                           # 正确：第一次用时才连接
    global _db
    if _db is None:
        _db = connect(os.environ["DB_URL"])
    return _db
```

第一种写法会让测试、文档生成、命令行的 `--help` 都必须有数据库才能跑。多进程部署时更危险：如果父进程先导入了应用再 fork，所有子进程会共用同一条连接，数据互相串。

判断标准：**`python -c "import billing"` 应该很快、不联网、不打印任何东西**。可以用 `python -X importtime -c "import billing"` 看每个模块导入花了多少时间，启动慢往往就是某个重型库被提前导入了。

## 常见坑

- **文件名和库重名**：自己的 `logging.py`、`email.py` 会盖住标准库，报错还很奇怪。
- **在库代码里调用 `logging.basicConfig`**：会抢走应用的日志配置。
- **`print` 当日志**：没有时间、级别和来源，也关不掉。
- **把密钥写进 `settings.py` 并提交**：提交过就要当作已泄露，立即更换。
- **包目录里漏了 `__init__.py`**：会变成命名空间包，多数时候能用，但打包工具可能漏掉它。

## 自测题

> [!QUESTION] 同一个模块被十个文件导入，会执行几次？
> 一次。第一次执行后登记在 `sys.modules`，后面都直接取缓存。例外是同一个文件以两个不同名字导入，例如既作为 `__main__` 运行又被别处导入，会各执行一次。

> [!QUESTION] `from tariff import RATE` 后，模块里的 `RATE` 改了，为什么本地没变？
> 这种导入相当于 `RATE = tariff.RATE`，只是绑定了当时的对象。模块给自己的名字重新赋值，不影响本地名字。用 `tariff.RATE` 访问才能看到新值。

> [!QUESTION] `python src/billing/__init__.py` 为什么报相对导入错误？
> 直接运行文件时，它的 `__name__` 是 `__main__`，没有所属的包，点号无从解析。应该用 `python -m billing`，让解释器按包的方式加载。

> [!QUESTION] 循环导入最好的解决办法是什么？
> 消除循环本身：把双方都要用的定义抽到第三个模块，或者让其中一方不再依赖具体类型。把导入挪进函数只是推迟执行，问题还在。

> [!QUESTION] 为什么日志要写 `logger.info("导入 %s 行", n)` 而不用 f-string？
> 级别不够时不会格式化，省掉开销；日志系统还能拿到原始模板，把同类日志聚合在一起。f-string 每次都会生成不同的完整文本。
