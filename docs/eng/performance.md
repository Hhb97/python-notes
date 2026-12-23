---
level: 进阶
tags: [性能, cProfile, timeit, 优化]
summary: 用 cProfile 找到真正慢的那一处，再按算法、数据结构、向量化的顺序优化，附一组本机实测数据。
---

# 性能：先测量，再优化

> [!ABSTRACT] 一句话版本
> - 不测量就优化，多半改错地方；先用 `cProfile` 找热点，再用 `timeit` 比写法。
> - 收益从大到小：换算法和数据结构 → 减少 I/O 次数 → 向量化 → 抠语法细节。
> - 数值循环要交给 NumPy，但**不要在 Python 里逐个遍历 NumPy 数组**，那更慢。

## 一、流程

<figure class="fig">
<svg viewBox="0 0 760 180" class="dg" role="img" aria-label="图 1：性能优化的循环：测量、定位、改一处、再测量">
<rect class="b1" x="20" y="40" width="150" height="60" rx="8"/>
<text class="tb" x="95" y="60" text-anchor="middle" dominant-baseline="middle">测量</text>
<text class="ts" x="95" y="81" text-anchor="middle" dominant-baseline="middle">有数字才算慢</text>
<line class="l" x1="170" y1="70" x2="210" y2="70" marker-end="url(#arr)"/>
<rect class="b3" x="210" y="40" width="150" height="60" rx="8"/>
<text class="tb" x="285" y="60" text-anchor="middle" dominant-baseline="middle">定位</text>
<text class="ts" x="285" y="81" text-anchor="middle" dominant-baseline="middle">找最耗时的一处</text>
<line class="l" x1="360" y1="70" x2="400" y2="70" marker-end="url(#arr)"/>
<rect class="b2" x="400" y="40" width="150" height="60" rx="8"/>
<text class="tb" x="475" y="60" text-anchor="middle" dominant-baseline="middle">改一处</text>
<text class="ts" x="475" y="81" text-anchor="middle" dominant-baseline="middle">先换算法和结构</text>
<line class="l" x1="550" y1="70" x2="590" y2="70" marker-end="url(#arr)"/>
<rect class="b1" x="590" y="40" width="150" height="60" rx="8"/>
<text class="tb" x="665" y="60" text-anchor="middle" dominant-baseline="middle">再测量</text>
<text class="ts" x="665" y="81" text-anchor="middle" dominant-baseline="middle">没变快就撤回</text>
<line class="l" x1="665" y1="100" x2="665" y2="146"/>
<line class="l" x1="665" y1="146" x2="95" y2="146"/>
<line class="l" x1="95" y1="146" x2="95" y2="100" marker-end="url(#arr)"/>
<text class="ta" x="380" y="132" text-anchor="middle" dominant-baseline="middle">达到目标就停</text>
</svg>
<figcaption>图 1：每次只改一处，用数字决定留还是撤</figcaption>
</figure>

先定目标，例如「导入 10 万行在 5 秒以内」。达到就停，剩下的时间去做别的。

## 二、用 cProfile 找热点

```python
import cProfile, io, pstats

def load(n):
    return [f"M{i % 500},{i}" for i in range(n)]

def is_known(meter, known):
    return meter in known                       # known 是列表：O(n)

def process(rows, known):
    total = 0
    for row in rows:
        meter, v = row.split(",")
        if is_known(meter, known):
            total += int(v)
    return total

def profile(fn, *args):
    pr = cProfile.Profile()
    result = pr.runcall(fn, *args)
    st = pstats.Stats(pr, stream=io.StringIO())
    top = max(st.stats.items(), key=lambda kv: kv[1][2])     # 自身耗时最大的函数
    return result, top[0][2], top[1][0]

rows = load(20_000)
known_list = [f"M{i}" for i in range(500)]
print(profile(process, rows, known_list))
```

```output
(199990000, 'is_known', 20000)
```

热点是 `is_known`，被调用 20000 次。命令行上更常用的方式是：

```bash
python -m cProfile -s cumulative app.py     # 按累计耗时排序
python -m cProfile -o out.prof app.py       # 存成文件，用 snakeviz 看图
py-spy top --pid 12345                      # 第三方工具：直接看正在运行的进程，不用改代码
```

