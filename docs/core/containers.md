---
level: 基础
tags: [list, dict, set, 复杂度]
summary: 四种内置容器怎么选、每个操作要多少时间、dict 为什么保持插入顺序，以及遍历时修改的后果。
---

# 内置容器：list、dict 与 set

> [!ABSTRACT] 一句话版本
> - `list` 是动态数组，尾部快、头部慢；`dict` 和 `set` 是哈希表，查找平均 O(1)。
> - `dict` 保证按**插入顺序**遍历（3.7 起写进语言规范），但它不是按键排序。
> - 频繁做 `x in 列表` 时，先转成 `set`，这是最常见也最划算的优化。

## 一、怎么选

| 需求 | 用什么 | Java 里相近的 |
| --- | --- | --- |
| 有顺序、会增删改 | `list` | `ArrayList` |
| 一组固定字段，不修改 | `tuple`，字段多就用 dataclass | `record` |
| 按键查值 | `dict` | `LinkedHashMap`（因为保持插入顺序） |
| 去重、判断是否存在 | `set` | `HashSet` |
| 两端进出 | `collections.deque` | `ArrayDeque` |
| 总要取最小的 | `heapq` | `PriorityQueue` |

## 二、每个操作要多少时间

| 操作 | list | dict / set | 说明 |
| --- | --- | --- | --- |
| 按下标 / 键取值 | O(1) | 平均 O(1) | |
| `x in c` | **O(n)** | 平均 O(1) | 差距最大的一项 |
| 尾部追加 / 插入新键 | 均摊 O(1) | 均摊 O(1) | 满了要扩容搬迁 |
| 头部插入 `insert(0, x)` | **O(n)** | 无 | 后面全部要后移，用 `deque.appendleft` |
| 删除中间元素 | O(n) | 平均 O(1) | |
| 排序 | O(n log n) | 无 | Timsort，稳定，部分有序时更快 |

用计数代替计时，能稳定地看出 `in` 的差距：

```python
class Counted:
    """每次 == 比较都记一次数"""
    calls = 0
    def __init__(self, v): self.v = v
    def __hash__(self): return hash(self.v)
    def __eq__(self, other):
        Counted.calls += 1
        return self.v == other.v

items = [Counted(i) for i in range(1000)]
as_set = set(items)

Counted.calls = 0; Counted(999) in items;  print("list 比较次数", Counted.calls)
Counted.calls = 0; Counted(999) in as_set; print("set  比较次数", Counted.calls)
```

```output
list 比较次数 1000
set  比较次数 1
```

