---
level: 进阶
tags: [NumPy, 向量化, 广播, 视图]
summary: 数组为什么快，axis 怎么理解，广播的三条规则，以及视图与副本这个最隐蔽的坑。
---

# NumPy：数组、广播与向量化

> [!ABSTRACT] 一句话版本
> - 数组里的数类型相同、连续存放，运算循环在 C 里执行，所以快一两个数量级。
> - 别写 `for`，把「对每个元素做什么」写成对整个数组的运算。
> - 切片得到的是**视图**，改它会改到原数组；用条件或下标列表取出来的才是副本。

## 一、数组和列表差在哪

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：list 存引用、对象分散，ndarray 把数值连续存放">
<text class="tb" x="20" y="24" dominant-baseline="middle">list：数组里存的是引用，数值对象散在各处</text>
<rect class="b1" x="20" y="40" width="56" height="32"/>
<text class="tb" x="48" y="56" text-anchor="middle" dominant-baseline="middle">·</text>
<rect class="b1" x="76" y="40" width="56" height="32"/>
<text class="tb" x="104" y="56" text-anchor="middle" dominant-baseline="middle">·</text>
<rect class="b1" x="132" y="40" width="56" height="32"/>
<text class="tb" x="160" y="56" text-anchor="middle" dominant-baseline="middle">·</text>
<rect class="b1" x="188" y="40" width="56" height="32"/>
<text class="tb" x="216" y="56" text-anchor="middle" dominant-baseline="middle">·</text>
<rect class="b" x="60" y="96" width="96" height="30" rx="5"/>
<text class="ts" x="108" y="111" text-anchor="middle" dominant-baseline="middle">float 1.5</text>
<line class="l" x1="48" y1="56" x2="108" y2="96" marker-end="url(#arr)"/>
<rect class="b" x="210" y="96" width="96" height="30" rx="5"/>
<text class="ts" x="258" y="111" text-anchor="middle" dominant-baseline="middle">float 2.5</text>
<line class="l" x1="104" y1="56" x2="258" y2="96" marker-end="url(#arr)"/>
<rect class="b" x="330" y="96" width="96" height="30" rx="5"/>
<text class="ts" x="378" y="111" text-anchor="middle" dominant-baseline="middle">float 3.5</text>
<line class="l" x1="160" y1="56" x2="378" y2="96" marker-end="url(#arr)"/>
<rect class="b" x="470" y="96" width="96" height="30" rx="5"/>
<text class="ts" x="518" y="111" text-anchor="middle" dominant-baseline="middle">float 4.5</text>
<line class="l" x1="216" y1="56" x2="518" y2="96" marker-end="url(#arr)"/>
<text class="tb" x="20" y="164" dominant-baseline="middle">ndarray：同一类型的数值紧挨着，一次能取一批</text>
<rect class="b2" x="20" y="180" width="90" height="32"/>
<text class="tb" x="65" y="196" text-anchor="middle" dominant-baseline="middle">1.5</text>
<rect class="b2" x="110" y="180" width="90" height="32"/>
<text class="tb" x="155" y="196" text-anchor="middle" dominant-baseline="middle">2.5</text>
<rect class="b2" x="200" y="180" width="90" height="32"/>
<text class="tb" x="245" y="196" text-anchor="middle" dominant-baseline="middle">3.5</text>
<rect class="b2" x="290" y="180" width="90" height="32"/>
<text class="tb" x="335" y="196" text-anchor="middle" dominant-baseline="middle">4.5</text>
<text class="ts" x="400" y="196" dominant-baseline="middle">每个 8 字节，共 32 字节 + 固定的头部信息</text>
</svg>
<figcaption>图 1：紧挨着存放，省掉逐个找对象和检查类型的时间</figcaption>
</figure>

```pycon
>>> import numpy as np
>>> a = np.array([1.5, 2.5, 3.5, 4.5])
>>> a.dtype, a.shape, a.nbytes
(dtype('float64'), (4,), 32)
>>> a * 2, a > 2                     # 运算作用于每个元素
(array([3., 5., 7., 9.]), array([False,  True,  True,  True]))
>>> [1.5, 2.5] * 2                   # 列表的 * 是重复
[1.5, 2.5, 1.5, 2.5]
```

