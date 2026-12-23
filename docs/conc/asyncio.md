---
level: 进阶
tags: [asyncio, 协程, 事件循环, TaskGroup]
summary: 单线程怎么同时等一千个请求，协程、任务、事件循环各是什么，以及为什么一个阻塞调用会拖垮整个服务。
---

# asyncio：协程与事件循环

> [!ABSTRACT] 一句话版本
> - 一个线程、一个事件循环；遇到 `await` 就让出，等待期间去跑别的协程。
> - 调用 `async def` 函数只得到协程对象，**不会执行**；要 `await` 它，或包装成任务。
> - 协程里不能出现阻塞调用，一个 `time.sleep(1)` 会让所有请求一起停 1 秒。

## 一、它解决什么问题

线程能并发等待，但每个线程要占一份栈内存，切换由操作系统决定，开几千个就吃力。协程是用户态的，一个协程只是一个很小的对象，切换发生在代码里写明的 `await` 处。所以单线程同时维持上万个连接也没问题。

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：事件循环在三个协程之间切换的时间线">
<text class="ts" x="20" y="20" dominant-baseline="middle">一个线程，绿色是真正在执行，橙色是在等待</text>
<text class="tb" x="20" y="55" dominant-baseline="middle">M1</text>
<rect class="b2" x="80" y="40" width="52" height="30"/>
<text class="ts" x="106" y="55" text-anchor="middle" dominant-baseline="middle">执行</text>
<rect class="b3" x="132" y="40" width="494" height="30"/>
<text class="ts" x="379" y="55" text-anchor="middle" dominant-baseline="middle">await 等待网络</text>
<rect class="b2" x="626" y="40" width="52" height="30"/>
<text class="ts" x="652" y="55" text-anchor="middle" dominant-baseline="middle">执行</text>
<text class="tb" x="20" y="99" dominant-baseline="middle">M2</text>
<rect class="b2" x="132" y="84" width="52" height="30"/>
<text class="ts" x="158" y="99" text-anchor="middle" dominant-baseline="middle">执行</text>
<rect class="b3" x="184" y="84" width="156" height="30"/>
<text class="ts" x="262" y="99" text-anchor="middle" dominant-baseline="middle">await 等待网络</text>
<rect class="b2" x="340" y="84" width="52" height="30"/>
<text class="ts" x="366" y="99" text-anchor="middle" dominant-baseline="middle">执行</text>
<text class="tb" x="20" y="143" dominant-baseline="middle">M3</text>
<rect class="b2" x="184" y="128" width="52" height="30"/>
<text class="ts" x="210" y="143" text-anchor="middle" dominant-baseline="middle">执行</text>
<rect class="b3" x="236" y="128" width="247" height="30"/>
<text class="ts" x="359.5" y="143" text-anchor="middle" dominant-baseline="middle">await 等待网络</text>
<rect class="b2" x="483" y="128" width="52" height="30"/>
<text class="ts" x="509" y="143" text-anchor="middle" dominant-baseline="middle">执行</text>
<rect class="nf" x="80" y="180" width="598" height="26"/>
<text class="ta" x="379" y="193" text-anchor="middle" dominant-baseline="middle">总时间约等于最慢的 M1，而不是三者相加</text>
</svg>
<figcaption>图 1：执行的时间很短，等待的时间互相重叠</figcaption>
</figure>

```python
import asyncio, time

async def read_meter(name, cost):
    await asyncio.sleep(cost)            # 模拟网络等待，让出控制权
    return f"{name}=230"

async def main():
    start = time.perf_counter()
    async with asyncio.TaskGroup() as tg:       # 3.11 起
        tasks = [tg.create_task(read_meter(n, c)) for n, c in [("M1", 0.10), ("M2", 0.04), ("M3", 0.07)]]
    print([t.result() for t in tasks])          # 离开 with 时全部已完成
    return time.perf_counter() - start

print("小于 0.18 秒：", asyncio.run(main()) < 0.18)
```

```output
['M1=230', 'M2=230', 'M3=230']
小于 0.18 秒： True
```

逐个 `await` 需要 0.21 秒，并发后约等于最慢的 0.10 秒。

## 二、四个概念

| 概念 | 是什么 | Java 里可以类比 |
| --- | --- | --- |
| 协程函数 | `async def` 定义的函数 | 返回 `CompletableFuture` 的方法 |
| 协程对象 | 调用它的返回值，还没开始执行 | 还没提交的 `Callable` |
| 任务 Task | 已经排进事件循环的协程 | 已提交的 `Future` |
| 事件循环 | 挑选就绪任务并执行的调度器 | Netty 的 `EventLoop` |

