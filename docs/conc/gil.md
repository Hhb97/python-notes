---
level: 进阶
tags: [GIL, 线程池, 多进程, 线程安全]
summary: GIL 锁住了什么、没锁住什么，用实测数据看线程和进程各适合什么任务，以及进程池的真实开销。
---

# GIL：线程、进程怎么选

> [!ABSTRACT] 一句话版本
> - 默认构建的 CPython 里，同一时刻只有一个线程在执行 Python 字节码。
> - 等 I/O 时会释放 GIL，所以**线程适合等待，不适合计算**；纯计算用多进程或 C 扩展。
> - 有 GIL 不等于线程安全：`x += 1` 是好几步，仍然要加锁。

## 一、GIL 是什么

GIL（全局解释器锁）保护的是解释器自己的内部状态，最主要的是每个对象的[引用计数](#/deep/memory)。如果两个线程同时改同一个计数，对象可能被提前释放。加一把大锁最简单，单线程也最快，代价就是多线程用不满多核。

<figure class="fig">
<svg viewBox="0 0 760 250" class="dg" role="img" aria-label="图 1：两个线程做计算与做 I/O 时持有 GIL 的时间线对比">
<text class="tb" x="20" y="20" dominant-baseline="middle">做计算：任何时刻只有一个线程在跑</text>
<text class="t" x="20" y="49" dominant-baseline="middle">线程 1</text>
<rect class="b2" x="90" y="36" width="78" height="26"/>
<text class="ts" x="129" y="49" text-anchor="middle" dominant-baseline="middle">持有 GIL</text>
<rect class="b" x="168" y="36" width="78" height="26"/>
<text class="ts" x="207" y="49" text-anchor="middle" dominant-baseline="middle">等待</text>
<rect class="b2" x="246" y="36" width="78" height="26"/>
<text class="ts" x="285" y="49" text-anchor="middle" dominant-baseline="middle">持有 GIL</text>
<rect class="b" x="324" y="36" width="78" height="26"/>
<text class="ts" x="363" y="49" text-anchor="middle" dominant-baseline="middle">等待</text>
<rect class="b2" x="402" y="36" width="78" height="26"/>
<text class="ts" x="441" y="49" text-anchor="middle" dominant-baseline="middle">持有 GIL</text>
<rect class="b" x="480" y="36" width="78" height="26"/>
<text class="ts" x="519" y="49" text-anchor="middle" dominant-baseline="middle">等待</text>
<rect class="b2" x="558" y="36" width="78" height="26"/>
<text class="ts" x="597" y="49" text-anchor="middle" dominant-baseline="middle">持有 GIL</text>
<rect class="b" x="636" y="36" width="78" height="26"/>
<text class="ts" x="675" y="49" text-anchor="middle" dominant-baseline="middle">等待</text>
<text class="t" x="20" y="85" dominant-baseline="middle">线程 2</text>
<rect class="b" x="90" y="72" width="78" height="26"/>
<text class="ts" x="129" y="85" text-anchor="middle" dominant-baseline="middle">等待</text>
<rect class="b2" x="168" y="72" width="78" height="26"/>
<text class="ts" x="207" y="85" text-anchor="middle" dominant-baseline="middle">持有 GIL</text>
<rect class="b" x="246" y="72" width="78" height="26"/>
<text class="ts" x="285" y="85" text-anchor="middle" dominant-baseline="middle">等待</text>
<rect class="b2" x="324" y="72" width="78" height="26"/>
<text class="ts" x="363" y="85" text-anchor="middle" dominant-baseline="middle">持有 GIL</text>
<rect class="b" x="402" y="72" width="78" height="26"/>
<text class="ts" x="441" y="85" text-anchor="middle" dominant-baseline="middle">等待</text>
<rect class="b2" x="480" y="72" width="78" height="26"/>
<text class="ts" x="519" y="85" text-anchor="middle" dominant-baseline="middle">持有 GIL</text>
<rect class="b" x="558" y="72" width="78" height="26"/>
<text class="ts" x="597" y="85" text-anchor="middle" dominant-baseline="middle">等待</text>
<rect class="b2" x="636" y="72" width="78" height="26"/>
<text class="ts" x="675" y="85" text-anchor="middle" dominant-baseline="middle">持有 GIL</text>
<text class="tb" x="20" y="134" dominant-baseline="middle">做 I/O：等待时释放 GIL，等待可以重叠</text>
<text class="t" x="20" y="163" dominant-baseline="middle">线程 1</text>
<rect class="b2" x="90" y="150" width="70" height="26"/>
<text class="ts" x="125" y="163" text-anchor="middle" dominant-baseline="middle">发请求</text>
<rect class="b3" x="160" y="150" width="310" height="26"/>
<text class="ts" x="315" y="163" text-anchor="middle" dominant-baseline="middle">等网络返回（不占 GIL）</text>
<rect class="b2" x="470" y="150" width="70" height="26"/>
<text class="ts" x="505" y="163" text-anchor="middle" dominant-baseline="middle">处理</text>
<text class="t" x="20" y="199" dominant-baseline="middle">线程 2</text>
<rect class="b" x="90" y="186" width="70" height="26"/>
<text class="ts" x="125" y="199" text-anchor="middle" dominant-baseline="middle">等待</text>
<rect class="b2" x="160" y="186" width="70" height="26"/>
<text class="ts" x="195" y="199" text-anchor="middle" dominant-baseline="middle">发请求</text>
<rect class="b3" x="230" y="186" width="310" height="26"/>
<text class="ts" x="385" y="199" text-anchor="middle" dominant-baseline="middle">等网络返回（不占 GIL）</text>
<rect class="b2" x="540" y="186" width="70" height="26"/>
<text class="ts" x="575" y="199" text-anchor="middle" dominant-baseline="middle">处理</text>
<text class="ta" x="440" y="234" text-anchor="middle" dominant-baseline="middle">两段橙色重叠，总时间约等于一次请求</text>
</svg>
<figcaption>图 1：计算时轮流占用，总时间不变；等待时互不妨碍，时间重叠</figcaption>
</figure>

线程什么时候让出 GIL：

- 遇到阻塞操作：读写文件、网络、`time.sleep`、等锁；
- 执行 C 扩展里主动释放的部分：NumPy 的大数组运算、`zlib`、`hashlib` 处理大块数据；
- 连续运行超过切换间隔，默认 5 毫秒，被要求让出。

```pycon
>>> import sys
>>> sys.getswitchinterval()
0.005
```

## 二、实测：同样 4 个任务

在一台 28 逻辑核的 Windows 机器上，用 Python 3.12，4 个工作单元：

| 任务 | 依次执行 | 线程池 | 进程池 |
| --- | --- | --- | --- |
| 4 次纯 Python 循环（各 800 万次） | 0.85 s | **0.81 s**，几乎没变 | 0.36～0.43 s |
| 4 次等待 0.5 s | 2.00 s | **0.50 s** | 0.66 s |
| 2000 个极小的计算 | 0.001 s | 0.016 s | **0.35 s**，慢了几百倍 |

第三行最值得记住：进程池启动要几百毫秒，每个任务的参数和结果还要序列化后跨进程传输。**任务太小，开进程只会更慢。** 进程池也没有快 4 倍，差的部分就是启动成本。

线程池的用法和 Java 的 `ExecutorService` 几乎一样：

```python
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

def read_meter(meter, cost):
    time.sleep(cost)                       # 模拟网络等待，期间不占 GIL
    if meter == "M3":
        raise TimeoutError("无响应")
    return 230.0

jobs = {"M1": 0.10, "M2": 0.02, "M3": 0.06}
start = time.perf_counter()
with ThreadPoolExecutor(max_workers=8) as pool:
    futures = {pool.submit(read_meter, m, c): m for m, c in jobs.items()}
    for fut in as_completed(futures):      # 谁先完成先处理谁
        try:
            print(futures[fut], fut.result())
        except TimeoutError as e:          # 异常在取结果时才抛出
            print(futures[fut], "失败：", e)
print("总耗时小于 0.17 秒：", time.perf_counter() - start < 0.17)
```

```output
M2 230.0
M3 失败： 无响应
M1 230.0
总耗时小于 0.17 秒： True
```

三个任务依次做要 0.18 秒，并发后约等于最慢的那个，0.10 秒。

> [!WARNING] 不取结果，异常就无声无息
> `pool.submit(...)` 之后如果从不调用 `result()`，任务里抛的异常不会打印。`pool.map` 也一样，要遍历它的返回值才会看到。

## 三、进程池的三个约束

```python
# 文件：cpu_job.py
import os
from concurrent.futures import ProcessPoolExecutor

def count_primes(limits):
    low, high = limits
    return sum(all(n % d for d in range(2, int(n ** 0.5) + 1)) for n in range(max(low, 2), high))

if __name__ == "__main__":                     # 必须有这一行
    parts = [(i, i + 2500) for i in range(0, 10_000, 2500)]
    with ProcessPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(count_primes, parts))
    print(result, sum(result))
```

```python
import subprocess, sys
print(subprocess.run([sys.executable, "cpu_job.py"], capture_output=True, text=True).stdout.strip())
```

```output
[367, 302, 281, 279] 1229
```

一万以内有 1229 个质数，四段相加正好对得上。

| 约束 | 原因 | 违反时的现象 |
| --- | --- | --- |
| 入口要写 `if __name__ == "__main__"` | 子进程会重新导入主模块 | 无限创建进程，或抛 `RuntimeError` |
| 函数要定义在模块顶层 | 参数、函数引用要能 pickle | `lambda`、内嵌函数报 `PicklingError` |
| 不共享内存 | 每个进程有自己的解释器 | 子进程改了全局变量，主进程看不到 |

所以给进程的任务应该「参数小、计算重、结果小」。不要把 1 GB 的 DataFrame 传进去，传文件路径让子进程自己读。

## 四、怎么选

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 2：按任务类型选择线程、进程或协程的判断过程">
<rect class="b1" x="20" y="90" width="130" height="48" rx="8"/>
<text class="tb" x="85" y="114" text-anchor="middle" dominant-baseline="middle">时间花在哪？</text>
<rect class="b" x="230" y="24" width="150" height="44" rx="8"/>
<text class="tb" x="305" y="46" text-anchor="middle" dominant-baseline="middle">等 I/O</text>
<rect class="b" x="230" y="160" width="150" height="44" rx="8"/>
<text class="tb" x="305" y="182" text-anchor="middle" dominant-baseline="middle">CPU 计算</text>
<line class="l" x1="150" y1="106" x2="230" y2="50" marker-end="url(#arr)"/>
<line class="l" x1="150" y1="122" x2="230" y2="178" marker-end="url(#arr)"/>
<rect class="b2" x="460" y="10" width="280" height="36" rx="8"/>
<text class="tb" x="476" y="28" dominant-baseline="middle">asyncio</text>
<text class="ts" x="728" y="28" text-anchor="end" dominant-baseline="middle">库支持异步，连接数上千</text>
<rect class="b2" x="460" y="64" width="280" height="36" rx="8"/>
<text class="tb" x="476" y="82" dominant-baseline="middle">线程池</text>
<text class="ts" x="728" y="82" text-anchor="end" dominant-baseline="middle">只有同步库，几十个并发</text>
<rect class="b3" x="460" y="136" width="280" height="36" rx="8"/>
<text class="tb" x="476" y="154" dominant-baseline="middle">NumPy 等 C 扩展</text>
<text class="ts" x="728" y="154" text-anchor="end" dominant-baseline="middle">能向量化就先向量化</text>
<rect class="b3" x="460" y="190" width="280" height="36" rx="8"/>
<text class="tb" x="476" y="208" dominant-baseline="middle">进程池</text>
<text class="ts" x="728" y="208" text-anchor="end" dominant-baseline="middle">纯 Python 计算</text>
<line class="l" x1="380" y1="40" x2="460" y2="28" marker-end="url(#arr)"/>
<line class="l" x1="380" y1="52" x2="460" y2="80" marker-end="url(#arr)"/>
<line class="l" x1="380" y1="176" x2="460" y2="154" marker-end="url(#arr)"/>
<line class="l" x1="380" y1="190" x2="460" y2="208" marker-end="url(#arr)"/>
</svg>
<figcaption>图 2：先看时间花在等待还是计算，再看有没有现成的库</figcaption>
</figure>

也可以混着用：Web 服务用 asyncio，遇到只有同步接口的库时丢给线程池，见 [asyncio](#/conc/asyncio)；整个服务再用多个进程部署来用满多核，这正是 `uvicorn --workers 4` 做的事。

## 例子：有 GIL 为什么计数还会错

`counter += 1` 编译出来是「读、加、写」几条字节码，线程切换可能发生在中间：

```python
import dis
counter = 0
def inc():
    global counter
    counter += 1

print([i.opname for i in dis.get_instructions(inc) if "GLOBAL" in i.opname or i.opname == "BINARY_OP"])
```

```output
['LOAD_GLOBAL', 'BINARY_OP', 'STORE_GLOBAL']
```

两个线程交错执行时：

| 时刻 | 线程 A | 线程 B | counter |
| --- | --- | --- | --- |
| 1 | 读到 10 | | 10 |
| 2 | | 读到 10 | 10 |
| 3 | | 加 1，写回 11 | 11 |
| 4 | 加 1，写回 11 | | **11**，少了一次 |

为了稳定复现，把读和写之间的间隙拉大，再对比加锁的结果：

```python
import threading

class Counter:
    def __init__(self): self.n, self.lock = 0, threading.Lock()
    def unsafe(self):
        old = self.n
        time.sleep(0.001)          # 拉大读与写之间的窗口
        self.n = old + 1
    def safe(self):
        with self.lock:
            self.unsafe()

def run(name):
    c = Counter()
    ts = [threading.Thread(target=getattr(c, name)) for _ in range(20)]
    for t in ts: t.start()
    for t in ts: t.join()
    return c.n

print("不加锁少算了：", run("unsafe") < 20)
print("加锁：", run("safe"))
```

```output
不加锁少算了： True
加锁： 20
```

较新的 CPython 只在特定位置检查是否要切换线程，像 `counter += 1` 这么短的代码很难撞上，测一百万次也可能全对。**测不出来不代表安全**，换个版本或加一行函数调用就会暴露。

线程之间传数据，优先用 `queue.Queue`：它自带锁，一个线程放、一个线程取，不需要自己管。

## 深化：没有 GIL 的 Python

自由线程构建（free-threaded）从 3.13 起作为实验功能提供，3.14 起成为正式支持的可选构建，要单独安装，可执行文件通常带 `t` 后缀，例如 `python3.14t`。平常下载的默认版本**仍然有 GIL**。

```pycon
>>> import sysconfig
>>> bool(sysconfig.get_config_var("Py_GIL_DISABLED"))     # 默认构建
False
```

去掉 GIL 后，纯 Python 的多线程计算可以用满多核，代价是：

- 引用计数要改成更复杂的方案，单线程会慢一些；
- C 扩展要专门适配，没声明支持的扩展一被导入，解释器会重新启用 GIL；
- 原来靠 GIL 侥幸没出错的代码会开始出错。

现阶段的建议：新代码按「没有 GIL」的标准写，该加锁就加锁；生产环境先用默认构建，等依赖的库都支持了再评估。

## 常见坑

- **给计算任务开线程池**：不会变快，见实测第一行。
- **线程池开得很大**：连接池只有 10 个连接，开 200 个线程也只是在排队。
- **在 Windows / macOS 上忘了写主模块保护**：Linux 旧版本默认用 fork，不写也能跑，换个系统就炸。3.14 起 Linux 的默认方式也不再是 fork。
- **多线程共用一个数据库会话**：SQLAlchemy 的 `Session` 不是线程安全的，每个线程用自己的。
- **`daemon=True` 的线程写文件**：主程序退出时它会被直接中断，数据可能写了一半。

## 自测题

> [!QUESTION] 有 GIL，为什么爬虫用多线程还能明显变快？
> 爬虫大部分时间在等网络，等待时线程会释放 GIL，其他线程就能发自己的请求，等待时间互相重叠。只有解析网页那一小段计算在排队。

> [!QUESTION] 实测中 4 个计算任务用进程池，为什么没有快 4 倍？
> 进程要先启动解释器、导入模块，参数和结果要序列化传输。单个任务只有约 0.2 秒，启动开销占比很大。任务越重，加速比越接近进程数。

> [!QUESTION] `dict[key] = value` 在多线程下安全吗？
> 在有 GIL 的 CPython 里，单次内置字典赋值不会损坏字典。但「先判断不存在再写入」是两步，中间可能切换，两个线程会重复写入。这种组合操作要加锁。

> [!QUESTION] NumPy 的矩阵乘法能用多线程加速吗？
> 能。底层的 BLAS 库多半自己就是多线程的，并且计算时释放 GIL。所以不要在外面再套一层进程池，核数会被重复占用，反而变慢。

> [!QUESTION] 传给进程池的函数为什么不能是 `lambda`？
> 任务要序列化后发给子进程，pickle 对函数只记录「模块名 + 函数名」，子进程再按名字导入。`lambda` 没有可导入的名字，所以会失败。