读报告时看两列：`tottime` 是函数**自身**的耗时，`cumtime` 包含它调用的函数。从 `cumtime` 找到慢的那条路径，再用 `tottime` 找到真正干活的那个函数。

> [!NOTE] cProfile 有开销
> 它给每次函数调用都加了记录，会夸大「调用很多次的小函数」的占比。它适合找方向，最后的结论用 `timeit` 或真实数据计时确认。

## 三、优化的优先级

### 1. 换算法和数据结构

把 `known` 换成集合，查找从平均 O(n) 变成 O(1)：

```pycon
>>> known_set = set(known_list)
>>> process(rows, known_set) == process(rows, known_list)      # 先确认结果没变
True
>>> import timeit
>>> slow = min(timeit.repeat(lambda: process(rows, known_list), number=1, repeat=3))
>>> fast = min(timeit.repeat(lambda: process(rows, known_set), number=1, repeat=3))
>>> slow > fast * 5
True
```

本机单独测查找：2 万个元素里查 2000 次，列表 96 毫秒，集合 0.05 毫秒，差了近两千倍。数据越大差距越大，这是任何语法技巧都比不了的。

### 2. 减少 I/O 次数

循环里逐条查库是最常见的慢接口原因。1000 次查询，每次往返 1 毫秒，光网络就 1 秒。改成一次批量查询，或 `executemany` 批量写入。

### 3. 把循环交给 C

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 2：计算一百万个数平方和，四种写法的实测耗时">
<text class="t" x="170" y="35" text-anchor="end" dominant-baseline="middle">for 循环累加</text>
<rect class="b" x="184" y="20" width="266" height="30"/>
<text class="tb" x="460" y="35" dominant-baseline="middle">15.2 ms</text>
<text class="t" x="170" y="85" text-anchor="end" dominant-baseline="middle">sum + 生成器</text>
<rect class="b4" x="184" y="70" width="456.8" height="30"/>
<text class="tb" x="650.8" y="85" dominant-baseline="middle">26.1 ms</text>
<text class="t" x="170" y="135" text-anchor="end" dominant-baseline="middle">NumPy：(a*a).sum()</text>
<rect class="b2" x="184" y="120" width="37.8" height="30"/>
<text class="tb" x="231.8" y="135" dominant-baseline="middle">2.2 ms</text>
<text class="t" x="170" y="185" text-anchor="end" dominant-baseline="middle">NumPy：a @ a</text>
<rect class="b3" x="184" y="170" width="3" height="30"/>
<text class="tb" x="197" y="185" dominant-baseline="middle">0.14 ms</text>
<text class="ts" x="184" y="220" dominant-baseline="middle">同一台机器，取 5 次中最快的一次</text>
</svg>
<figcaption>图 2：换成 NumPy 才有数量级的变化，sum 加生成器反而更慢</figcaption>
</figure>

同样是一百万个数求平方和，NumPy 的点积比 `for` 循环快约 100 倍。注意 `sum` 加生成器**反而比 `for` 慢**，因为每个元素都要恢复一次生成器。「写得更短就更快」没有依据，要测。

### 4. 最后才是语法细节

| 写法 | 快的 | 慢的 | 本机实测 |
| --- | --- | --- | --- |
| 拼接 2 万段字符串 | `"".join(parts)` | `obj.s += x` | 1.0 ms 对 14.7 ms |
| 从头部取 5 万个元素 | `deque.popleft()` | `list.pop(0)` | 1.0 ms 对 2034 ms |
| 遍历 NumPy 数组 | 向量化运算 | `for x in arr` | 0.14 ms 对 70 ms |

最后一行要特别注意：遍历 NumPy 数组比遍历普通列表（15 毫秒）还慢好几倍，因为每取一个元素都要临时包装成 Python 对象。用了 NumPy 却保留 `for`，是两头不讨好。

## 四、用 timeit 正确比较

```bash
python -m timeit -s "xs = list(range(1000))" "sum(xs)"
```

- `-s` 里放准备工作，不计入时间；
- 它会自动决定重复多少次；
- 多次测量取**最小值**，不取平均。偏大的那几次是被别的进程干扰，最小值最接近代码本身的速度。

