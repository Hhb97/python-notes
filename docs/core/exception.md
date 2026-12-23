---
level: 进阶
tags: [异常, with, 上下文管理器, 异常链]
summary: try 的四个分支各放什么，异常该在哪一层处理，怎样用 with 保证资源释放、用 raise from 保留原因。
---

# 异常与上下文管理器

> [!ABSTRACT] 一句话版本
> - 没有受检异常，编译器不会提醒你处理；所以要清楚每次调用可能抛什么。
> - `try` 里只放可能出错的那一行，`except` 只抓你**能处理**的类型。
> - 文件、锁、连接一律用 `with`，它相当于 Java 的 try-with-resources。

## 一、四个分支

<figure class="fig">
<svg viewBox="0 0 760 250" class="dg" role="img" aria-label="图 1：try 语句四个分支在有无异常时的执行路径">
<rect class="b1" x="20" y="100" width="110" height="44" rx="8"/>
<text class="tb" x="75" y="122" text-anchor="middle" dominant-baseline="middle">try</text>
<rect class="b2" x="230" y="30" width="150" height="44" rx="8"/>
<text class="tb" x="305" y="52" text-anchor="middle" dominant-baseline="middle">else</text>
<rect class="b4" x="230" y="170" width="150" height="44" rx="8"/>
<text class="tb" x="305" y="192" text-anchor="middle" dominant-baseline="middle">except</text>
<rect class="b3" x="480" y="100" width="130" height="44" rx="8"/>
<text class="tb" x="545" y="122" text-anchor="middle" dominant-baseline="middle">finally</text>
<rect class="b" x="660" y="100" width="80" height="44" rx="8"/>
<text class="t" x="700" y="122" text-anchor="middle" dominant-baseline="middle">继续</text>
<line class="l" x1="130" y1="112" x2="230" y2="58" marker-end="url(#arr)"/>
<text class="ts" x="160" y="70" text-anchor="middle" dominant-baseline="middle">没有异常</text>
<line class="l" x1="130" y1="132" x2="230" y2="186" marker-end="url(#arr)"/>
<text class="ts" x="160" y="178" text-anchor="middle" dominant-baseline="middle">类型匹配</text>
<line class="l" x1="380" y1="52" x2="480" y2="110" marker-end="url(#arr)"/>
<line class="l" x1="380" y1="192" x2="480" y2="134" marker-end="url(#arr)"/>
<line class="l" x1="610" y1="122" x2="660" y2="122" marker-end="url(#arr)"/>
<text class="ts" x="545" y="166" text-anchor="middle" dominant-baseline="middle">无论如何都执行</text>
<text class="ts" x="75" y="232" dominant-baseline="middle">没有匹配的 except：先执行 finally，再继续往外抛</text>
</svg>
<figcaption>图 1：没有异常走 else，匹配到异常走 except，最后都经过 finally</figcaption>
</figure>

```python
def load(text):
    steps = []
    try:
        value = float(text)              # 只放可能出错的语句
    except ValueError as e:
        steps.append(f"except：{e}")
        value = None
    else:
        steps.append("else：转换成功")     # 没有异常才执行
    finally:
        steps.append("finally")
    return value, steps

print(load("3.5"))
print(load("abc"))
```

```output
(3.5, ['else：转换成功', 'finally'])
(None, ["except：could not convert string to float: 'abc'", 'finally'])
```

`else` 的用处是**缩小 `try` 的范围**：后续处理放在 `else` 里，它自己抛的异常就不会被前面的 `except` 误抓。

## 二、抓什么类型

```text
BaseException
├── KeyboardInterrupt、SystemExit、GeneratorExit、asyncio.CancelledError
└── Exception
    ├── ValueError（值不对）、TypeError（类型不对）
    ├── LookupError ── KeyError、IndexError
    ├── OSError ── FileNotFoundError、ConnectionError、TimeoutError
    └── RuntimeError、AttributeError、ArithmeticError …
```

| 写法 | 评价 |
| --- | --- |
| `except:` | 不要用。连 Ctrl+C 和任务取消都会吞掉 |
| `except Exception:` | 只放在最外层（请求入口、任务循环），并且记录完整堆栈 |
| `except (TimeoutError, ConnectionError):` | 推荐，写清楚能处理的几种 |
| `except KeyError: pass` | 确实可以忽略时，用 `contextlib.suppress(KeyError)` 更明确 |

Python 习惯「先做，出错再处理」，而不是先检查一遍。检查和使用之间，状态可能已经变了：

```python
from pathlib import Path

def read_config(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:            # 比先 exists() 再读更可靠
        return "{}"

print(read_config("不存在.json"))
```

