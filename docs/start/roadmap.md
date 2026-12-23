---
level: 基础
tags: [学习路线, Java 对照, 动态类型]
summary: 用一段电表读数统计对照 Java 与 Python，看清最该转变的五个习惯，以及 25 篇笔记的阅读顺序。
---

# 学习路线：从 Java 到 Python

> [!ABSTRACT] 一句话版本
> - 语法两天能看懂，真正要改的是**习惯**：变量没有类型、一切是对象、协议代替接口。
> - 错误从编译期挪到了运行期，所以类型注解、测试和静态检查不是可选项。
> - 先读语言核心，再按方向选：做接口看并发与 FastAPI，做数据看 NumPy 与 pandas。

## 一、七个阶段

<figure class="fig">
<svg viewBox="0 0 760 236" class="dg" role="img" aria-label="图 1：七个阶段的学习顺序与每阶段要解决的问题">
<rect class="b1" x="20" y="30" width="168" height="62" rx="8"/>
<text class="tb" x="104" y="51" text-anchor="middle" dominant-baseline="middle">① 入门</text>
<text class="ts" x="104" y="72" text-anchor="middle" dominant-baseline="middle">环境装对，语法看懂</text>
<line class="l" x1="188" y1="61" x2="204" y2="61" marker-end="url(#arr)"/>
<rect class="b2" x="204" y="30" width="168" height="62" rx="8"/>
<text class="tb" x="288" y="51" text-anchor="middle" dominant-baseline="middle">② 语言核心</text>
<text class="ts" x="288" y="72" text-anchor="middle" dominant-baseline="middle">引用、容器、生成器</text>
<line class="l" x1="372" y1="61" x2="388" y2="61" marker-end="url(#arr)"/>
<rect class="b3" x="388" y="30" width="168" height="62" rx="8"/>
<text class="tb" x="472" y="51" text-anchor="middle" dominant-baseline="middle">③ 对象与类型</text>
<text class="ts" x="472" y="72" text-anchor="middle" dominant-baseline="middle">dataclass、协议、注解</text>
<line class="l" x1="556" y1="61" x2="572" y2="61" marker-end="url(#arr)"/>
<rect class="b5" x="572" y="30" width="168" height="62" rx="8"/>
<text class="tb" x="656" y="51" text-anchor="middle" dominant-baseline="middle">④ 并发</text>
<text class="ts" x="656" y="72" text-anchor="middle" dominant-baseline="middle">线程、进程、协程</text>
<rect class="b1" x="112" y="146" width="168" height="62" rx="8"/>
<text class="tb" x="196" y="167" text-anchor="middle" dominant-baseline="middle">⑤ 工程化</text>
<text class="ts" x="196" y="188" text-anchor="middle" dominant-baseline="middle">结构、测试、性能</text>
<line class="l" x1="280" y1="177" x2="296" y2="177" marker-end="url(#arr)"/>
<rect class="b2" x="296" y="146" width="168" height="62" rx="8"/>
<text class="tb" x="380" y="167" text-anchor="middle" dominant-baseline="middle">⑥ 数据与服务</text>
<text class="ts" x="380" y="188" text-anchor="middle" dominant-baseline="middle">NumPy、pandas、接口</text>
<line class="l" x1="464" y1="177" x2="480" y2="177" marker-end="url(#arr)"/>
<rect class="b3" x="480" y="146" width="168" height="62" rx="8"/>
<text class="tb" x="564" y="167" text-anchor="middle" dominant-baseline="middle">⑦ 原理与面试</text>
<text class="ts" x="564" y="188" text-anchor="middle" dominant-baseline="middle">内存管理、高频题</text>
<line class="l" x1="656" y1="92" x2="656" y2="119"/>
<line class="l" x1="656" y1="119" x2="196" y2="119"/>
<line class="l" x1="196" y1="119" x2="196" y2="146" marker-end="url(#arr)"/>
</svg>
<figcaption>图 1：七个阶段。上排是语言本身，下排是用它干活</figcaption>
</figure>

②是地基。很多人跳过它直接学框架，后面遇到「默认参数怎么记住了上次的值」「列表改一个变两个」时，只能靠试。