## 例子：一个慢脚本的优化过程

需求：10 万行读数，每行算 `功率 = 电压 × 电流`。用 pandas，四种写法结果相同：

| 写法 | 本机耗时 | 相对最快 |
| --- | --- | --- |
| `for _, r in df.iterrows()` | 955 ms | 约 12000 倍 |
| `df.apply(..., axis=1)` | 300 ms | 约 3700 倍 |
| `for r in df.itertuples()` | 27 ms | 约 340 倍 |
| `df["v"] * df["a"]` | 0.08 ms | 1 |

```python
import numpy as np, pandas as pd

rng = np.random.default_rng(0)
df = pd.DataFrame({"v": rng.uniform(200, 240, 1000), "a": rng.uniform(0, 10, 1000)})

by_rows = [r["v"] * r["a"] for _, r in df.iterrows()]
by_col = df["v"] * df["a"]
print(np.allclose(by_rows, by_col))              # 先证明结果一致，再谈快慢
```

```output
True
```

差距来自哪里：

1. `iterrows` 每行都新建一个 `Series` 对象，还要统一各列类型；
2. `apply(axis=1)` 省了一部分，但每行仍要调用一次 Python 函数；
3. `itertuples` 只建轻量的元组；
4. 整列相乘是**一次**调用，循环在 C 里跑，数据还是连续存放的。

如果逻辑确实写不成整列运算，至少把 `iterrows` 换成 `itertuples`，改动很小，就能快几十倍。

## 深化：为什么纯 Python 循环慢

`total += x * x` 在 Java 里 JIT 之后是几条机器指令。CPython 执行同一句，每轮都要取字节码、检查两边类型、为结果分配新对象、调整[引用计数](#/deep/memory)。

3.11 起的自适应解释器会记录每处操作常见的类型，把通用指令替换成专用版本，例如「两个浮点数相乘」，省去一部分类型检查。所以升级版本往往是成本最低的优化。3.13 起还有实验性的 JIT，默认不开启。

纯计算仍然不够快时，按这个顺序考虑：有没有现成的库（NumPy、Polars）→ Numba 给数值函数加一个装饰器 → 用 Cython 或 Rust（PyO3）重写热点 → [多进程](#/conc/gil)。最后一项放在后面，因为它只能带来核数倍的提升，前面几项常常是几十倍。

## 常见坑

- **凭感觉优化**：花半天改了只占 1% 时间的函数。
- **用很小的数据测**：100 行时看不出 O(n²)，上线 10 万行才爆发。
- **优化后没有验证结果一致**：快了，但算错了。
- **把 DataFrame 逐行追加**：每次都复制整张表，O(n²)。先收集到列表，最后一次性构造。
- **为了快牺牲可读性，却没有留下测量数据**：后来的人不敢改，也不知道当初为什么这样写。

## 自测题

> [!QUESTION] `tottime` 很小但 `cumtime` 很大，说明什么？
> 这个函数自己没做什么，时间花在它调用的函数里。顺着调用关系往下找 `tottime` 大的那个。

> [!QUESTION] 为什么计时取最小值而不是平均值？
> 代码本身的耗时基本固定，干扰只会让它变慢，不会变快。最小值受干扰最少，最能代表代码的真实速度。但评估线上体验时，要看 P95、P99 这类分位数。

> [!QUESTION] 把列表换成 NumPy 数组，但保留 `for` 循环，会更快吗？
> 会更慢。每次取元素都要把 C 里的数值包装成 Python 对象，本机实测比遍历普通列表慢 4 倍以上。要写成整个数组一起运算。

> [!QUESTION] 例子里 `iterrows` 改成 `itertuples` 为什么能快几十倍？
> `iterrows` 每行构造一个 `Series`，包含索引、类型推断等开销；`itertuples` 只构造一个具名元组，按位置取值，对象轻得多。

> [!QUESTION] 接口慢，`cProfile` 显示大部分时间在 `recv` 上，该怎么办？
> 时间花在等网络或数据库，优化 Python 代码没有用。应该减少往返次数（批量查询、加缓存）、给慢 SQL 加索引，或者把互不依赖的请求改成并发。