```output
{}
```

## 三、自定义异常与异常链

底层错误要翻译成业务异常，但**原因不能丢**。`raise … from e` 就是 Java 里的 `new XxxException(msg, cause)`：

```python
class MeterError(Exception):
    """电表相关错误的基类，调用方可以只抓这一个"""

class MeterParseError(MeterError):
    def __init__(self, meter, raw):
        super().__init__(f"{meter} 的读数无法解析：{raw!r}")
        self.meter, self.raw = meter, raw

def parse(meter, raw):
    try:
        return float(raw)
    except ValueError as e:
        raise MeterParseError(meter, raw) from e

try:
    parse("M7", "12,5")
except MeterError as e:
    print(e)
    print("原因：", repr(e.__cause__))
```

```output
M7 的读数无法解析：'12,5'
原因： ValueError("could not convert string to float: '12,5'")
```

记日志用 `logger.exception("…")`，它会带上完整堆栈和异常链；`logger.error(e)` 只有一句话，线上排查时基本没用。

不想包装、只想补充信息，可以用 `e.add_note("批次 20261201")`（3.11 起），内容会显示在堆栈末尾。

## 四、with 与上下文管理器

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：with 语句进入和退出时调用的方法">
<rect class="b1" x="40" y="40" width="170" height="60" rx="8"/>
<text class="tb" x="125" y="60" text-anchor="middle" dominant-baseline="middle">__enter__</text>
<text class="ts" x="125" y="81" text-anchor="middle" dominant-baseline="middle">返回值给 as</text>
<line class="l" x1="210" y1="70" x2="260" y2="70" marker-end="url(#arr)"/>
<rect class="b2" x="260" y="40" width="170" height="60" rx="8"/>
<text class="tb" x="345" y="60" text-anchor="middle" dominant-baseline="middle">with 里的代码</text>
<text class="ts" x="345" y="81" text-anchor="middle" dominant-baseline="middle">可能抛异常</text>
<line class="l" x1="430" y1="70" x2="480" y2="70" marker-end="url(#arr)"/>
<rect class="b3" x="480" y="40" width="170" height="60" rx="8"/>
<text class="tb" x="565" y="60" text-anchor="middle" dominant-baseline="middle">__exit__</text>
<text class="ts" x="565" y="81" text-anchor="middle" dominant-baseline="middle">一定执行</text>
<rect class="nf" x="480" y="136" width="170" height="36" rx="8"/>
<text class="t" x="565" y="154" text-anchor="middle" dominant-baseline="middle">返回真值就吞掉异常</text>
<line class="ld" x1="565" y1="100" x2="565" y2="136" marker-end="url(#arr)"/>
<text class="ts" x="260" y="154" text-anchor="middle" dominant-baseline="middle">__exit__ 收到异常类型、异常对象和堆栈</text>
</svg>
<figcaption>图 2：不管中间那段代码怎么结束，__exit__ 都会执行</figcaption>
</figure>

任何有 `__enter__` 和 `__exit__` 的对象都能用于 `with`。用生成器写最省事，`yield` 之前是进入，之后是退出：

```python
from contextlib import contextmanager

@contextmanager
def transaction(log):
    log.append("BEGIN")
    try:
        yield log                       # yield 的值就是 as 后面的变量
    except Exception:
        log.append("ROLLBACK")
        raise                           # 回滚后继续抛出，不要吞掉
    else:
        log.append("COMMIT")
    finally:
        log.append("归还连接")

ok, bad = [], []
with transaction(ok) as t:
    t.append("INSERT")
try:
    with transaction(bad) as t:
        t.append("INSERT")
        raise ValueError("金额为负")
except ValueError:
    pass
print(ok)
print(bad)
```

```output
['BEGIN', 'INSERT', 'COMMIT', '归还连接']
['BEGIN', 'INSERT', 'ROLLBACK', '归还连接']
```

> [!CAUTION] yield 外面一定要有 try
> `with` 里的异常会在 `yield` 那一行重新抛出。没有 `try/finally` 包住，后面的清理代码就不会执行，锁不释放、连接不归还。

常见的上下文管理器：`open()`、`threading.Lock()`、`tempfile.TemporaryDirectory()`、`asyncio.timeout()`、数据库会话。多个资源可以写在一个 `with` 里，按相反的顺序释放。

## 例子：批量导入，错一行不影响其他行

要求：坏数据跳过并记录原因；数据库断开这种系统错误要立刻停下来。

