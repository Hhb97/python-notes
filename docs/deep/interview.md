---
level: 进阶
tags: [面试, 高频题, 代码输出题]
summary: 二十道高频题的回答要点，十段看代码说输出，以及给 Java 开发者的对比题答法。
---

# 面试高频题与答题思路

> [!ABSTRACT] 一句话版本
> - 先说结论，再讲原理，然后给数据或代码，最后说取舍。
> - 引用与可变性、装饰器、生成器、GIL 四块占了大半，先把它们讲透。
> - 有 Java 背景是优势：主动对比两边的设计差异，比背定义更有说服力。

## 一、怎么答

<figure class="fig">
<svg viewBox="0 0 760 220" class="dg" role="img" aria-label="图 1：面试回答的四步结构，以「GIL 是什么」为例">
<rect class="b1" x="20" y="24" width="156" height="58" rx="8"/>
<text class="tb" x="98" y="43" text-anchor="middle" dominant-baseline="middle">结论</text>
<text class="ts" x="98" y="64" text-anchor="middle" dominant-baseline="middle">一句话先答</text>
<line class="l" x1="176" y1="53" x2="208" y2="53" marker-end="url(#arr)"/>
<rect class="b2" x="208" y="24" width="156" height="58" rx="8"/>
<text class="tb" x="286" y="43" text-anchor="middle" dominant-baseline="middle">原理</text>
<text class="ts" x="286" y="64" text-anchor="middle" dominant-baseline="middle">为什么会这样</text>
<line class="l" x1="364" y1="53" x2="396" y2="53" marker-end="url(#arr)"/>
<rect class="b3" x="396" y="24" width="156" height="58" rx="8"/>
<text class="tb" x="474" y="43" text-anchor="middle" dominant-baseline="middle">例子</text>
<text class="ts" x="474" y="64" text-anchor="middle" dominant-baseline="middle">数据或代码</text>
<line class="l" x1="552" y1="53" x2="584" y2="53" marker-end="url(#arr)"/>
<rect class="b5" x="584" y="24" width="156" height="58" rx="8"/>
<text class="tb" x="662" y="43" text-anchor="middle" dominant-baseline="middle">取舍</text>
<text class="ts" x="662" y="64" text-anchor="middle" dominant-baseline="middle">什么时候不适用</text>
<rect class="nf" x="20" y="112" width="156" height="72" rx="8"/>
<text class="t" x="98" y="136" text-anchor="middle" dominant-baseline="middle">同一时刻只有一个</text>
<text class="t" x="98" y="160" text-anchor="middle" dominant-baseline="middle">线程执行字节码</text>
<line class="ld" x1="98" y1="82" x2="98" y2="112"/>
<rect class="nf" x="208" y="112" width="156" height="72" rx="8"/>
<text class="t" x="286" y="136" text-anchor="middle" dominant-baseline="middle">保护引用计数，</text>
<text class="t" x="286" y="160" text-anchor="middle" dominant-baseline="middle">等 I/O 时会释放</text>
<line class="ld" x1="286" y1="82" x2="286" y2="112"/>
<rect class="nf" x="396" y="112" width="156" height="72" rx="8"/>
<text class="t" x="474" y="136" text-anchor="middle" dominant-baseline="middle">4 个计算任务</text>
<text class="t" x="474" y="160" text-anchor="middle" dominant-baseline="middle">0.85 s → 0.81 s</text>
<line class="ld" x1="474" y1="82" x2="474" y2="112"/>
<rect class="nf" x="584" y="112" width="156" height="72" rx="8"/>
<text class="t" x="662" y="136" text-anchor="middle" dominant-baseline="middle">计算用多进程，</text>
<text class="t" x="662" y="160" text-anchor="middle" dominant-baseline="middle">等待用线程或协程</text>
<line class="ld" x1="662" y1="82" x2="662" y2="112"/>
</svg>
<figcaption>图 1：四步各说一两句，追问时再展开对应的那一步</figcaption>
</figure>

