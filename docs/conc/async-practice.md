---
level: 深入
tags: [Semaphore, 超时, 取消, 队列]
summary: 把异步代码写到能上线：限制并发、设置超时、带抖动的重试、有界队列和正确的取消与退出。
---

# 异步实战：限流、超时与取消

> [!ABSTRACT] 一句话版本
> - 并发数一定要有上限，用 `Semaphore` 或固定数量的消费者。
> - 每个外部调用都要有超时；`asyncio.timeout` 的实现方式就是取消里面的代码。
> - `CancelledError` 是正常的控制信号，清理完要继续往外抛，不能吞掉。

## 一、限制并发

一次创建一万个任务去请求同一个网关，结果通常是对方拒绝服务，或者自己的连接耗尽。

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 1：信号量 Semaphore(2) 限制同时只有两个请求在进行">
<text class="tb" x="20" y="24" dominant-baseline="middle">许可证共 2 张，6 个任务</text>
<rect class="b1" x="110" y="46" width="190" height="36" rx="6"/>
<text class="t" x="205" y="64" text-anchor="middle" dominant-baseline="middle">任务 1（拿着许可）</text>
<rect class="b1" x="110" y="94" width="190" height="36" rx="6"/>
<text class="t" x="205" y="112" text-anchor="middle" dominant-baseline="middle">任务 2（拿着许可）</text>
<rect class="b2" x="310" y="46" width="190" height="36" rx="6"/>
<text class="t" x="405" y="64" text-anchor="middle" dominant-baseline="middle">任务 3（拿着许可）</text>
<rect class="b2" x="310" y="94" width="190" height="36" rx="6"/>
<text class="t" x="405" y="112" text-anchor="middle" dominant-baseline="middle">任务 4（拿着许可）</text>
<rect class="b3" x="510" y="46" width="190" height="36" rx="6"/>
<text class="t" x="605" y="64" text-anchor="middle" dominant-baseline="middle">任务 5（拿着许可）</text>
<rect class="b3" x="510" y="94" width="190" height="36" rx="6"/>
<text class="t" x="605" y="112" text-anchor="middle" dominant-baseline="middle">任务 6（拿着许可）</text>
<text class="t" x="20" y="64" dominant-baseline="middle">许可 1</text>
<text class="t" x="20" y="112" dominant-baseline="middle">许可 2</text>
<rect class="nf" x="110" y="150" width="590" height="36" rx="6"/>
<text class="t" x="405" y="168" text-anchor="middle" dominant-baseline="middle">每批 1 秒，6 个任务共 3 秒；对端任何时刻最多看到 2 个请求</text>
</svg>
<figcaption>图 1：拿不到许可的任务在门口排队，不会打到对端</figcaption>
</figure>

```python
import asyncio

class Gateway:
    """记录同时在处理的请求数，用来验证限流是否生效"""
    def __init__(self): self.now = self.peak = 0
    async def read(self, meter):
        self.now += 1
        self.peak = max(self.peak, self.now)
        await asyncio.sleep(0.01)
        self.now -= 1
        return meter, 230.0

async def collect(gw, meters, limit):
    sem = asyncio.Semaphore(limit)
    async def one(m):
        async with sem:                 # 拿到许可才发请求，退出时自动归还
            return await gw.read(m)
    return await asyncio.gather(*(one(m) for m in meters))

for limit in (50, 5):
    gw = Gateway()
    rows = asyncio.run(collect(gw, [f"M{i}" for i in range(50)], limit))
    print(f"上限 {limit}：完成 {len(rows)} 个，峰值并发 {gw.peak}")
```

```output
上限 50：完成 50 个，峰值并发 50
上限 5：完成 50 个，峰值并发 5
```

`Semaphore` 限的是**同时进行的数量**，不是每秒请求数。对方要求「每秒最多 20 次」时，需要按时间控制的令牌桶，可以用 `aiolimiter` 这类库。

## 二、超时

```python
async def slow():
    try:
        await asyncio.sleep(10)
    finally:
        print("清理：关闭连接")        # 超时后仍会执行

async def main():
    try:
        async with asyncio.timeout(0.02):      # 3.11 起
            await slow()
    except TimeoutError:
        print("超时，返回缓存值")

asyncio.run(main())
```

```output
清理：关闭连接
超时，返回缓存值
```

发生了什么：时间到了，`timeout` 取消当前任务；`slow` 停在 `sleep` 处，收到 `CancelledError`，执行 `finally` 后继续向外传；到了 `timeout` 边界，再被转换成 `TimeoutError`。

超时要分层设置，**外层必须大于内层的总和**：

| 层 | 例子 | 说明 |
| --- | --- | --- |
| 单次请求 | 连接 1 s，读取 3 s | 由 HTTP 客户端设置 |
| 含重试的一次操作 | 3 次 × 4 s + 等待 = 约 15 s | 用 `asyncio.timeout` 包住整个重试过程 |
| 整个接口 | 20 s | 比上面大，又要小于网关的超时 |

## 三、重试：退避加抖动