```python
class DbDown(Exception): ...

def save(meter, value, down_at="M9"):
    if meter == down_at:
        raise DbDown("数据库连接断开")

def import_rows(rows):
    ok, errors = 0, []
    for no, (meter, raw) in enumerate(rows, 1):
        try:
            value = parse(meter, raw)
        except MeterParseError as e:       # 数据问题：记下来，继续
            errors.append((no, str(e)))
            continue
        save(meter, value)                 # 系统问题：不抓，让它往外抛
        ok += 1
    return ok, errors

print(import_rows([("M1", "12.5"), ("M2", "N/A"), ("M3", "8")]))
try:
    import_rows([("M1", "1"), ("M9", "2"), ("M3", "3")])
except DbDown as e:
    print("整批中止：", e)
```

```output
(2, [(2, "M2 的读数无法解析：'N/A'")])
整批中止： 数据库连接断开
```

| 行 | 结果 | 为什么这样处理 |
| --- | --- | --- |
| M1 | 成功 | |
| M2 | 记录后跳过 | 数据本身有问题，重试也没用，不该影响别人 |
| M3 | 成功 | |
| M9 | 整批中止 | 后面每一行都会失败，继续只会刷出几万条相同的错误 |

判断标准只有一个：**这个错误，当前这一层能不能做点有用的事？** 不能就别抓。

## 深化：finally 里的 return 会吞掉异常

```python
import warnings
warnings.simplefilter("ignore", SyntaxWarning)   # 3.14 起这样写会给出警告

exec("""
def bad():
    try:
        1 / 0
    finally:
        return "一切正常"
""")
print(bad())
```

```output
一切正常
```

除零错误凭空消失了。`finally` 里的 `return`、`break`、`continue` 都会丢弃正在传播的异常，Java 也有同样的行为。规则很简单：**`finally` 里只做清理，不改变控制流**。

再看并发场景：几个任务同时失败，一个异常装不下。3.11 引入了 `ExceptionGroup` 和 `except*`，`asyncio.TaskGroup` 抛的就是它：

```python
try:
    raise ExceptionGroup("采集失败", [TimeoutError("M1"), ValueError("M2"), TimeoutError("M3")])
except* TimeoutError as g:
    print("超时：", [str(e) for e in g.exceptions])
except* ValueError as g:
    print("数据错误：", [str(e) for e in g.exceptions])
```

```output
超时： ['M1', 'M3']
数据错误： ['M2']
```

和普通 `except` 不同，多个 `except*` 分支**可以都执行**，各自拿走自己那一类。

## 常见坑

- **`except Exception: pass`**：错误被静音，几天后才发现数据少了。至少要记录堆栈。
- **`try` 包住几十行**：抓到 `KeyError` 时，不知道是哪一行、哪个字典。
- **`raise e` 代替 `raise`**：在 `except` 里重新抛出，直接写 `raise`，堆栈更干净。
- **用异常类的字符串判断类型**：`if "timeout" in str(e)` 换个语言或版本就失效，按类型抓。
- **用 `assert` 校验用户输入**：`python -O` 运行时断言会被整个去掉。校验用 `if … raise ValueError`。

## 自测题

> [!QUESTION] `else` 分支和把代码直接写在 `try` 末尾有什么区别？
> 写在 `try` 末尾，它抛的异常也会被下面的 `except` 抓住，可能把另一个问题误当成预期内的错误。放在 `else` 里就不会被抓，同时仍保证只在没有异常时执行。

> [!QUESTION] 为什么不能写裸的 `except:`？
> 它等于 `except BaseException`，会连 `KeyboardInterrupt`、`SystemExit` 和 asyncio 的 `CancelledError` 一起吞掉，结果是 Ctrl+C 停不下来，任务取消不掉。

> [!QUESTION] `raise A from e` 和在 `except` 里直接 `raise A` 有什么不同？
> 直接 `raise A` 也会保留上下文，显示「处理上面的异常时又发生了异常」，听起来像意外。`from e` 设置 `__cause__`，明确表示是由它引起的。写 `from None` 则隐藏原异常，适合不想暴露内部细节时。

> [!QUESTION] 例子里为什么不抓 `DbDown`？
> 导入函数对数据库断开无能为力，继续循环只会让剩下的每一行都失败。让它抛到外层，由外层决定重试整批还是告警。

> [!QUESTION] `@contextmanager` 写的函数，`yield` 没有放在 `try/finally` 里会怎样？
> `with` 里的代码一旦抛异常，会在 `yield` 处重新抛出，后面的清理代码不执行，造成锁未释放、连接泄漏。正常路径测不出来，只有出错时才暴露。