只背结论，追问一句「为什么」就断了。每个考点准备一段能手写的代码，和一个自己遇到过的例子。

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 2：五类高频考点以及对应的笔记分类">
<rect class="b1" x="12" y="30" width="140" height="64" rx="8"/>
<text class="tb" x="82" y="52" text-anchor="middle" dominant-baseline="middle">数据模型</text>
<text class="ts" x="82" y="73" text-anchor="middle" dominant-baseline="middle">引用、可变、拷贝</text>
<rect class="b2" x="161" y="30" width="140" height="64" rx="8"/>
<text class="tb" x="231" y="52" text-anchor="middle" dominant-baseline="middle">函数与迭代</text>
<text class="ts" x="231" y="73" text-anchor="middle" dominant-baseline="middle">闭包、装饰器、生成器</text>
<rect class="b3" x="310" y="30" width="140" height="64" rx="8"/>
<text class="tb" x="380" y="52" text-anchor="middle" dominant-baseline="middle">对象与类型</text>
<text class="ts" x="380" y="73" text-anchor="middle" dominant-baseline="middle">MRO、描述符、注解</text>
<rect class="b5" x="459" y="30" width="140" height="64" rx="8"/>
<text class="tb" x="529" y="52" text-anchor="middle" dominant-baseline="middle">并发</text>
<text class="ts" x="529" y="73" text-anchor="middle" dominant-baseline="middle">GIL、协程、取消</text>
<rect class="b4" x="608" y="30" width="140" height="64" rx="8"/>
<text class="tb" x="678" y="52" text-anchor="middle" dominant-baseline="middle">工程与原理</text>
<text class="ts" x="678" y="73" text-anchor="middle" dominant-baseline="middle">导入、测试、内存</text>
<text class="ta" x="82" y="122" text-anchor="middle" dominant-baseline="middle">几乎必问</text>
<text class="ta" x="231" y="122" text-anchor="middle" dominant-baseline="middle">几乎必问</text>
<text class="ta" x="380" y="122" text-anchor="middle" dominant-baseline="middle">看岗位</text>
<text class="ta" x="529" y="122" text-anchor="middle" dominant-baseline="middle">后端必问</text>
<text class="ta" x="678" y="122" text-anchor="middle" dominant-baseline="middle">拉开差距</text>
<text class="t" x="380" y="166" text-anchor="middle" dominant-baseline="middle">时间不够时，从左往右准备；每个考点至少能写出一段能运行的代码</text>
</svg>
<figcaption>图 2：准备的优先级</figcaption>
</figure>

## 二、看代码说输出

先自己想，再看下面的结果。这十段覆盖了笔试里最常见的陷阱。

```python
def q1(x, acc=[]):                    # ① 可变默认参数
    acc.append(x); return acc
q1(1); print("①", q1(2))

print("②", [f() for f in [lambda: i for i in range(3)]])    # ② 晚绑定

a = [1, 2]; b = a; b += [3]; print("③", a)                  # ③ += 是原地扩展
a = (1, 2); b = a; b += (3,); print("④", a)                 # ④ 元组不可变，得到新对象

g = (n for n in range(3)); print("⑤", 1 in g, list(g))      # ⑤ in 会消耗生成器

def q6():                             # ⑥ finally 总会执行
    try: return "try"
    finally: print("⑥ finally", end=" ")
print(q6())

class P: tags = []
p, q = P(), P(); p.tags.append(1); print("⑦", q.tags)       # ⑦ 类属性共享

m = [[0] * 2] * 2; m[0][0] = 9; print("⑧", m)               # ⑧ 复制的是引用
print("⑨", {True: "a", 1: "b", 1.0: "c"})                    # ⑨ 相等且哈希相同
print("⑩", round(0.5), round(1.5), round(2.5), -7 // 2, -7 % 2)   # ⑩ 舍入与向下取整
```

```output
① [1, 2]
② [2, 2, 2]
③ [1, 2, 3]
④ (1, 2)
⑤ True [2]
⑥ finally try
⑦ [1]
⑧ [[9, 0], [9, 0]]
⑨ {True: 'c'}
⑩ 0 2 2 -4 1
```