所有元素类型必须一致，由 `dtype` 决定。整数类型有固定范围，**溢出时会绕回，不报错**：

```pycon
>>> np.array([32767], dtype=np.int16) + np.array([1], dtype=np.int16)
array([-32768], dtype=int16)
```

解析设备寄存器时经常用 `int16`，做累加前先 `astype(np.int64)`。

## 二、axis：沿着哪个方向压缩

`axis=k` 的意思是**把第 k 维消掉**。3 块表、4 个时段的用电量：

```pycon
>>> kwh = np.array([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]])   # (3 块表, 4 个时段)
>>> kwh.sum(axis=0)                  # 消掉「表」这一维，剩 4 个时段的合计
array([15, 18, 21, 24])
>>> kwh.sum(axis=1)                  # 消掉「时段」，剩 3 块表的合计
array([10, 26, 42])
>>> kwh.max(axis=1, keepdims=True).shape
(3, 1)
```

别去记「0 是行还是列」，看形状最稳：`(3, 4)` 对 `axis=0` 求和，去掉 3，剩 `(4,)`。

## 三、广播：形状不同也能运算

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 2：形状 (3,1) 与 (4,) 的两个数组广播成 (3,4)">
<rect class="b1" x="40" y="44" width="54" height="36"/>
<text class="tb" x="67" y="62" text-anchor="middle" dominant-baseline="middle">10</text>
<rect class="b1" x="40" y="80" width="54" height="36"/>
<text class="tb" x="67" y="98" text-anchor="middle" dominant-baseline="middle">20</text>
<rect class="b1" x="40" y="116" width="54" height="36"/>
<text class="tb" x="67" y="134" text-anchor="middle" dominant-baseline="middle">30</text>
<text class="tm" x="67" y="176" text-anchor="middle" dominant-baseline="middle">(3, 1)</text>
<text class="th" x="130" y="98" text-anchor="middle" dominant-baseline="middle">+</text>
<rect class="b3" x="166" y="80" width="54" height="36"/>
<text class="tb" x="193" y="98" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b3" x="220" y="80" width="54" height="36"/>
<text class="tb" x="247" y="98" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b3" x="274" y="80" width="54" height="36"/>
<text class="tb" x="301" y="98" text-anchor="middle" dominant-baseline="middle">3</text>
<rect class="b3" x="328" y="80" width="54" height="36"/>
<text class="tb" x="355" y="98" text-anchor="middle" dominant-baseline="middle">4</text>
<text class="tm" x="274" y="140" text-anchor="middle" dominant-baseline="middle">(4,) → (1, 4)</text>
<text class="th" x="420" y="98" text-anchor="middle" dominant-baseline="middle">=</text>
<rect class="b2" x="470" y="44" width="60" height="36"/>
<text class="tb" x="500" y="62" text-anchor="middle" dominant-baseline="middle">11</text>
<rect class="b2" x="530" y="44" width="60" height="36"/>
<text class="tb" x="560" y="62" text-anchor="middle" dominant-baseline="middle">12</text>
<rect class="b2" x="590" y="44" width="60" height="36"/>
<text class="tb" x="620" y="62" text-anchor="middle" dominant-baseline="middle">13</text>
<rect class="b2" x="650" y="44" width="60" height="36"/>
<text class="tb" x="680" y="62" text-anchor="middle" dominant-baseline="middle">14</text>
<rect class="b2" x="470" y="80" width="60" height="36"/>
<text class="tb" x="500" y="98" text-anchor="middle" dominant-baseline="middle">21</text>
<rect class="b2" x="530" y="80" width="60" height="36"/>
<text class="tb" x="560" y="98" text-anchor="middle" dominant-baseline="middle">22</text>
<rect class="b2" x="590" y="80" width="60" height="36"/>
<text class="tb" x="620" y="98" text-anchor="middle" dominant-baseline="middle">23</text>
<rect class="b2" x="650" y="80" width="60" height="36"/>
<text class="tb" x="680" y="98" text-anchor="middle" dominant-baseline="middle">24</text>
<rect class="b2" x="470" y="116" width="60" height="36"/>
<text class="tb" x="500" y="134" text-anchor="middle" dominant-baseline="middle">31</text>
<rect class="b2" x="530" y="116" width="60" height="36"/>
<text class="tb" x="560" y="134" text-anchor="middle" dominant-baseline="middle">32</text>
<rect class="b2" x="590" y="116" width="60" height="36"/>
<text class="tb" x="620" y="134" text-anchor="middle" dominant-baseline="middle">33</text>
<rect class="b2" x="650" y="116" width="60" height="36"/>
<text class="tb" x="680" y="134" text-anchor="middle" dominant-baseline="middle">34</text>
<text class="tm" x="590" y="176" text-anchor="middle" dominant-baseline="middle">(3, 4)</text>
<text class="ts" x="380" y="24" text-anchor="middle" dominant-baseline="middle">长度为 1 的维度会被「拉长」去匹配对方，不真的复制数据</text>
</svg>
<figcaption>图 2：两边各把长度为 1 的那一维拉长</figcaption>
</figure>

