---
level: 深入
tags: [引用计数, 垃圾回收, 弱引用, 内存泄漏]
summary: 对象什么时候被释放，循环引用怎么处理，如何用 tracemalloc 找到常驻进程越跑越大的原因。
---

# 内存管理：引用计数与垃圾回收

> [!ABSTRACT] 一句话版本
> - CPython 以**引用计数**为主：计数归零立即释放，不用等垃圾回收。
> - 循环引用计数永远不会归零，由分代的循环回收器定期清理。
> - 所谓「内存泄漏」，多半是全局容器、缓存或闭包还握着引用；用 `tracemalloc` 找。

## 一、引用计数

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：引用计数随赋值、传参、删除变化，归零立即回收">
<rect class="b1" x="16" y="40" width="108" height="34" rx="6"/>
<text class="tm" x="70" y="57" text-anchor="middle" dominant-baseline="middle">a = []</text>
<text class="ts" x="70" y="92" text-anchor="middle" dominant-baseline="middle">a 指向它</text>
<rect class="b2" x="45" y="112" width="50" height="44" rx="8"/>
<text class="th" x="70" y="134" text-anchor="middle" dominant-baseline="middle">1</text>
<line class="l" x1="95" y1="134" x2="169" y2="134" marker-end="url(#arr)"/>
<rect class="b1" x="140" y="40" width="108" height="34" rx="6"/>
<text class="tm" x="194" y="57" text-anchor="middle" dominant-baseline="middle">b = a</text>
<text class="ts" x="194" y="92" text-anchor="middle" dominant-baseline="middle">a、b 都指向它</text>
<rect class="b2" x="169" y="112" width="50" height="44" rx="8"/>
<text class="th" x="194" y="134" text-anchor="middle" dominant-baseline="middle">2</text>
<line class="l" x1="219" y1="134" x2="293" y2="134" marker-end="url(#arr)"/>
<rect class="b1" x="264" y="40" width="108" height="34" rx="6"/>
<text class="tm" x="318" y="57" text-anchor="middle" dominant-baseline="middle">box = [a]</text>
<text class="ts" x="318" y="92" text-anchor="middle" dominant-baseline="middle">列表里也有一份</text>
<rect class="b2" x="293" y="112" width="50" height="44" rx="8"/>
<text class="th" x="318" y="134" text-anchor="middle" dominant-baseline="middle">3</text>
<line class="l" x1="343" y1="134" x2="417" y2="134" marker-end="url(#arr)"/>
<rect class="b1" x="388" y="40" width="108" height="34" rx="6"/>
<text class="tm" x="442" y="57" text-anchor="middle" dominant-baseline="middle">del a</text>
<text class="ts" x="442" y="92" text-anchor="middle" dominant-baseline="middle">少一个名字</text>
<rect class="b3" x="417" y="112" width="50" height="44" rx="8"/>
<text class="th" x="442" y="134" text-anchor="middle" dominant-baseline="middle">2</text>
<line class="l" x1="467" y1="134" x2="541" y2="134" marker-end="url(#arr)"/>
<rect class="b1" x="512" y="40" width="108" height="34" rx="6"/>
<text class="tm" x="566" y="57" text-anchor="middle" dominant-baseline="middle">b = None</text>
<text class="ts" x="566" y="92" text-anchor="middle" dominant-baseline="middle">又少一个</text>
<rect class="b3" x="541" y="112" width="50" height="44" rx="8"/>
<text class="th" x="566" y="134" text-anchor="middle" dominant-baseline="middle">1</text>
<line class="l" x1="591" y1="134" x2="665" y2="134" marker-end="url(#arr)"/>
<rect class="b1" x="636" y="40" width="108" height="34" rx="6"/>
<text class="tm" x="690" y="57" text-anchor="middle" dominant-baseline="middle">box.clear()</text>
<text class="ts" x="690" y="92" text-anchor="middle" dominant-baseline="middle">没人引用了</text>
<rect class="b4" x="665" y="112" width="50" height="44" rx="8"/>
<text class="th" x="690" y="134" text-anchor="middle" dominant-baseline="middle">0</text>
<text class="ta" x="686" y="182" text-anchor="middle" dominant-baseline="middle">立即释放</text>
<text class="ts" x="20" y="182" dominant-baseline="middle">方块里是引用计数</text>
</svg>
<figcaption>图 1：每多一处引用加一，少一处减一，到 0 立刻释放</figcaption>
</figure>