几个容易说不清的：

- **⑤** `1 in g` 依次取出 0 和 1，找到就停，剩下只有 2。
- **⑨** 键保留最先放进去的 `True`，值被最后的 `"c"` 覆盖。
- **⑩** Python 的 `//` 是**向下取整**，-3.5 变成 -4，余数与除数同号；Java 是向零取整，`-7 / 2` 得 -3，`-7 % 2` 得 -1。把 Java 的取模代码搬过来时要当心。

## 三、手写代码题

面试里最常让现场写的三样：带参数的装饰器、LRU 缓存、分批处理。

```python
import functools, time
from collections import OrderedDict

def retry(times):                                   # 三层：配置、函数、调用
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(times):
                try:
                    return fn(*args, **kwargs)
                except ConnectionError:
                    if i == times - 1: raise
        return wrapper
    return deco

class LRU:
    def __init__(self, cap): self.cap, self.d = cap, OrderedDict()
    def get(self, k):
        if k not in self.d: return None
        self.d.move_to_end(k)                       # 访问过的移到末尾
        return self.d[k]
    def put(self, k, v):
        self.d[k] = v
        self.d.move_to_end(k)
        if len(self.d) > self.cap:
            self.d.popitem(last=False)              # 淘汰最久没用的

def chunks(items, n):                               # 分批，对任意可迭代对象有效
    batch = []
    for x in items:
        batch.append(x)
        if len(batch) == n:
            yield batch
            batch = []                              # 新建，不能用 clear()
    if batch:
        yield batch                                 # 别忘了最后不满一批的

c = LRU(2); c.put("a", 1); c.put("b", 2); c.get("a"); c.put("c", 3)
print(list(c.d), list(chunks(range(5), 2)))
```

```output
['a', 'c'] [[0, 1], [2, 3], [4]]
```

写完主动说边界：LRU 容量为 0 怎么办、多线程下要加锁；分批为什么不能用 `batch.clear()`（已经交出去的是同一个列表，会被清空）。

## 四、Java 对比题

| 问题 | 回答要点 |
| --- | --- |
| 两边的 `==` 有什么不同 | Java 对引用类型比身份，用 `equals` 比值；Python 的 `==` 比值，`is` 比身份 |
| 传参方式一样吗 | 一样，都是传引用的副本；Python 里没有基本类型，整数也是对象 |
| 多线程差在哪 | Java 线程真正并行；默认构建的 CPython 有 GIL，计算密集要用多进程 |
| 垃圾回收差在哪 | JVM 靠可达性分析；CPython 靠引用计数，再用循环回收器补漏，释放时机更确定 |
| 接口怎么表达 | Java 要显式 `implements`；Python 有方法就行，用 `Protocol` 做静态检查 |
| 装饰器和注解一样吗 | 不一样。注解只是元数据，要有框架去读；装饰器是会执行的函数，直接替换目标 |
| 协程和虚拟线程呢 | 协程要写 `await`，库也得支持异步；虚拟线程照常写阻塞代码，由运行时切换 |

## 例子：把「装饰器」讲三分钟

| 时间 | 讲什么 |
| --- | --- |
| 前 20 秒 | 结论：接收函数、返回函数，`@d` 就是 `f = d(f)`，在定义时执行一次 |
| 1 分钟 | 手写计时装饰器，指出 `*args, **kwargs`、返回结果、`functools.wraps` 三个要点 |
| 1 分钟 | 带参数为什么是三层；两个叠加时，靠近函数的先包、后执行 |
| 40 秒 | 真实用法：给采集接口加重试，只重试网络错误，非幂等的操作不能套；和 Spring AOP 对比 |