思路和 Netty 完全一致：**不要阻塞事件循环**。Java 21 的虚拟线程则不同，它让你照常写阻塞代码，由运行时负责切换。

```pycon
>>> coro = read_meter("M1", 0)       # 只是创建，什么都没执行
>>> type(coro).__name__
'coroutine'
>>> asyncio.run(coro)
'M1=230'
```

忘了写 `await` 是最常见的错误，解释器会警告 `coroutine 'read_meter' was never awaited`。看到这句话，就去找哪里少了 `await`。

## 三、顺序还是并发

```python
async def step(name, log, cost=0.02):
    log.append(f"{name} 开始")
    await asyncio.sleep(cost)
    log.append(f"{name} 结束")

async def sequential():
    log = []
    await step("A", log)            # 等 A 做完
    await step("B", log)            # 才开始 B
    return log

async def concurrent():
    log = []
    await asyncio.gather(step("A", log, 0.04), step("B", log, 0.02))
    return log

print(asyncio.run(sequential()))
print(asyncio.run(concurrent()))
```

```output
['A 开始', 'A 结束', 'B 开始', 'B 结束']
['A 开始', 'B 开始', 'B 结束', 'A 结束']
```

`await` 本身不产生并发。只有 `create_task`、`TaskGroup`、`gather` 才会让多个协程同时推进。后一步依赖前一步的结果，就应该顺序写；互不依赖的才并发。

| | `TaskGroup` | `gather` |
| --- | --- | --- |
| 一个失败时 | **自动取消其余任务**，全部结束后抛 `ExceptionGroup` | 立即抛出第一个异常，其余任务**继续在后台跑** |
| 收集部分失败 | 要在每个协程里自己捕获 | `return_exceptions=True` |
| 建议 | 新代码默认用它 | 需要「成功的都要、失败的记下来」时用 |

## 四、不要阻塞事件循环

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 2：在协程里调用 time.sleep 会让整个事件循环停下">
<text class="tb" x="20" y="26" dominant-baseline="middle">正确：await asyncio.sleep(1)</text>
<rect class="b2" x="20" y="40" width="40" height="32"/>
<rect class="b2" x="60" y="40" width="40" height="32"/>
<rect class="b3" x="100" y="40" width="340" height="32"/>
<text class="t" x="270" y="56" text-anchor="middle" dominant-baseline="middle">A、B 都在等，循环可以处理别的请求</text>
<rect class="b2" x="440" y="40" width="40" height="32"/>
<rect class="b2" x="480" y="40" width="40" height="32"/>
<text class="tb" x="20" y="116" dominant-baseline="middle">错误：time.sleep(1)</text>
<rect class="b4" x="20" y="130" width="250" height="32"/>
<text class="t" x="145" y="146" text-anchor="middle" dominant-baseline="middle">A 睡 1 秒，循环停住</text>
<rect class="b4" x="270" y="130" width="250" height="32"/>
<text class="t" x="395" y="146" text-anchor="middle" dominant-baseline="middle">B 才开始，又停 1 秒</text>
<text class="ta" x="530" y="56" dominant-baseline="middle">约 1 秒</text>
<text class="ta" x="530" y="146" dominant-baseline="middle">约 2 秒，期间谁都进不来</text>
</svg>
<figcaption>图 2：阻塞调用不会让出控制权，整个线程都停下来</figcaption>
</figure>

```python
async def bad(): time.sleep(0.05)               # 阻塞整个线程
async def good(): await asyncio.sleep(0.05)
async def wrapped(): await asyncio.to_thread(time.sleep, 0.05)   # 丢给线程池

async def cost(fn, n=4):
    start = time.perf_counter()
    await asyncio.gather(*(fn() for _ in range(n)))
    return time.perf_counter() - start

print("阻塞写法超过 0.19 秒：", asyncio.run(cost(bad)) > 0.19)
print("异步写法小于 0.15 秒：", asyncio.run(cost(good)) < 0.15)
print("线程包装小于 0.15 秒：", asyncio.run(cost(wrapped)) < 0.15)
```

```output
阻塞写法超过 0.19 秒： True
异步写法小于 0.15 秒： True
线程包装小于 0.15 秒： True
```

| 阻塞的写法 | 换成 |
| --- | --- |
| `time.sleep` | `await asyncio.sleep` |
| `requests.get` | `httpx.AsyncClient`、`aiohttp` |
| 同步数据库驱动 | `asyncpg`、SQLAlchemy 的异步引擎 |
| 只有同步接口的 SDK、读写大文件 | `await asyncio.to_thread(fn, …)` |
| 大量 CPU 计算 | 进程池，`loop.run_in_executor(process_pool, fn, …)` |