## 三、dict 的内部结构

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：dict 的内部结构：稀疏的索引表加一个按插入顺序排列的条目数组">
<text class="t" x="20" y="24" dominant-baseline="middle">索引表（按哈希定位，存条目下标）</text>
<rect class="b" x="20" y="42" width="62" height="34"/>
<text class="tb" x="51" y="59" text-anchor="middle" dominant-baseline="middle">–</text>
<rect class="b1" x="82" y="42" width="62" height="34"/>
<text class="tb" x="113" y="59" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b" x="144" y="42" width="62" height="34"/>
<text class="tb" x="175" y="59" text-anchor="middle" dominant-baseline="middle">–</text>
<rect class="b" x="206" y="42" width="62" height="34"/>
<text class="tb" x="237" y="59" text-anchor="middle" dominant-baseline="middle">–</text>
<rect class="b1" x="268" y="42" width="62" height="34"/>
<text class="tb" x="299" y="59" text-anchor="middle" dominant-baseline="middle">0</text>
<rect class="b" x="330" y="42" width="62" height="34"/>
<text class="tb" x="361" y="59" text-anchor="middle" dominant-baseline="middle">–</text>
<rect class="b1" x="392" y="42" width="62" height="34"/>
<text class="tb" x="423" y="59" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b" x="454" y="42" width="62" height="34"/>
<text class="tb" x="485" y="59" text-anchor="middle" dominant-baseline="middle">–</text>
<text class="t" x="20" y="120" dominant-baseline="middle">条目数组（按插入顺序）</text>
<rect class="b" x="60" y="136" width="120" height="28"/>
<text class="ts" x="120" y="150" text-anchor="middle" dominant-baseline="middle">hash(M1)</text>
<rect class="b2" x="180" y="136" width="80" height="28"/>
<text class="tm" x="220" y="150" text-anchor="middle" dominant-baseline="middle">"M1"</text>
<rect class="b3" x="260" y="136" width="80" height="28"/>
<text class="tm" x="300" y="150" text-anchor="middle" dominant-baseline="middle">12.5</text>
<text class="ts" x="40" y="150" text-anchor="middle" dominant-baseline="middle">0</text>
<rect class="b" x="60" y="164" width="120" height="28"/>
<text class="ts" x="120" y="178" text-anchor="middle" dominant-baseline="middle">hash(M2)</text>
<rect class="b2" x="180" y="164" width="80" height="28"/>
<text class="tm" x="220" y="178" text-anchor="middle" dominant-baseline="middle">"M2"</text>
<rect class="b3" x="260" y="164" width="80" height="28"/>
<text class="tm" x="300" y="178" text-anchor="middle" dominant-baseline="middle">30.0</text>
<text class="ts" x="40" y="178" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b" x="60" y="192" width="120" height="28"/>
<text class="ts" x="120" y="206" text-anchor="middle" dominant-baseline="middle">hash(M3)</text>
<rect class="b2" x="180" y="192" width="80" height="28"/>
<text class="tm" x="220" y="206" text-anchor="middle" dominant-baseline="middle">"M3"</text>
<rect class="b3" x="260" y="192" width="80" height="28"/>
<text class="tm" x="300" y="206" text-anchor="middle" dominant-baseline="middle">4.2</text>
<text class="ts" x="40" y="206" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="nf" x="380" y="130" width="360" height="90" rx="8"/>
<text class="tb" x="396" y="152" dominant-baseline="middle">查 d["M2"]：</text>
<text class="t" x="396" y="175" dominant-baseline="middle">哈希 → 索引表某格得到 1</text>
<text class="t" x="396" y="198" dominant-baseline="middle">→ 条目 1 → 比较键 → 30.0</text>
</svg>
<figcaption>图 1：查找走索引表，遍历走条目数组，所以又快又有序</figcaption>
</figure>

CPython 从 3.6 起把字典拆成两部分：一张稀疏的索引表，只存很小的整数；一个紧凑的条目数组，按插入顺序放「哈希、键、值」。遍历时直接扫条目数组，所以天然保持插入顺序，也更省内存。

```pycon
>>> d = {"M2": 30.0, "M1": 12.5}
>>> d["M3"] = 4.2
>>> d["M2"] = 31.0          # 改已有的键，位置不变
>>> list(d)
['M2', 'M1', 'M3']
>>> del d["M2"]; d["M2"] = 1.0   # 删了重插，排到最后
>>> list(d)
['M1', 'M3', 'M2']
```

键必须**可哈希**：有 `__hash__`，并且相等的两个对象哈希值也相等。这和 Java 要求同时重写 `equals`、`hashCode` 是同一条规则。

```pycon
>>> {[1, 2]: "x"}
Traceback (most recent call last):
  ...
TypeError: unhashable type: 'list'
>>> {1: "int", 1.0: "float", True: "bool"}   # 三个键相等且哈希相同，只剩一个
{1: 'bool'}
```

## 四、取值、计数与分组