讲完大概率会被追问：`wraps` 不写会怎样？能不能装饰 `async` 函数？类能当装饰器吗？答案都在[装饰器](#/core/decorator)那篇里。

## 深化：项目题怎么准备

「讲一个你做过的 Python 项目」比八股更能拉开差距。准备一个能讲清楚数字的：

- **背景**：每 15 分钟采集 5000 块表，原来依次请求，每块约 0.2 秒，一轮要 17 分钟，做不完。
- **动作**：改成 asyncio 加信号量，并发 50；单次超时 3 秒，失败的进入重试队列。
- **结果**：5000 × 0.2 ÷ 50 = 20 秒一轮，留足了余量。
- **代价与反思**：并发 200 时网关开始拒绝连接，所以定在 50；同步的数据库驱动曾经卡住事件循环，后来换成异步驱动。

上面的数字是示例，面试时要换成你自己项目里的真实数据，而且能解释每个数字怎么来的。面试官会顺着数字往下问。

## 常见坑

- **背了结论，不会写代码**：说得出「闭包晚绑定」，却改不对那段 `lambda`。
- **把「有 GIL」说成「Python 没有多线程」**：线程对 I/O 任务非常有用。
- **说「GIL 保证线程安全」**：它只保护解释器内部，`x += 1` 仍然会丢更新。
- **版本信息过时**：`dict` 有序是 3.7 起的语言保证；没有 GIL 的构建是可选的，不是默认。
- **不会就编**：直接说「没用过，按我的理解应该是……」，再给出推理过程，更可信。

## 自测题

> [!QUESTION] 列表和元组有什么区别？
> 列表可变，元组不可变，所以元素都可哈希的元组能当字典的键。语义上，列表放同类的多个东西，元组放一条记录的几个字段。元组略省内存，但这不是选它的主要理由。

> [!QUESTION] 深拷贝和浅拷贝的区别？
> 浅拷贝只新建最外层容器，里面的元素仍然共享；深拷贝递归复制整个结构。元素都不可变时，浅拷贝就够了。

> [!QUESTION] 生成器和列表推导式怎么选？
> 数据量大、只遍历一次，用生成器，内存占用固定。需要多次遍历、取长度、按下标访问，用列表。数据量小时，列表通常还更快。

> [!QUESTION] `*args` 和 `**kwargs` 是什么？
> 定义函数时，分别收集多余的位置参数（元组）和关键字参数（字典）；调用函数时，反过来把容器拆成参数。常用于装饰器转发参数。

> [!QUESTION] `__new__` 和 `__init__` 的区别？
> `__new__` 创建并返回对象，`__init__` 初始化已经创建好的对象。平时只写 `__init__`；继承 `str`、`tuple` 这类不可变类型，或者要控制实例创建时，才需要 `__new__`。

> [!QUESTION] 怎么实现单例？
> 首选模块级变量，模块只会执行一次，天然单例。需要延迟创建时，写一个加了 `functools.cache` 的工厂函数。重写 `__new__` 或用元类也能做，但多数情况是过度设计。

> [!QUESTION] `with` 语句做了什么？
> 进入时调用 `__enter__`，返回值绑定给 `as` 后的名字；退出时一定调用 `__exit__`，不论有没有异常。`__exit__` 返回真值会吞掉异常。相当于 Java 的 try-with-resources。

> [!QUESTION] asyncio 和多线程怎么选？
> 都适合 I/O 密集。连接数上千、依赖库支持异步，用 asyncio，开销小、切换点明确。只有同步库、并发几十个，用线程池更省事。计算密集两者都不合适，用多进程。

> [!QUESTION] Python 怎么管理内存？
> 引用计数为主，归零立即释放；循环引用由分代的循环回收器处理；小对象由专门的分配器从内存池里分配。内存涨上去降不下来不一定是泄漏，要看重复执行时是否持续增长。

> [!QUESTION] 接口突然变慢，你怎么排查？
> 先分清时间花在等待还是计算：看日志里各段耗时，或用 `py-spy dump` 看线程停在哪一行。等数据库就查慢 SQL 和循环查库；异步服务里检查有没有阻塞调用；是计算就用 `cProfile` 找热点。改完用同样的数据再测一次。
