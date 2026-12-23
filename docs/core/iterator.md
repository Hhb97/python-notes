---
level: 进阶
tags: [迭代器, 生成器, yield, itertools]
summary: for 循环背后的迭代协议，yield 如何暂停和恢复，以及怎样用生成器流水线处理放不进内存的文件。
---

# 迭代器与生成器

> [!ABSTRACT] 一句话版本
> - `for` 循环先调 `iter()` 拿迭代器，再反复 `next()`，直到 `StopIteration`。
> - 函数里有 `yield` 就是生成器：调用时不执行，要一个才算一个。
> - 迭代器**只能走一遍**，走完就空了；它换来的是固定的内存占用。

## 一、for 循环做了什么

```pycon
>>> it = iter([10, 20])          # 列表是可迭代对象，iter() 得到迭代器
>>> next(it), next(it)
(10, 20)
>>> next(it)
Traceback (most recent call last):
  ...
StopIteration
>>> next(it, "没了")              # 给默认值就不抛异常
'没了'
```

| | 可迭代对象 | 迭代器 |
| --- | --- | --- |
| 有什么方法 | `__iter__` | `__iter__` 和 `__next__` |
| 能遍历几次 | 每次给一个新迭代器，多次 | **一次** |
| 例子 | `list`、`dict`、`str`、`range` | 文件对象、`zip`、`map`、生成器 |
| Java 对应 | `Iterable` | `Iterator` |

自己写一个，相当于实现 `Iterable` 和 `Iterator` 两个接口；用生成器只要三行：

```python
class CountDown:
    def __init__(self, n): self.n = n
    def __iter__(self):            # 写成生成器，每次遍历都得到新的迭代器
        for i in range(self.n, 0, -1):
            yield i

c = CountDown(3)
print(list(c), list(c))            # 能遍历两次
```

```output
[3, 2, 1] [3, 2, 1]
```

## 二、yield：暂停与恢复

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 1：生成器在 yield 处暂停，每次 next 只往前走一步">
<text class="tb" x="20" y="50" dominant-baseline="middle">调用方</text>
<text class="tb" x="20" y="150" dominant-baseline="middle">生成器</text>
<rect class="b1" x="100" y="30" width="120" height="40" rx="6"/>
<text class="tm" x="160" y="50" text-anchor="middle" dominant-baseline="middle">next()</text>
<rect class="b2" x="100" y="130" width="120" height="40" rx="6"/>
<text class="t" x="160" y="150" text-anchor="middle" dominant-baseline="middle">运行到 yield 1</text>
<line class="l" x1="136" y1="70" x2="136" y2="130" marker-end="url(#arr)"/>
<line class="l" x1="184" y1="130" x2="184" y2="70" marker-end="url(#arr)"/>
<text class="ts" x="192" y="101" dominant-baseline="middle">得到 1</text>
<line class="ld" x1="220" y1="150" x2="258" y2="150"/>
<text class="ts" x="239" y="184" text-anchor="middle" dominant-baseline="middle">暂停</text>
<rect class="b1" x="258" y="30" width="120" height="40" rx="6"/>
<text class="tm" x="318" y="50" text-anchor="middle" dominant-baseline="middle">next()</text>
<rect class="b2" x="258" y="130" width="120" height="40" rx="6"/>
<text class="t" x="318" y="150" text-anchor="middle" dominant-baseline="middle">恢复，yield 2</text>
<line class="l" x1="294" y1="70" x2="294" y2="130" marker-end="url(#arr)"/>
<line class="l" x1="342" y1="130" x2="342" y2="70" marker-end="url(#arr)"/>
<text class="ts" x="350" y="101" dominant-baseline="middle">得到 2</text>
<line class="ld" x1="378" y1="150" x2="416" y2="150"/>
<text class="ts" x="397" y="184" text-anchor="middle" dominant-baseline="middle">暂停</text>
<rect class="b1" x="416" y="30" width="120" height="40" rx="6"/>
<text class="tm" x="476" y="50" text-anchor="middle" dominant-baseline="middle">next()</text>
<rect class="b2" x="416" y="130" width="120" height="40" rx="6"/>
<text class="t" x="476" y="150" text-anchor="middle" dominant-baseline="middle">恢复，yield 3</text>
<line class="l" x1="452" y1="70" x2="452" y2="130" marker-end="url(#arr)"/>
<line class="l" x1="500" y1="130" x2="500" y2="70" marker-end="url(#arr)"/>
<text class="ts" x="508" y="101" dominant-baseline="middle">得到 3</text>
<line class="ld" x1="536" y1="150" x2="574" y2="150"/>
<text class="ts" x="555" y="184" text-anchor="middle" dominant-baseline="middle">暂停</text>
<rect class="b1" x="574" y="30" width="120" height="40" rx="6"/>
<text class="tm" x="634" y="50" text-anchor="middle" dominant-baseline="middle">next()</text>
<rect class="b4" x="574" y="130" width="120" height="40" rx="6"/>
<text class="t" x="634" y="150" text-anchor="middle" dominant-baseline="middle">函数结束</text>
<line class="l" x1="610" y1="70" x2="610" y2="130" marker-end="url(#arr)"/>
<line class="l" x1="658" y1="130" x2="658" y2="70" marker-end="url(#arr)"/>
<text class="ts" x="666" y="101" dominant-baseline="middle">StopIteration</text>
</svg>
<figcaption>图 1：next 让它跑到下一个 yield 就停，局部变量都保留着</figcaption>
</figure>

