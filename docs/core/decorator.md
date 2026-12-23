---
level: 进阶
tags: [装饰器, functools, 重试, 缓存]
summary: 从 @ 只是一次赋值讲起，写出计时、带参数的重试与缓存装饰器，弄清叠加顺序和丢失函数信息的问题。
---

# 装饰器：原理与常用写法

> [!ABSTRACT] 一句话版本
> - `@timer` 就是 `f = timer(f)`：传进去一个函数，还回来一个函数。
> - 包装函数一律写 `*args, **kwargs`，并且加上 `@functools.wraps`。
> - 它解决的问题和 Spring AOP 一样，但没有代理和容器，就是普通的函数调用。

## 一、@ 只是语法糖

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 1：@timer 装饰后，名字 work 指向包装函数，包装函数再调用原函数">
<rect class="b1" x="20" y="72" width="90" height="40" rx="6"/>
<text class="tm" x="65" y="92" text-anchor="middle" dominant-baseline="middle">work(3)</text>
<rect class="bg" x="180" y="22" width="360" height="140" rx="10"/>
<text class="tb" x="196" y="40" dominant-baseline="middle">wrapper（现在叫 work 的是它）</text>
<rect class="b" x="200" y="62" width="140" height="34" rx="6"/>
<text class="ts" x="270" y="79" text-anchor="middle" dominant-baseline="middle">前置：记开始时间</text>
<rect class="b" x="200" y="116" width="140" height="34" rx="6"/>
<text class="ts" x="270" y="133" text-anchor="middle" dominant-baseline="middle">后置：算耗时</text>
<rect class="b2" x="390" y="72" width="130" height="60" rx="6"/>
<text class="tb" x="455" y="92" text-anchor="middle" dominant-baseline="middle">原来的 work</text>
<text class="ts" x="455" y="114" text-anchor="middle" dominant-baseline="middle">返回 6</text>
<line class="l" x1="110" y1="84" x2="200" y2="79" marker-end="url(#arr)"/>
<line class="l" x1="340" y1="79" x2="390" y2="90" marker-end="url(#arr)"/>
<line class="l" x1="390" y1="120" x2="340" y2="133" marker-end="url(#arr)"/>
<line class="l" x1="200" y1="133" x2="110" y2="102" marker-end="url(#arr)"/>
<text class="ts" x="64" y="130" text-anchor="middle" dominant-baseline="middle">得到 6</text>
<text class="t" x="640" y="72" text-anchor="middle" dominant-baseline="middle">等价于</text>
<text class="tm" x="640" y="98" text-anchor="middle" dominant-baseline="middle">work = timer(work)</text>
</svg>
<figcaption>图 1：装饰之后，名字 work 指向 wrapper，原函数被它握在手里</figcaption>
</figure>

```python
import functools, time

def timer(func):
    @functools.wraps(func)                 # 把原函数的名字、文档拷过来
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)   # 原函数的返回值要还回去
        finally:
            wrapper.last = time.perf_counter() - start
    return wrapper

@timer
def work(n):
    """求 0 到 n 的和"""
    return sum(range(n + 1))

print(work(3), work.__name__, work.__doc__, work.last >= 0)
```

```output
6 work 求 0 到 n 的和 True
```

`@timer` 在**定义函数时**执行一次（通常是模块导入时），之后每次调用 `work` 执行的是 `wrapper`。

不写 `wraps` 的后果：

```pycon
>>> def bare(func):
...     def wrapper(*args, **kwargs):
...         return func(*args, **kwargs)
...     return wrapper
...
>>> @bare
... def read(): "读一次电表"
...
>>> read.__name__, read.__doc__
('wrapper', None)
```

日志、文档、调试堆栈里全变成 `wrapper`；FastAPI 这类靠函数签名工作的框架，更是连参数都认不出来。

## 二、带参数的装饰器：多包一层

`@retry(times=3)` 先执行 `retry(times=3)` 得到真正的装饰器，再用它包装函数。所以是三层：