```pycon
>>> import sys
>>> a = []
>>> sys.getrefcount(a)          # 比实际多 1，因为传参时临时多了一个引用
2
>>> b = a; box = [a]
>>> sys.getrefcount(a)
4
>>> del b; box.clear()
>>> sys.getrefcount(a)
2
```

`del` 删除的是**名字**，不是对象。对象是否释放，只看还有没有别的引用。

归零就释放，时机是确定的，这点和 Java 完全不同：

```python
class Conn:
    def __init__(self, name): self.name = name
    def __del__(self): print(f"{self.name} 被回收")

def use():
    c = Conn("局部连接")
    print("函数里")

use()
print("函数返回后")
```

```output
函数里
局部连接 被回收
函数返回后
```

尽管如此，也不要靠它关闭文件和连接：只要有一处意外的引用（例如异常对象里的堆栈），释放就会推迟；其他 Python 实现也不保证立即回收。资源一律用 `with`。

## 二、循环引用与分代回收

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 2：两个对象互相引用，外部引用删除后计数仍为 1，由循环垃圾回收器处理">
<rect class="b1" x="40" y="30" width="80" height="36" rx="6"/>
<text class="tb" x="80" y="48" text-anchor="middle" dominant-baseline="middle">a</text>
<rect class="b1" x="40" y="150" width="80" height="36" rx="6"/>
<text class="tb" x="80" y="168" text-anchor="middle" dominant-baseline="middle">b</text>
<rect class="b2" x="220" y="18" width="150" height="60" rx="8"/>
<text class="tb" x="295" y="38" text-anchor="middle" dominant-baseline="middle">节点 A</text>
<text class="ts" x="295" y="59" text-anchor="middle" dominant-baseline="middle">计数 2 → 1</text>
<rect class="b2" x="220" y="138" width="150" height="60" rx="8"/>
<text class="tb" x="295" y="158" text-anchor="middle" dominant-baseline="middle">节点 B</text>
<text class="ts" x="295" y="179" text-anchor="middle" dominant-baseline="middle">计数 2 → 1</text>
<line class="ld" x1="120" y1="48" x2="220" y2="48" marker-end="url(#arr)"/>
<line class="ld" x1="120" y1="168" x2="220" y2="168" marker-end="url(#arr)"/>
<line class="l" x1="270" y1="78" x2="270" y2="138" marker-end="url(#arr)"/>
<line class="l" x1="320" y1="138" x2="320" y2="78" marker-end="url(#arr)"/>
<text class="ts" x="170" y="36" text-anchor="middle" dominant-baseline="middle">del a</text>
<text class="ts" x="170" y="156" text-anchor="middle" dominant-baseline="middle">del b</text>
<text class="tm" x="256" y="108" text-anchor="end" dominant-baseline="middle">peer</text>
<text class="tm" x="334" y="108" dominant-baseline="middle">peer</text>
<rect class="nf" x="440" y="40" width="300" height="140" rx="8"/>
<text class="t" x="456" y="64" dominant-baseline="middle">① 复制每个对象的计数</text>
<text class="t" x="456" y="95" dominant-baseline="middle">② 减去组内互相引用的次数</text>
<text class="t" x="456" y="126" dominant-baseline="middle">③ 还大于 0：外部在用，保留</text>
<text class="t" x="456" y="157" dominant-baseline="middle">④ 等于 0 且不可达：整组回收</text>
</svg>
<figcaption>图 2：删掉外部名字后，两个节点仍互相撑着对方的计数</figcaption>
</figure>