## 二、最大的差别：错误什么时候暴露

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 2：同一段 Java 与 Python 代码从源码到执行的过程对比">
<text class="tb" x="20" y="42" dominant-baseline="middle">Java</text>
<text class="tb" x="20" y="142" dominant-baseline="middle">Python</text>
<rect class="b" x="90" y="20" width="142" height="56" rx="8"/>
<text class="tb" x="161" y="38" text-anchor="middle" dominant-baseline="middle">Order.java</text>
<text class="ts" x="161" y="59" text-anchor="middle" dominant-baseline="middle">源码</text>
<line class="l" x1="232" y1="48" x2="256" y2="48" marker-end="url(#arr)"/>
<rect class="b1" x="256" y="20" width="142" height="56" rx="8"/>
<text class="tb" x="327" y="38" text-anchor="middle" dominant-baseline="middle">javac 编译</text>
<text class="ts" x="327" y="59" text-anchor="middle" dominant-baseline="middle">类型错误在这里报</text>
<line class="l" x1="398" y1="48" x2="422" y2="48" marker-end="url(#arr)"/>
<rect class="b" x="422" y="20" width="142" height="56" rx="8"/>
<text class="tb" x="493" y="38" text-anchor="middle" dominant-baseline="middle">Order.class</text>
<text class="ts" x="493" y="59" text-anchor="middle" dominant-baseline="middle">字节码文件</text>
<line class="l" x1="564" y1="48" x2="588" y2="48" marker-end="url(#arr)"/>
<rect class="b2" x="588" y="20" width="142" height="56" rx="8"/>
<text class="tb" x="659" y="38" text-anchor="middle" dominant-baseline="middle">JVM</text>
<text class="ts" x="659" y="59" text-anchor="middle" dominant-baseline="middle">解释 + JIT</text>
<rect class="b" x="90" y="120" width="142" height="56" rx="8"/>
<text class="tb" x="161" y="138" text-anchor="middle" dominant-baseline="middle">order.py</text>
<text class="ts" x="161" y="159" text-anchor="middle" dominant-baseline="middle">源码</text>
<line class="l" x1="232" y1="148" x2="256" y2="148" marker-end="url(#arr)"/>
<rect class="b3" x="256" y="120" width="142" height="56" rx="8"/>
<text class="tb" x="327" y="138" text-anchor="middle" dominant-baseline="middle">导入时编译</text>
<text class="ts" x="327" y="159" text-anchor="middle" dominant-baseline="middle">只查语法</text>
<line class="l" x1="398" y1="148" x2="422" y2="148" marker-end="url(#arr)"/>
<rect class="b" x="422" y="120" width="142" height="56" rx="8"/>
<text class="tb" x="493" y="138" text-anchor="middle" dominant-baseline="middle">__pycache__</text>
<text class="ts" x="493" y="159" text-anchor="middle" dominant-baseline="middle">字节码缓存</text>
<line class="l" x1="564" y1="148" x2="588" y2="148" marker-end="url(#arr)"/>
<rect class="b2" x="588" y="120" width="142" height="56" rx="8"/>
<text class="tb" x="659" y="138" text-anchor="middle" dominant-baseline="middle">CPython</text>
<text class="ts" x="659" y="159" text-anchor="middle" dominant-baseline="middle">逐条解释执行</text>
<text class="ts" x="327" y="92" text-anchor="middle" dominant-baseline="middle">编译期就能发现 "abc" - 1</text>
<text class="ts" x="660" y="192" text-anchor="middle" dominant-baseline="middle">运行到那一行才抛 TypeError</text>
</svg>
<figcaption>图 2：Python 也编译成字节码，但导入时只查语法，类型错误要到执行时才出现</figcaption>
</figure>

Python 也有编译这一步，但只检查语法，不检查类型：

```pycon
>>> def bill(kwh):
...     return kwh - 1
...
>>> bill("abc")
Traceback (most recent call last):
  ...
TypeError: unsupported operand type(s) for -: 'str' and 'int'
```

函数定义时没有任何提示，调用到那一行才报错。如果这行代码藏在一个很少走到的分支里，它可能上线几个月后才炸。补救办法有三层：