```python
def retry(times=3, on=(Exception,), wait=0.0):
    def decorator(func):                      # 第二层：收函数
        @functools.wraps(func)
        def wrapper(*args, **kwargs):         # 第三层：收调用参数
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except on as exc:
                    if attempt == times:
                        raise                 # 用完次数，原样抛出
                    print(f"第 {attempt} 次失败：{exc}")
                    time.sleep(wait * 2 ** (attempt - 1))
        return wrapper
    return decorator

replies = iter([TimeoutError("超时"), ConnectionError("断开"), 231.4])

@retry(times=3, on=(TimeoutError, ConnectionError))
def read_voltage():
    r = next(replies)
    if isinstance(r, Exception):
        raise r
    return r

print(read_voltage())
```

```output
第 1 次失败：超时
第 2 次失败：断开
231.4
```

| 层 | 收到什么 | 什么时候执行 |
| --- | --- | --- |
| `retry` | 配置参数 | 定义时，1 次 |
| `decorator` | 被装饰的函数 | 定义时，1 次 |
| `wrapper` | 实际调用参数 | 每次调用 |

> [!WARNING] 只重试该重试的
> 写成 `on=(Exception,)` 会连参数错误也重试三遍。另外，扣款、下发跳闸命令这类**不是幂等的操作**，超时不代表没执行，不能直接套重试。

## 三、叠加顺序

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 2：两个装饰器叠加时，自下而上包装，自上而下执行">
<rect class="b1" x="20" y="20" width="440" height="190" rx="10"/>
<text class="tb" x="36" y="38" dominant-baseline="middle">retry</text>
<rect class="b3" x="60" y="54" width="360" height="136" rx="10"/>
<text class="tb" x="76" y="72" dominant-baseline="middle">log</text>
<rect class="b2" x="150" y="96" width="180" height="66" rx="8"/>
<text class="tm" x="240" y="129" text-anchor="middle" dominant-baseline="middle">read_meter</text>
<text class="tm" x="480" y="50" dominant-baseline="middle">@retry</text>
<text class="tm" x="480" y="72" dominant-baseline="middle">@log</text>
<text class="tm" x="480" y="94" dominant-baseline="middle">def read_meter(): …</text>
<text class="t" x="480" y="130" dominant-baseline="middle">包装顺序：先 log，后 retry</text>
<text class="t" x="480" y="154" dominant-baseline="middle">执行顺序：先进 retry</text>
<text class="ta" x="480" y="178" dominant-baseline="middle">所以每次重试都会打一条日志</text>
</svg>
<figcaption>图 2：像穿衣服，先穿里面的；调用时先碰到外面的</figcaption>
</figure>

```python
def tag(name):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*a):
            print(f"进 {name}", end=" → ")
            result = func(*a)
            print(f"出 {name}", end=" → ")
            return result
        return wrapper
    return decorator

@tag("外")
@tag("内")
def core():
    print("执行", end=" → ")

core()
print("结束")
```

```output
进 外 → 进 内 → 执行 → 出 内 → 出 外 → 结束
```

记法：**离函数最近的先包**，所以最上面的在最外层、最先执行。写 Web 接口时，路由装饰器要放最上面，因为它登记的是「当时拿到的那个函数」；如果把鉴权放在它上面，登记进去的就是没有鉴权的版本。

## 四、标准库里现成的装饰器