```pycon
>>> d = {"a": 1}
>>> d.get("b"), d.get("b", 0)         # 取不到返回 None 或默认值
(None, 0)
>>> d.setdefault("list", []).append(5)  # 没有就先放进去，再返回
>>> d
{'a': 1, 'list': [5]}
>>> from collections import Counter, defaultdict
>>> Counter(["过载", "掉线", "过载"]).most_common(1)
[('过载', 2)]
>>> groups = defaultdict(list)
>>> for name, phase in [("M1", "A"), ("M2", "B"), ("M3", "A")]:
...     groups[phase].append(name)
...
>>> dict(groups)
{'A': ['M1', 'M3'], 'B': ['M2']}
```

集合运算直接用符号，做对账非常方便：

```pycon
>>> platform = {"M1", "M2", "M3"}      # 平台上登记的电表
>>> online = {"M2", "M3", "M9"}        # 实际上报的电表
>>> sorted(platform - online), sorted(online - platform)
(['M1'], ['M9'])
>>> sorted(platform & online), len(platform | online)
(['M2', 'M3'], 4)
```

`M1` 登记了没上报（可能离线），`M9` 上报了没登记（可能漏建档）。

## 例子：边遍历边删除，为什么会漏

要删掉 `[1, 2, 2, 3]` 里所有的 2：

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：边遍历边删除导致漏掉元素的过程，列表 [1, 2, 2, 3] 删除所有 2">
<rect class="b3" x="20" y="50" width="44" height="34"/>
<text class="tb" x="42" y="67" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b" x="64" y="50" width="44" height="34"/>
<text class="tb" x="86" y="67" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b" x="108" y="50" width="44" height="34"/>
<text class="tb" x="130" y="67" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b" x="152" y="50" width="44" height="34"/>
<text class="tb" x="174" y="67" text-anchor="middle" dominant-baseline="middle">3</text>
<text class="ta" x="42" y="32" text-anchor="middle" dominant-baseline="middle">i</text>
<text class="t" x="24" y="110" dominant-baseline="middle">下标 0：是 1，保留</text>
<rect class="b" x="266" y="50" width="44" height="34"/>
<text class="tb" x="288" y="67" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b3" x="310" y="50" width="44" height="34"/>
<text class="tb" x="332" y="67" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b" x="354" y="50" width="44" height="34"/>
<text class="tb" x="376" y="67" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b" x="398" y="50" width="44" height="34"/>
<text class="tb" x="420" y="67" text-anchor="middle" dominant-baseline="middle">3</text>
<text class="ta" x="332" y="32" text-anchor="middle" dominant-baseline="middle">i</text>
<text class="t" x="270" y="110" dominant-baseline="middle">下标 1：是 2，删除</text>
<rect class="b" x="512" y="50" width="44" height="34"/>
<text class="tb" x="534" y="67" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b" x="556" y="50" width="44" height="34"/>
<text class="tb" x="578" y="67" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b3" x="600" y="50" width="44" height="34"/>
<text class="tb" x="622" y="67" text-anchor="middle" dominant-baseline="middle">3</text>
<text class="ta" x="622" y="32" text-anchor="middle" dominant-baseline="middle">i</text>
<text class="t" x="516" y="110" dominant-baseline="middle">下标 2：是 3，循环结束</text>
<text class="ta" x="604" y="148" text-anchor="middle" dominant-baseline="middle">第二个 2 移到下标 1，被跳过</text>
</svg>
<figcaption>图 2：删掉下标 1 之后，后面的元素前移，但下标继续加一</figcaption>
</figure>

```python
nums = [1, 2, 2, 3]
for x in nums:
    if x == 2:
        nums.remove(x)
print(nums)                               # 还剩一个 2

nums = [1, 2, 2, 3]
print([x for x in nums if x != 2])        # 正确：生成新列表
```

```output
[1, 2, 3]
[1, 3]
```

| 循环次数 | 下标 | 看到 | 动作 | 列表变成 |
| --- | --- | --- | --- | --- |
| 1 | 0 | 1 | 保留 | `[1, 2, 2, 3]` |
| 2 | 1 | 2 | 删除 | `[1, 2, 3]`，后面的 2 移到下标 1 |
| 3 | 2 | 3 | 保留 | `[1, 2, 3]`，下标 1 的 2 被跳过 |