```python
def gen():
    print("  开始")
    yield 1
    print("  恢复")
    yield 2
    print("  收尾")

g = gen()                 # 什么都没打印：函数体还没开始执行
print("已创建")
print(next(g))
print(next(g))
print(next(g, "结束"))
```

```output
已创建
  开始
1
  恢复
2
  收尾
结束
```

暂停时，局部变量和执行位置都保存在生成器对象里。这就是协程的雏形，`async/await` 最早也是在生成器上实现的，见 [asyncio](#/conc/asyncio)。

## 三、生成器流水线

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：流水线逐条拉取，内存里同一时刻只有一行">
<rect class="b" x="20" y="50" width="140" height="60" rx="8"/>
<text class="tb" x="90" y="70" text-anchor="middle" dominant-baseline="middle">文件</text>
<text class="ts" x="90" y="91" text-anchor="middle" dominant-baseline="middle">1000 万行</text>
<line class="l" x1="160" y1="70" x2="210" y2="70" marker-end="url(#arr)"/>
<line class="ld" x1="210" y1="94" x2="160" y2="94" marker-end="url(#arr)"/>
<rect class="b1" x="210" y="50" width="140" height="60" rx="8"/>
<text class="tb" x="280" y="70" text-anchor="middle" dominant-baseline="middle">parse</text>
<text class="ts" x="280" y="91" text-anchor="middle" dominant-baseline="middle">拆成字段</text>
<line class="l" x1="350" y1="70" x2="400" y2="70" marker-end="url(#arr)"/>
<line class="ld" x1="400" y1="94" x2="350" y2="94" marker-end="url(#arr)"/>
<rect class="b2" x="400" y="50" width="140" height="60" rx="8"/>
<text class="tb" x="470" y="70" text-anchor="middle" dominant-baseline="middle">valid</text>
<text class="ts" x="470" y="91" text-anchor="middle" dominant-baseline="middle">丢掉负数</text>
<line class="l" x1="540" y1="70" x2="590" y2="70" marker-end="url(#arr)"/>
<line class="ld" x1="590" y1="94" x2="540" y2="94" marker-end="url(#arr)"/>
<rect class="b3" x="590" y="50" width="140" height="60" rx="8"/>
<text class="tb" x="660" y="70" text-anchor="middle" dominant-baseline="middle">sum</text>
<text class="ts" x="660" y="91" text-anchor="middle" dominant-baseline="middle">累加</text>
<text class="ts" x="380" y="24" text-anchor="middle" dominant-baseline="middle">实线：数据一行一行往右流</text>
<text class="ts" x="380" y="140" text-anchor="middle" dominant-baseline="middle">虚线：由最右边的 sum 发起「要下一个」</text>
<text class="ta" x="380" y="168" text-anchor="middle" dominant-baseline="middle">没有人要，前面就什么都不做</text>
</svg>
<figcaption>图 2：由最后一环拉动，前面每次只处理一行</figcaption>
</figure>

```python
from pathlib import Path

Path("log.csv").write_text("M1,12.5\nM2,-1\nbad\nM1,7.5\n", encoding="utf-8")

def lines(path):
    with open(path, encoding="utf-8") as f:
        yield from (line.strip() for line in f)     # 文件对象本身就按行迭代

def parse(rows):
    for row in rows:
        meter, sep, text = row.partition(",")
        if sep:                                     # 没有逗号的坏行跳过
            yield meter, float(text)

def valid(records):
    return ((m, v) for m, v in records if v >= 0)

print(sum(v for _, v in valid(parse(lines("log.csv")))))
```

```output
20.0
```

每一步都只处理一条，文件 1 KB 和 10 GB 用的内存差不多。这和 Java 的 `Stream` 惰性求值是一回事，`sum` 就是终止操作。

用 `sys.getsizeof` 看看两种写法本身占多少：

```pycon
>>> import sys
>>> sys.getsizeof([x * x for x in range(100_000)]) > 800_000
True
>>> sys.getsizeof(x * x for x in range(100_000)) < 300
True
```

列表光存引用就要 80 万字节以上（还没算每个整数对象），生成器只有两百字节左右。

## 四、itertools 常用的几个

```pycon
>>> from itertools import batched, chain, groupby, islice, pairwise
>>> list(batched("ABCDE", 2))                   # 分批，3.12 起
[('A', 'B'), ('C', 'D'), ('E',)]
>>> list(chain([1, 2], [3]))                    # 首尾相接
[1, 2, 3]
>>> list(islice((n * n for n in range(10**9)), 3))   # 只取前 3 个，后面不算
[0, 1, 4]
>>> [b - a for a, b in pairwise([100, 103, 110])]    # 表底读数求差得到用量
[3, 7]
```

> [!WARNING] groupby 只合并相邻的
> 它和 SQL 的 `GROUP BY` 不同，碰到键变化就开新组。用之前要按同一个键排序，否则同一个键会出现多次。

```pycon
>>> data = ["A1", "B1", "A2"]
>>> [(k, list(g)) for k, g in groupby(data, key=lambda s: s[0])]
[('A', ['A1']), ('B', ['B1']), ('A', ['A2'])]
>>> [(k, list(g)) for k, g in groupby(sorted(data), key=lambda s: s[0])]
[('A', ['A1', 'A2']), ('B', ['B1'])]
```

## 例子：逐步看流水线怎么拉取

给前面的流水线加上打印，可以看到数据是「一条走到底」，不是「一层做完再做下一层」：

```python
def src():
    for x in (5, -1, 8):
        print(f"取 {x}", end="; ")
        yield x

def positive(xs):
    for x in xs:
        if x >= 0:
            print(f"留 {x}", end="; ")
            yield x

for x in positive(src()):
    print(f"用 {x}")
```

```output
取 5; 留 5; 用 5
取 -1; 取 8; 留 8; 用 8
```

| 步骤 | `for` 要一个 | `positive` | `src` |
| --- | --- | --- | --- |
| 1 | 要 | 要 | 给 5 |
| 2 | 得到 5，用掉 | 5 合格，交出，暂停 | 暂停 |
| 3 | 再要 | 要 | 给 -1 |
| 4 | 等待 | -1 不合格，**自己再要一次** | 给 8 |
| 5 | 得到 8，用掉 | 8 合格，交出，暂停 | 暂停 |
| 6 | 再要 | 要 | 结束，一路传出 `StopIteration` |

## 深化：迭代器耗尽与提前退出

迭代器走完就空了，再用不会报错，只会悄悄得到空结果：

```pycon
>>> nums = (n for n in [1, 2, 3])
>>> sum(nums), sum(nums)
(6, 0)
>>> z = zip("ab", [1, 2])
>>> list(z), list(z)
([('a', 1), ('b', 2)], [])
```

第二个求和得到 0，求平均值时就会变成除以零。**函数要对入参遍历两次，先 `list()` 一下**，或者要求调用方传可重复遍历的对象。

另一个问题是提前退出。`for` 循环 `break` 后，生成器停在 `yield` 上，里面的 `with open(...)` 还没退出。当生成器被回收或显式 `close()` 时，解释器会在暂停处抛出 `GeneratorExit`，`with` 和 `finally` 因此得以执行：

```python
def reader():
    try:
        yield 1
        yield 2
    finally:
        print("资源已释放")

r = reader()
next(r)
r.close()
```

```output
资源已释放
```

CPython 靠引用计数，生成器没人引用时会立刻关闭；但不要依赖这一点，重要资源用 `contextlib.closing(r)` 明确关闭。

## 常见坑

- **调用生成器函数后以为它已经执行**：`save_all(rows)` 如果含有 `yield`，不遍历它就什么都不会发生，也没有任何提示。
- **对同一个生成器用两次**：第二次是空的。
- **先 `len()` 再遍历**：生成器没有长度，`len` 会报 `TypeError`。
- **在生成器里 `return 列表`**：返回值被放进 `StopIteration`，`for` 拿不到。要逐个交出用 `yield from`。
- **把生成器存起来以后再用**：它依赖的文件或连接可能已经关闭，报 `I/O operation on closed file`。

## 自测题

> [!QUESTION] `range(10)` 是迭代器吗？
> 不是，它是可迭代对象，可以反复遍历，也支持 `len` 和下标。`next(range(10))` 会报 `TypeError`，要先 `iter()`。

> [!QUESTION] 例子里处理 -1 时，为什么没有打印「用」？
> `positive` 内部的 `for` 发现 -1 不合格，没有 `yield`，直接向 `src` 要了下一个。外层循环一直在等，直到拿到 8。

> [!QUESTION] `yield from xs` 和 `for x in xs: yield x` 有什么区别？
> 只向外产出数据时效果相同。`yield from` 还会把 `send`、`throw`、`close` 转交给子生成器，并能拿到它的返回值，所以委托给另一个生成器时应该用它。

> [!QUESTION] 为什么 10 GB 的文件用生成器处理不会占满内存？
> 文件对象按行迭代，每次只读一个缓冲块；流水线每个环节只持有当前这一条，处理完就可以回收。前提是中途没有 `list()`、`sorted()` 这类要收集全部数据的操作。

> [!QUESTION] 用 `groupby` 分组，同一个键出现了两组，是什么原因？
> 数据没有先按这个键排序，`groupby` 只合并相邻的相同键。先 `sorted(data, key=同一个函数)`，或者改用 `defaultdict(list)`，后者不需要排序。