规则：**从最右边的维度开始对齐**，每一维要么相等，要么其中一个是 1，要么缺失（当作 1）。

| 左边 | 右边 | 结果 | 说明 |
| --- | --- | --- | --- |
| `(3, 4)` | 标量 | `(3, 4)` | 每个元素都加 |
| `(3, 4)` | `(4,)` | `(3, 4)` | 每行加同一组 |
| `(3, 4)` | `(3, 1)` | `(3, 4)` | 每列加同一组 |
| `(3, 4)` | `(3,)` | **报错** | 最右边 4 和 3 对不上 |

```pycon
>>> share = kwh / kwh.sum(axis=1, keepdims=True)     # 每块表各时段的占比
>>> share.round(2)
array([[0.1 , 0.2 , 0.3 , 0.4 ],
       [0.19, 0.23, 0.27, 0.31],
       [0.21, 0.24, 0.26, 0.29]])
>>> kwh / kwh.sum(axis=1)
Traceback (most recent call last):
  ...
ValueError: operands could not be broadcast together with shapes (3,4) (3,) 
```

`keepdims=True` 保留长度为 1 的维度，刚好能广播回去。

> [!WARNING] 最危险的是不报错的情况
> 如果 `kwh` 是 4×4 的方阵，`kwh / kwh.sum(axis=1)` 形状能对上，但除的方向是错的，结果悄悄算错。涉及按行归一化时，一律写 `keepdims=True`。

## 四、条件与选择

```pycon
>>> v = np.array([229.0, np.nan, 251.0, 187.0])
>>> v[(v > 198) & (v < 242)]                     # 用 & |，两边都要加括号
array([229.])
>>> np.where(v > 242, 242, v)                    # 向量化的三元表达式
array([229.,  nan, 242., 187.])
>>> np.nanmean(v).round(1), v.mean()             # 有一个 nan，普通均值就是 nan
(np.float64(222.3), np.float64(nan))
>>> np.nan == np.nan, np.isnan(v).sum()          # 判断缺失只能用 isnan
(False, np.int64(1))
```

`and`、`or` 不能用于数组，因为它们要把整个数组变成一个真假值，会报 `The truth value of an array … is ambiguous`。

## 例子：不写循环找出电压越限的时段

国内 220 V 单相供电电压的允许偏差是 +7% 到 -10%，即 198.0～235.4 V。找出越限点，并统计连续越限了几段：

```python
v = np.array([230, 236, 238, 231, 197, 230, 237, 237])
bad = (v < 198.0) | (v > 235.4)
print(bad.astype(int))

edge = np.diff(np.concatenate(([0], bad.astype(int), [0])))   # 两头补 0
starts, ends = np.flatnonzero(edge == 1), np.flatnonzero(edge == -1)
print([(int(s), int(e)) for s, e in zip(starts, ends)])       # 左闭右开
print("最长", (ends - starts).max(), "点，合格率", 1 - bad.mean())
```