| 层次 | 做法 | 能抓到什么 |
| --- | --- | --- |
| 写代码时 | [类型注解](#/oop/typing) + mypy / Pyright | 类型不匹配、漏判 `None` |
| 提交前 | [pytest](#/eng/testing) | 逻辑错误、边界条件 |
| 运行时 | 在入口处用 Pydantic 校验外部数据 | 脏数据、缺字段 |

## 三、五个要改的习惯

| Java 的习惯 | Python 的做法 | 细节在哪篇 |
| --- | --- | --- |
| 变量有类型，存的是值或引用 | 变量只是名字，永远指向一个对象 | [对象模型](#/core/object-model) |
| 给每个字段写 getter / setter | 直接公开字段，需要校验时再改成 `property` | [类与属性](#/oop/class) |
| `implements` 接口才能传进去 | 有对应方法就行（鸭子类型），用 `Protocol` 描述 | [协议](#/oop/protocol) |
| `for (int i = 0; …)` 加下标 | 直接遍历元素，要下标用 `enumerate` | [语法速通](#/start/syntax) |
| CPU 密集就开线程池 | 默认构建有 GIL，CPU 密集要用多进程 | [GIL](#/conc/gil) |

> [!TIP] 别把 Java 翻译成 Python
> 一个只有两个方法、其中一个还是构造函数的类，在 Python 里通常就是一个函数。单例通常就是一个模块级变量。工具类通常就是一个模块。

## 例子：同一个需求，两种写法

需求：给一批电表读数，按电表汇总用电量，去掉负数的异常值，按用电量从高到低输出。

Java 写法（示意）：

```java
Map<String, Double> total = new HashMap<>();
for (Reading r : readings) {
    if (r.kwh() < 0) continue;
    total.merge(r.meter(), r.kwh(), Double::sum);
}
total.entrySet().stream()
     .sorted(Map.Entry.<String, Double>comparingByValue().reversed())
     .forEach(e -> System.out.printf("%s %.1f%n", e.getKey(), e.getValue()));
```

Python 写法：

```python
from collections import defaultdict

readings = [("M1", 12.5), ("M2", 30.0), ("M1", 7.5), ("M3", -1.0), ("M3", 4.2)]

total = defaultdict(float)          # 取不到的键自动得到 0.0
for meter, kwh in readings:         # 直接把元组拆成两个名字
    if kwh < 0:
        continue
    total[meter] += kwh

for meter, kwh in sorted(total.items(), key=lambda kv: kv[1], reverse=True):
    print(f"{meter} {kwh:.1f}")
```

```output
M2 30.0
M1 20.0
M3 4.2
```

逐步看 `total` 的变化：

| 读到 | 判断 | total |
| --- | --- | --- |
| M1, 12.5 | 正常 | `{M1: 12.5}` |
| M2, 30.0 | 正常 | `{M1: 12.5, M2: 30.0}` |
| M1, 7.5 | 正常 | `{M1: 20.0, M2: 30.0}` |
| M3, -1.0 | 负数，跳过 | 不变，此时**还没有 M3 这个键** |
| M3, 4.2 | 正常 | `{M1: 20.0, M2: 30.0, M3: 4.2}` |

少掉的代码主要来自三处：不用声明类型、`defaultdict` 代替 `merge`、元组解包代替一个只装两个字段的类。

## 深化：动态类型换来了什么，又付出了什么

`bill` 函数没写类型，所以整数、浮点数、`Decimal` 都能传进去，不需要重载三个版本：

```pycon
>>> from decimal import Decimal
>>> bill(10), bill(10.5), bill(Decimal("10.10"))
(9, 9.5, Decimal('9.10'))
```

代价有两个。

1. **慢**。每次做减法，解释器都要先看两边是什么类型，再找对应的实现。纯 Python 的数值循环通常比 Java 慢一到两个数量级。解决办法不是硬扛，而是把循环交给 C 写的库，见 [NumPy](#/app/numpy)。
2. **重构没有保障**。改了一个方法名，没有编译器告诉你还有哪些地方在调用。项目一大，类型注解加静态检查就是必需品。

所以比较实际的定位是：**胶水、数据处理、脚本、AI 应用用 Python；高并发的核心交易链路留给 Java**。两边通过 HTTP 或消息队列对接。

## 常见坑

- **拿 Python 2 的资料学**：看到 `print "x"`（没有括号）就关掉，Python 2 在 2020 年已经停止维护。
- **以为缩进只是风格**：缩进就是语法，少一级缩进代码照样能跑，但逻辑已经变了。
- **写了类型注解就以为有保障**：注解在运行时默认不检查，要配合静态检查工具。
- **什么都写成类**：先写函数，等到有「状态 + 多个操作」时再改成类。

## 自测题

> [!QUESTION] Python 是解释型语言，为什么目录里会出现 `__pycache__`？
> Python 会先把源码编译成字节码再解释执行。被 `import` 的模块，字节码会缓存到 `__pycache__/*.pyc`，下次源码没变就跳过编译。它只加快启动，不加快执行；直接运行的入口脚本不会写缓存。

> [!QUESTION] `bill("abc")` 为什么定义时不报错？怎样提前发现？
> 编译阶段只检查语法，`kwh - 1` 语法上没问题，类型要到执行减法时才知道。提前发现的办法是写成 `def bill(kwh: float) -> float`，再用 mypy 或 Pyright 检查调用处。

> [!QUESTION] 例子里处理到 `("M3", -1.0)` 时，`total` 里有没有 `M3`？
> 没有。`continue` 在访问 `total[meter]` 之前执行，`defaultdict` 只有在用 `[]` 取不存在的键时才会创建默认值。

> [!QUESTION] 什么场景不适合用 Python？
> 大量 CPU 计算又没有现成的 C 扩展可用、对延迟抖动很敏感、需要单进程吃满多核的服务。这些场景留给 Java、Go 或 C++，Python 通过接口调用它们。