| 装饰器 | 作用 | 提醒 |
| --- | --- | --- |
| `functools.cache` / `lru_cache` | 按参数缓存结果 | 参数必须可哈希；别用在方法上（见下） |
| `functools.cached_property` | 属性只算一次，存在实例上 | 对象数据变了要自己清 |
| `contextlib.contextmanager` | 把生成器变成 `with` 可用的对象 | 见[异常与上下文管理器](#/core/exception) |
| `dataclasses.dataclass` | 自动生成 `__init__` 等 | 见[类与属性](#/oop/class) |
| `staticmethod` / `classmethod` / `property` | 改变方法的绑定方式 | 见[特殊方法与描述符](#/oop/protocol) |

## 例子：缓存让斐波那契从 21891 次变成 21 次

```python
calls = 0

def fib_slow(n):
    global calls
    calls += 1
    return n if n < 2 else fib_slow(n - 1) + fib_slow(n - 2)

print(fib_slow(20), calls)

@functools.lru_cache(maxsize=None)
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)

print(fib(20), fib.cache_info())
```

```output
6765 21891
6765 CacheInfo(hits=18, misses=21, maxsize=None, currsize=21)
```

`misses=21` 表示 `fib(0)` 到 `fib(20)` 每个只真正算了一次；`hits=18` 是重复请求直接从缓存拿的次数。注意函数体里的 `fib` 指向的是**装饰后的版本**，所以递归调用也走缓存。

三个使用条件：结果只由参数决定；参数可哈希；要么参数种类有限，要么设置 `maxsize`。查数据库的函数用它，会一直返回旧数据。

> [!CAUTION] 别把 lru_cache 用在实例方法上
> `self` 也是参数，会被缓存引用，对象永远不会被回收。改用 `cached_property`，或者把计算抽成模块级函数。

## 深化：用类写装饰器，以及装饰类

需要保存状态、提供额外方法时，用类更清楚。只要实例可调用（有 `__call__`）就能当包装函数：

```python
class CountCalls:
    def __init__(self, func):
        functools.update_wrapper(self, func)
        self.func, self.count = func, 0
    def __call__(self, *args, **kwargs):
        self.count += 1
        return self.func(*args, **kwargs)

@CountCalls
def ping(): return "pong"

ping(); ping()
print(ping.count, ping.__name__)
```

```output
2 ping
```

装饰器收的也可以是类，而且不一定要包装，**登记一下原样返回**同样常见。插件注册就是这么做的：

```python
HANDLERS = {}

def handler(kind):
    def register(cls):
        HANDLERS[kind] = cls
        return cls               # 原样返回，不包装
    return register

@handler("modbus")
class ModbusHandler: ...

@handler("mqtt")
class MqttHandler: ...

print({k: v.__name__ for k, v in HANDLERS.items()})
```

```output
{'modbus': 'ModbusHandler', 'mqtt': 'MqttHandler'}
```

这相当于 Spring 里按注解收集 Bean，但有个前提：**那个模块必须被导入过**，装饰器才会执行。

## 常见坑

- **`wrapper` 忘了返回结果**：被装饰的函数突然全返回 `None`。
- **`@retry` 和 `@retry()` 混用**：带参数版本少写括号，函数会被当成 `times` 传进去，调用时报奇怪的错。
- **用普通装饰器包 `async def`**：`func()` 只得到协程对象，计时是 0，异常也抓不到。包装函数也要写成 `async def` 并 `await`。
- **在装饰器外层做重活**：它在导入时执行，读配置、连数据库都会拖慢启动，还会让测试难写。
- **一个函数叠五六个装饰器**：出错时很难看出是哪层改了行为。超过三个就考虑写成显式调用。

## 自测题

> [!QUESTION] `@a` 写在 `@b` 上面，展开是 `a(b(f))` 还是 `b(a(f))`？
> 是 `a(b(f))`。离函数近的 `b` 先包，`a` 在最外层，调用时先进 `a`。

> [!QUESTION] `functools.wraps` 具体做了什么？
> 把原函数的 `__name__`、`__doc__`、`__module__`、`__annotations__` 等拷到包装函数上，并设置 `__wrapped__` 指向原函数。`inspect.signature` 会顺着 `__wrapped__` 找到真实签名，框架靠它识别参数。

> [!QUESTION] 带参数的装饰器为什么要三层函数？
> 三层分别接收三样东西：配置参数、被装饰的函数、每次调用的参数。它们出现的时间不同，前两层在定义时各执行一次，第三层每次调用都执行。

> [!QUESTION] `fib(20)` 的 `misses` 为什么是 21？
> 参数从 0 到 20 共 21 种，每种第一次遇到时要真正计算一次，记为未命中；之后再遇到都从缓存返回。

> [!QUESTION] 给「下发远程跳闸命令」加自动重试，有什么风险？
> 超时可能是命令已执行、只是回复丢了，重试会重复执行。应该先让操作幂等，例如带唯一命令号由设备端去重，或者超时后先查询状态再决定。