设备重启后，几百个客户端按同样的间隔重试，会在同一时刻再次把它压垮。所以等待时间要随机打散：

```python
import random

async def retry(fn, *, times=4, base=0.5, cap=8.0, rng=random, sleep=asyncio.sleep):
    for attempt in range(times):
        try:
            return await fn()
        except (TimeoutError, ConnectionError):
            if attempt == times - 1:
                raise
            limit = min(cap, base * 2 ** attempt)      # 0.5、1、2、4 … 不超过 cap
            await sleep(rng.uniform(0, limit))         # 在 0 到上限之间随机

waits = []
async def fake_sleep(s): waits.append(round(s, 2))
async def always_fail(): raise ConnectionError("拒绝连接")

try:
    asyncio.run(retry(always_fail, rng=random.Random(7), sleep=fake_sleep))
except ConnectionError as e:
    print("放弃：", e, "| 各次等待：", waits)
```

```output
放弃： 拒绝连接 | 各次等待： [0.16, 0.15, 1.3]
```

把 `sleep` 和随机数做成参数，测试时就不用真的等，结果也固定。只重试网络类错误；参数错误、权限不足重试一万次也没用。

## 四、有界队列：生产快、消费慢

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 2：生产者通过有界队列向多个消费者分发任务，队列满时生产者等待">
<rect class="b1" x="20" y="84" width="130" height="60" rx="8"/>
<text class="tb" x="85" y="104" text-anchor="middle" dominant-baseline="middle">生产者</text>
<text class="ts" x="85" y="125" text-anchor="middle" dominant-baseline="middle">逐条读数据</text>
<rect class="b3" x="230" y="96" width="50" height="36"/>
<text class="tb" x="255" y="114" text-anchor="middle" dominant-baseline="middle">⑥</text>
<rect class="b3" x="280" y="96" width="50" height="36"/>
<text class="tb" x="305" y="114" text-anchor="middle" dominant-baseline="middle">⑤</text>
<rect class="b3" x="330" y="96" width="50" height="36"/>
<text class="tb" x="355" y="114" text-anchor="middle" dominant-baseline="middle">④</text>
<text class="tm" x="305" y="76" text-anchor="middle" dominant-baseline="middle">Queue(maxsize=3)</text>
<text class="ta" x="305" y="152" text-anchor="middle" dominant-baseline="middle">满了就让生产者等</text>
<line class="l" x1="150" y1="114" x2="230" y2="114" marker-end="url(#arr)"/>
<text class="ts" x="190" y="100" text-anchor="middle" dominant-baseline="middle">put</text>
<rect class="b2" x="470" y="24" width="150" height="46" rx="8"/>
<text class="t" x="545" y="47" text-anchor="middle" dominant-baseline="middle">消费者 1：处理 ①</text>
<line class="l" x1="380" y1="114" x2="470" y2="47" marker-end="url(#arr)"/>
<rect class="b2" x="470" y="90" width="150" height="46" rx="8"/>
<text class="t" x="545" y="113" text-anchor="middle" dominant-baseline="middle">消费者 2：处理 ②</text>
<line class="l" x1="380" y1="114" x2="470" y2="113" marker-end="url(#arr)"/>
<rect class="b2" x="470" y="156" width="150" height="46" rx="8"/>
<text class="t" x="545" y="179" text-anchor="middle" dominant-baseline="middle">消费者 3：处理 ③</text>
<line class="l" x1="380" y1="114" x2="470" y2="179" marker-end="url(#arr)"/>
<text class="ts" x="420" y="62" text-anchor="middle" dominant-baseline="middle">get</text>
<text class="t" x="690" y="114" text-anchor="middle" dominant-baseline="middle">写库 / 发请求</text>
</svg>
<figcaption>图 2：有界队列把消费者的速度传回给生产者</figcaption>
</figure>

```python
async def pipeline(n, workers):
    queue, done, peak = asyncio.Queue(maxsize=3), [], 0

    async def produce():
        nonlocal peak
        for i in range(n):
            await queue.put(i)                 # 满了就在这里等，形成背压
            peak = max(peak, queue.qsize())
        for _ in range(workers):
            await queue.put(None)              # 每个消费者一个结束标记

    async def consume():
        while (item := await queue.get()) is not None:
            await asyncio.sleep(0.001)
            done.append(item)

    async with asyncio.TaskGroup() as tg:
        tg.create_task(produce())
        for _ in range(workers):
            tg.create_task(consume())
    return len(done), peak

print(asyncio.run(pipeline(20, workers=4)))
```

```output
(20, 3)
```

队列里从没超过 3 条。如果不设 `maxsize`，生产者会把所有数据一口气读进内存，等于没做流式处理。

结束标记要给**每个消费者各放一个**，少放一个就会有一个消费者永远等下去。3.13 起可以改用 `queue.shutdown()`：队列取空后，`get()` 会抛出 `asyncio.QueueShutDown`，不需要再数标记。

## 例子：采集一批电表，部分失败也要有结果

需求：每块表限时 50 毫秒，最多 2 个并发，失败的记录原因，不影响其他表。