```python
import gc, weakref

class Node:
    def __init__(self): self.peer = None

gc.disable()                                # 先关掉自动回收，便于观察
x, y = Node(), Node()
x.peer, y.peer = y, x
probe = weakref.ref(x)                      # 弱引用：能观察，但不增加计数

del x, y
print("删除名字后还活着：", probe() is not None)
gc.collect()
print("回收后还活着：", probe() is not None)
gc.enable()
```

```output
删除名字后还活着： True
回收后还活着： False
```

循环回收器只需要关注**容器类对象**（列表、字典、实例等），整数和字符串不可能形成循环。它把对象分代：新对象检查得频繁，活过几轮的检查得少，依据是大多数对象很快就没用了。Java 的分代思想相同，但 Java 靠它回收**所有**对象，CPython 只用它补引用计数的漏洞。

| | CPython | JVM（HotSpot） |
| --- | --- | --- |
| 主要机制 | 引用计数 | 可达性分析 |
| 释放时机 | 归零立即释放 | 等下一次 GC |
| 循环引用 | 额外的循环回收器 | 天然能处理 |
| 平时开销 | 每次赋值都要改计数 | 写屏障，另有停顿 |
| 对象移动、内存整理 | 不移动 | 会移动压缩 |
| 堆上限 | 没有，一直涨到系统限制 | `-Xmx` |

最后一行在容器里很要紧：没有 `-Xmx`，超出限制直接被系统杀掉（OOMKilled），应用日志里什么都没有。

## 三、弱引用：不想拖住别人

缓存、观察者、父子互相引用的场景，用弱引用避免把对象一直留着：

```python
class Report: ...

cache = weakref.WeakValueDictionary()
r = Report()
cache["12月"] = r
print("12月" in cache, len(cache))
del r                            # 最后一个强引用没了，缓存项自动消失
print("12月" in cache, len(cache))
```

```output
True 1
False 0
```

`int`、`str`、`tuple`、`list`、`dict` 不支持弱引用，自定义类默认支持（写了 `__slots__` 就要加上 `__weakref__`，`dataclass` 用 `weakref_slot=True`）。

## 四、对象有多大

```python
class Plain:
    def __init__(self): self.a, self.b = 1, 2

class Slim:
    __slots__ = ("a", "b")
    def __init__(self): self.a, self.b = 1, 2

import tracemalloc

def cost(cls, n=10_000):
    tracemalloc.start()
    keep = [cls() for _ in range(n)]
    size = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    return size / n

plain, slim = cost(Plain), cost(Slim)
print("slots 更省：", slim < plain, "| 省掉三成以上：", slim < plain * 0.7)
print(hasattr(Slim(), "__dict__"), sys.getsizeof([]) , sys.getsizeof([[0] * 1000]))
```

```output
slots 更省： True | 省掉三成以上： True
False 56 64
```

`sys.getsizeof` 只算对象**自己**，不算它引用的东西。那个装了一千个元素的列表，外层只显示 64 字节。要看真实占用，用 `tracemalloc`，或者 pandas 的 `df.memory_usage(deep=True)`。