列表只会算错，**不会报错**，比 Java 的 `ConcurrentModificationException` 更隐蔽。字典和集合会报错，但只在大小改变时：

```pycon
>>> d = {"a": 1, "b": 2}
>>> for k in d:
...     del d[k]
...
Traceback (most recent call last):
  ...
RuntimeError: dictionary changed size during iteration
```

要删字典里的键，遍历它的副本：`for k in list(d): …`。

## 深化：排序的 key 与稳定性

`sorted` 每个元素只调用一次 `key`，然后比较算出来的键。多条件排序返回元组，数值取负表示倒序：

```pycon
>>> rows = [("M1", 20.0), ("M2", 30.0), ("M3", 20.0), ("M0", 20.0)]
>>> sorted(rows, key=lambda r: (-r[1], r[0]))     # 用量降序，同量按编号升序
[('M2', 30.0), ('M0', 20.0), ('M1', 20.0), ('M3', 20.0)]
>>> sorted(rows, key=lambda r: r[1])              # 稳定：同为 20.0 的保持原来的先后
[('M1', 20.0), ('M3', 20.0), ('M0', 20.0), ('M2', 30.0)]
```

字符串不能取负。要按「用量降序、编号降序」这类组合，可以利用稳定性排两遍：**先排次要条件，再排主要条件**。

只要前几名时不必全排，`heapq.nlargest(3, rows, key=…)` 只维护一个大小为 3 的堆，复杂度从 O(n log n) 降到 O(n log k)。堆的原理见[数据结构笔记](https://hhb97.github.io/dsa-notes/#/tree/heap)。

## 常见坑

- **空集合写成 `{}`**：那是空字典，空集合是 `set()`。
- **`d[key]` 取可能不存在的键**：抛 `KeyError`。不确定就用 `get`；但如果「必须有」，就让它报错，别用默认值掩盖问题。
- **依赖集合的遍历顺序**：字符串的哈希每次启动进程都会随机化，顺序会变。需要稳定输出就 `sorted`。
- **`defaultdict` 用 `[]` 查询也会插入键**：只想查询时用 `get` 或 `in`。
- **用 `list.pop(0)` 当队列**：每次 O(n)，换 `deque.popleft()`。

## 自测题

> [!QUESTION] 10 万个 ID 要逐个判断是否在 1 万个黑名单里，用列表和集合差多少？
> 列表最坏每次比较 1 万次，总共约 10 亿次；集合平均每次约 1 次，总共约 10 万次。转集合只需一次 O(n)，所以应该先 `black = set(black)`。

> [!QUESTION] dict 保持插入顺序，和 Java 的 TreeMap 是一回事吗？
> 不是。它记的是插入先后，相当于 `LinkedHashMap`；`TreeMap` 按键的大小排序。Python 标准库没有内置的有序树，需要时对键排序，或用第三方的 `sortedcontainers`。

> [!QUESTION] 为什么 `{1: "a", True: "b"}` 只有一个元素？
> `True == 1` 且 `hash(True) == hash(1)`，字典认为是同一个键。值被后面的 `"b"` 覆盖，键保留先放进去的 `1`，结果是 `{1: 'b'}`。

> [!QUESTION] 遍历列表时删除元素为什么不报错却会漏？
> 列表迭代器只记一个下标。删除当前元素后，后面的整体前移一格，而下标照常加一，刚好跳过移过来的那个。应该用推导式生成新列表。

> [!QUESTION] `sorted(rows, key=f)` 有 n 个元素时，`f` 被调用几次？
> 恰好 n 次。Python 先算好每个元素的键再排序，所以 `key` 里做稍重的计算也没关系，不会像比较器那样被调用 n log n 次。