```python
async def poll(meter):
    delay = {"M1": 0.01, "M2": 0.5, "M3": 0.01, "M4": 0.02}[meter]
    await asyncio.sleep(delay)
    if meter == "M3":
        raise ConnectionError("连接被拒绝")
    return 230.0

async def poll_all(meters):
    sem, ok, failed = asyncio.Semaphore(2), {}, {}

    async def one(m):
        async with sem:
            try:
                async with asyncio.timeout(0.05):      # 只计执行时间，不含排队时间
                    ok[m] = await poll(m)
            except TimeoutError:
                failed[m] = "超时"
            except ConnectionError as e:
                failed[m] = str(e)

    async with asyncio.TaskGroup() as tg:
        for m in meters:
            tg.create_task(one(m))
    return ok, failed

ok, failed = asyncio.run(poll_all(["M1", "M2", "M3", "M4"]))
print("成功", ok)
print("失败", failed)
```

```output
成功 {'M1': 230.0, 'M4': 230.0}
失败 {'M3': '连接被拒绝', 'M2': '超时'}
```

| 时刻 | 许可 1 | 许可 2 | 说明 |
| --- | --- | --- | --- |
| 0 ms | M1 | M2 | M3、M4 排队 |
| 10 ms | M3 | M2 | M1 成功，让出许可 |
| 20 ms | M4 | M2 | M3 失败，记录原因 |
| 40 ms | 空 | M2 | M4 成功 |
| 50 ms | 空 | 空 | M2 超时，被取消 |

`timeout` 放在 `async with sem` **里面**很关键。放在外面，排队时间也会算进去，表一多，后面的全部「超时」，其实一个请求都没发出去。

异常在 `one` 内部捕获，所以 `TaskGroup` 看不到失败，不会取消其他任务。只捕获预期的两种，代码写错产生的 `TypeError` 仍会让整个任务组失败，不会被悄悄藏起来。

## 深化：取消要一路传到底

任务取消，就是在它停着的 `await` 处抛出 `CancelledError`。它继承自 `BaseException`，所以 `except Exception` 不会误吞。需要清理时用 `finally`，或者捕获后**重新抛出**：

```python
async def worker(log):
    try:
        while True:
            log.append("处理一条")
            await asyncio.sleep(0.01)
    except asyncio.CancelledError:
        log.append("保存进度")
        raise                          # 不抛的话，调用方会以为它正常结束

async def shutdown_demo():
    log = []
    task = asyncio.create_task(worker(log))
    await asyncio.sleep(0.005)
    task.cancel()                      # 只是发出请求，不会立刻停
    try:
        await task                     # 等它清理完
    except asyncio.CancelledError:
        log.append("已停止")
    return log, task.cancelled()

print(asyncio.run(shutdown_demo()))
```

```output
(['处理一条', '保存进度', '已停止'], True)
```

服务优雅退出就是这个流程：停止接收新请求 → 取消后台任务 → 等待清理完成 → 关闭连接池。

有些步骤不希望被打断，例如已经开始写库。`asyncio.shield(coro)` 能让内部继续执行，但外层仍会收到取消。要保证写完，还得保留这个任务的引用，并在退出前等待它。

## 常见坑

- **吞掉 `CancelledError`**：任务停不下来，`timeout` 失效，服务关不掉。
- **每个请求都新建 `AsyncClient`**：连接无法复用，还可能耗尽端口。整个应用共用一个，退出时关闭。
- **重试叠加**：客户端重试 3 次、服务层 3 次、网关 3 次，一个失败会放大成 27 次请求。只在一层做。
- **`gather` 里一个失败，其余还在后台跑**：需要一起停就用 `TaskGroup`。
- **信号量在模块顶层和请求里各建一个**：每个请求自己新建信号量，等于没有限制。要让所有请求共用同一个。

## 自测题

> [!QUESTION] `Semaphore(5)` 能保证每秒不超过 5 次请求吗？
> 不能。它只限制同时进行的数量。如果每个请求只要 10 毫秒，5 个并发每秒能发出约 500 次。限制速率需要令牌桶一类的算法。

> [!QUESTION] 例子里如果把 `timeout` 放到 `async with sem` 外面，会怎样？
> 排队等许可的时间也计入超时。表的数量多时，排在后面的还没发请求就超时，失败原因会误导排查方向。

> [!QUESTION] 为什么重试要加随机抖动？
> 故障往往让很多客户端同时失败，如果等待时间相同，它们会同时重试，形成一波一波的冲击。随机打散后请求分布在一段时间内，对方更容易恢复。

> [!QUESTION] `task.cancel()` 之后为什么还要 `await task`？
> `cancel()` 只是安排在下一次恢复时抛出异常，任务的清理代码还没执行。不等待就退出，进度可能没保存、连接没关闭，还会看到任务被销毁时仍处于等待状态的警告。

> [!QUESTION] 队列不设 `maxsize` 有什么后果？
> 生产者不会被阻塞，消费跟不上时数据全堆在内存里，最后内存耗尽。设了上限，生产者会在 `put` 处等待，速度自然降到和消费者一致。