`__slots__` 的代价是不能再随意加属性。实例有几十万个时才值得用；数量再大，应该考虑 [NumPy](#/app/numpy) 按列存储。

## 例子：找出常驻进程的内存泄漏

一个服务越跑内存越大。做法是在两个时间点各拍一次快照，看差在哪一行：

```python
# 文件：service.py
HISTORY = []

def handle(i):
    data = bytes(1000)              # 每次请求的数据
    HISTORY.append(data)            # 忘了清理
    return len(data)
```

```python
import tracemalloc, service

tracemalloc.start()
service.handle(0)                                  # 预热，排除首次初始化
before = tracemalloc.take_snapshot()
for i in range(1000):
    service.handle(i)
gc.collect()                                       # 排除只是还没回收的
after = tracemalloc.take_snapshot()
tracemalloc.stop()

top = after.compare_to(before, "lineno")[0]
print(top.traceback[0].filename.endswith("service.py"), "第", top.traceback[0].lineno, "行")
print("增加", top.count_diff, "个对象，约", round(top.size_diff / 1e6, 1), "MB")
```

```output
True 第 5 行
增加 1000 个对象，约 1.0 MB
```

| 步骤 | 目的 |
| --- | --- |
| 预热后再拍第一张 | 排除导入、建连接池等一次性开销 |
| 执行 N 次同样的操作 | 真正的泄漏会随次数成比例增长 |
| 比较前 `gc.collect()` | 排除循环引用中「还没来得及回收」的部分 |
| 看 `count_diff` 是否约等于 N | 每次请求恰好留下一个，几乎可以确定 |

它指出的是**在哪里分配**，不是谁在引用。知道了是哪种对象，再用 `gc.get_referrers(obj)` 找出谁握着它，这里是 `HISTORY`。修法是改成 `deque(maxlen=100)`，或者干脆不存。

线上不方便改代码时，可以用 `memray attach` 之类的工具连到进程上看。

## 深化：为什么释放了，进程占用却没下降

小对象（512 字节以内）由 CPython 自己的分配器管理：先向系统申请一大块（arena，64 位系统上为 1 MB），切成 16 KB 的内存池，每个池只放同一种大小的对象。

一整块 arena 里**所有**对象都释放了，才会还给系统。只要剩一个小对象，这 1 MB 就还不回去，但可以被后续的新对象复用。所以：

- 处理一次大文件后，内存涨到 2 GB 又停在 1.2 GB，**不一定是泄漏**。重复执行几次，如果稳定在 1.2 GB，就是碎片；一直往上涨，才是泄漏。
- 偶尔要做一次吃内存的任务，放进子进程执行，退出时全部归还系统。
- Web 服务可以让工作进程处理一定数量的请求后自动重启，例如 gunicorn 的 `--max-requests`。这是缓解，不能代替查原因。

## 常见坑

- **用可变默认参数或类属性攒数据**：和全局列表一样，永远不会释放。
- **`lru_cache(maxsize=None)` 加无限种参数**：就是一个只增不减的字典。
- **长期保存异常对象**：`e.__traceback__` 引用了整条调用栈的局部变量，里面可能有大对象。
- **频繁手动 `gc.collect()`**：每次都是全量扫描，会让延迟变差。只在测量或确有依据时用。
- **`__del__` 里做重要的事**：解释器退出时不保证执行，里面抛出的异常也只是打印一下。

## 自测题

> [!QUESTION] `del x` 之后对象一定被释放吗？
> 不一定。它只删除名字 `x`，让计数减一。还有其他引用时，对象继续存在；归零才释放。

> [!QUESTION] 为什么有了引用计数还需要垃圾回收器？
> 两个对象互相引用时，外部已经用不到它们，计数却都停在 1，永远不会归零。循环回收器专门找出这种「只被彼此引用」的一组对象。

> [!QUESTION] `sys.getrefcount(a)` 为什么比预期多 1？
> 调用函数时，参数本身也是一个引用。所以只有名字 `a` 指向对象时，结果是 2。

> [!QUESTION] 例子里为什么要先预热一次再拍快照？
> 第一次执行会触发模块导入、缓存建立等一次性分配。不排除它们，对比结果里会混进大量和泄漏无关的内容。

> [!QUESTION] 处理完大文件后内存没降回去，怎么判断是不是泄漏？
> 重复执行同样的任务。占用稳定在某个值，说明是分配器保留的内存，会被复用；每次都增加一截，才是泄漏，再用快照对比定位。