```output
[0 1 1 0 1 0 1 1]
[(1, 3), (4, 5), (6, 8)]
最长 2 点，合格率 0.375
```

| 下标 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 末尾 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 电压 | 230 | 236 | 238 | 231 | 197 | 230 | 237 | 237 | |
| 越限 | 0 | 1 | 1 | 0 | 1 | 0 | 1 | 1 | |
| 差分 | 0 | **1** | 0 | **-1** | **1** | **-1** | **1** | 0 | **-1** |

差分为 1 的地方是一段的开始，为 -1 的地方是一段的结束。两头补 0，是为了让紧贴开头或结尾的越限也能配成对；不补的话，最后一段 `(6, 8)` 就没有终点。

「差分找边界」这个技巧很通用：停机时段、连续过载、信号上升沿，都可以这样求。

## 深化：视图与副本

切片不复制数据，只是换一种方式看同一块内存：

```pycon
>>> a = np.arange(6)
>>> s = a[1:4]                    # 视图
>>> s[0] = 99
>>> a
array([ 0, 99,  2,  3,  4,  5])
>>> f = a[[1, 2]]                 # 下标列表：副本
>>> f[0] = -1
>>> a[1], np.shares_memory(a, s), np.shares_memory(a, f)
(np.int64(99), True, False)
```

| 操作 | 得到 |
| --- | --- |
| `a[1:4]`、`a[::2]`、`a.T`、大多数 `reshape` | 视图 |
| `a[[1, 2]]`、`a[a > 0]`、`a.copy()`、`a + 0` | 副本 |

列表的切片是副本，NumPy 的是视图，**写法一样，行为相反**。这样设计是为了省内存，代价有两个：改动会传回去；只要小视图还在，后面那个大数组就不能释放。从 1 GB 的数组里切出 10 个数长期保存，记得 `.copy()`。

矩阵按行连续存放，所以按行遍历比按列快。这和 CPU 缓存行有关，见[组成原理笔记](https://hhb97.github.io/coa-notes/)。

## 常见坑

- **`dtype=object`**：混进了字符串或长短不一的子列表，向量化全部失效，速度退回纯 Python。
- **用 `==` 判断浮点数组相等**：用 `np.allclose`。
- **循环里 `np.append`**：每次复制整个数组。先收集到列表，最后 `np.array`。
- **随机数用 `np.random.seed`**：它是全局状态，多处使用会互相影响。用 `rng = np.random.default_rng(42)`。
- **`int8`、`int16` 直接求平均或相减**：相减可能溢出，先转成更宽的类型。

## 自测题

> [!QUESTION] 形状 `(5, 1, 3)` 和 `(4, 3)` 能广播吗？结果是什么形状？
> 能。右对齐后是 `(5, 1, 3)` 与 `(1, 4, 3)`：3 与 3 相等，1 与 4 取 4，5 与 1 取 5，结果是 `(5, 4, 3)`。

> [!QUESTION] `kwh / kwh.sum(axis=1)` 在 4×4 的数组上为什么危险？
> 求和结果是 `(4,)`，会按列对齐广播，等于第 j 列除以第 j 行的合计。形状合法所以不报错，但每行加起来不是 1。应加 `keepdims=True`。

> [!QUESTION] `b = a[a > 0]; b[0] = 9` 会改到 `a` 吗？`a[a > 0] = 9` 呢？
> 前者不会，条件取值得到的是副本。后者会，写在赋值左边时是直接对 `a` 的相应位置写入。

> [!QUESTION] 例子里如果不在两头补 0 会怎样？
> 开头或结尾就处于越限状态时，会缺少一个起点或终点，`starts` 和 `ends` 数量不等，配对错位或漏掉一段。

> [!QUESTION] 一千万个 `float64` 占多少内存？换成 `float32` 呢？
> 8 字节 × 1000 万 = 80 MB，`float32` 是 40 MB。`float32` 约有 7 位有效数字，存电压电流足够，但做长时间电量累加时误差会变明显。