线上怀疑有阻塞时，用 `asyncio.run(main(), debug=True)` 或设置环境变量 `PYTHONASYNCIODEBUG=1`，单步超过 100 毫秒的回调会被记进日志。

## 例子：手工推演事件循环

三个协程 A、B、C，每个先打印，再睡眠，再打印。睡眠时间分别是 30、10、20 毫秒：

```python
async def job(name, ms, out):
    out.append(name)
    await asyncio.sleep(ms / 1000)
    out.append(name.lower())

async def demo():
    out = []
    async with asyncio.TaskGroup() as tg:
        for name, ms in (("A", 30), ("B", 10), ("C", 20)):
            tg.create_task(job(name, ms, out))
        out.append("创建完毕")
    return out

print(asyncio.run(demo()))
```

```output
['创建完毕', 'A', 'B', 'C', 'b', 'c', 'a']
```

| 时刻 | 就绪队列 | 正在执行 | 定时器 |
| --- | --- | --- | --- |
| 0 ms | A、B、C | `demo` 继续往下走，记录「创建完毕」 | 空 |
| 0 ms | B、C | A 打印，睡眠 | a@30 |
| 0 ms | C | B 打印，睡眠 | a@30、b@10 |
| 0 ms | 空 | C 打印，睡眠 | a@30、b@10、c@20 |
| 10 ms | B | B 恢复，输出 b | a@30、c@20 |
| 20 ms | C | C 恢复，输出 c | a@30 |
| 30 ms | A | A 恢复，输出 a | 空 |

「创建完毕」排在最前面，因为 `create_task` 只是**放进队列**，当前协程没有遇到 `await` 之前，谁也插不进来。

## 深化：await 之间不会被打断

协程只在 `await` 处切换，所以两个 `await` 之间的代码不会被其他协程插入，`self.count += 1` 不需要锁。但**跨越 `await` 的「先查后改」仍然有竞态**：

```python
async def withdraw(acc, amount, lock=None):
    async def body():
        if acc["balance"] >= amount:        # 检查
            await asyncio.sleep(0)          # 模拟查库，让出控制权
            acc["balance"] -= amount        # 修改时，余额可能已经变了
    if lock:
        async with lock:
            await body()
    else:
        await body()

async def race(use_lock):
    acc, lock = {"balance": 100}, asyncio.Lock() if use_lock else None
    await asyncio.gather(withdraw(acc, 80, lock), withdraw(acc, 80, lock))
    return acc["balance"]

print(asyncio.run(race(False)), asyncio.run(race(True)))
```

```output
-60 20
```

两个协程都看到余额 100、都通过检查，结果扣成了 -60。`asyncio.Lock` 只在当前进程内有效，多实例部署时要靠数据库的条件更新或分布式锁。

## 常见坑

- **`asyncio.create_task(...)` 的返回值没保存**：事件循环只持有弱引用，任务可能执行到一半被垃圾回收。用 `TaskGroup`，或把任务放进一个集合里。
- **在协程里调 `asyncio.run`**：报 `asyncio.run() cannot be called from a running event loop`。已经在循环里，直接 `await`。
- **`async def` 里调用 `requests`**：本地测试看不出问题，一有并发整个服务就卡住。
- **以为 `await` 会并发**：`for x in xs: await f(x)` 是一个一个来的。
- **把 asyncio 当成加速计算的手段**：它只有一个线程，计算部分一点都不会变快。

## 自测题

> [!QUESTION] `async def f()` 调用 `f()` 后没有 `await`，会发生什么？
> 得到一个协程对象，函数体一行都没执行。对象被回收时，解释器会给出「never awaited」的警告。

> [!QUESTION] 例子里为什么「创建完毕」最先出现？
> `create_task` 只是把协程放进就绪队列。当前协程没有 `await`，控制权一直没交出去，所以先执行完自己的代码；到 `async with` 结束时等待子任务，A、B、C 才开始执行。

> [!QUESTION] 10 个请求各等 1 秒，`for` 里逐个 `await` 和用 `TaskGroup` 各要多久？
> 逐个 `await` 约 10 秒，前一个结束才发下一个。`TaskGroup` 约 1 秒，十个等待重叠在一起。

> [!QUESTION] 单线程的 asyncio 为什么还需要锁？
> 「检查」和「修改」之间如果隔着 `await`，其他协程可能在中间运行并改掉状态。没有跨越 `await` 的代码段则不需要锁。

> [!QUESTION] 必须用一个只有同步接口的 SDK，怎么放进异步服务？
> 用 `await asyncio.to_thread(sdk.call, arg)` 放到线程池执行。要注意线程池大小有限，并发很高时会排队；取消协程也不能中断已经在线程里运行的调用。
