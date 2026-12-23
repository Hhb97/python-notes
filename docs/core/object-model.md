---
level: 基础
tags: [引用, 可变对象, 浅拷贝, 默认参数]
summary: 变量只是贴在对象上的名字。弄清赋值、传参和拷贝到底复制了什么，避开可变默认参数等经典坑。
---

# 对象模型：名字、引用与可变性

> [!ABSTRACT] 一句话版本
> - 变量是**名字**，不是盒子；赋值只是让名字指向一个对象，从不复制对象。
> - 能不能原地改，由**对象类型**决定：`list`、`dict`、`set` 可变，数字、`str`、`tuple` 不可变。
> - 函数传参传的是引用的副本，和 Java 传对象一样，只是 Python 里连整数也是对象。

## 一、赋值到底做了什么

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：b = a 之后两个名字指向同一个列表，b = a[:] 之后各指各的">
<text class="tm" x="190" y="20" text-anchor="middle" dominant-baseline="middle">b = a</text>
<rect class="b1" x="20" y="50" width="60" height="36" rx="6"/>
<text class="tb" x="50" y="68" text-anchor="middle" dominant-baseline="middle">a</text>
<rect class="b1" x="20" y="140" width="60" height="36" rx="6"/>
<text class="tb" x="50" y="158" text-anchor="middle" dominant-baseline="middle">b</text>
<text class="tm" x="570" y="20" text-anchor="middle" dominant-baseline="middle">b = a[:]</text>
<rect class="b1" x="400" y="50" width="60" height="36" rx="6"/>
<text class="tb" x="430" y="68" text-anchor="middle" dominant-baseline="middle">a</text>
<rect class="b1" x="400" y="140" width="60" height="36" rx="6"/>
<text class="tb" x="430" y="158" text-anchor="middle" dominant-baseline="middle">b</text>
<rect class="b2" x="180" y="95" width="50" height="36"/>
<text class="tb" x="205" y="113" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b2" x="230" y="95" width="50" height="36"/>
<text class="tb" x="255" y="113" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b3" x="280" y="95" width="50" height="36"/>
<text class="tb" x="305" y="113" text-anchor="middle" dominant-baseline="middle">99</text>
<line class="l" x1="80" y1="68" x2="180" y2="106" marker-end="url(#arr)"/>
<line class="l" x1="80" y1="158" x2="180" y2="122" marker-end="url(#arr)"/>
<text class="ts" x="255" y="156" text-anchor="middle" dominant-baseline="middle">同一个列表，改了都看得见</text>
<rect class="b2" x="560" y="50" width="50" height="36"/>
<text class="tb" x="585" y="68" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b2" x="610" y="50" width="50" height="36"/>
<text class="tb" x="635" y="68" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b2" x="560" y="140" width="50" height="36"/>
<text class="tb" x="585" y="158" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b2" x="610" y="140" width="50" height="36"/>
<text class="tb" x="635" y="158" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b3" x="660" y="140" width="50" height="36"/>
<text class="tb" x="685" y="158" text-anchor="middle" dominant-baseline="middle">99</text>
<line class="l" x1="460" y1="68" x2="560" y2="68" marker-end="url(#arr)"/>
<line class="l" x1="460" y1="158" x2="560" y2="158" marker-end="url(#arr)"/>
<text class="ts" x="635" y="110" text-anchor="middle" dominant-baseline="middle">两个列表</text>
<text class="t" x="380" y="212" text-anchor="middle" dominant-baseline="middle">两边都执行 b.append(99)</text>
</svg>
<figcaption>图 1：赋值只增加一个名字，切片才会得到新列表</figcaption>
</figure>

```pycon
>>> a = [1, 2]
>>> b = a              # b 和 a 指向同一个列表
>>> b.append(99)
>>> a
[1, 2, 99]
>>> a = [1, 2]
>>> b = a[:]           # 切片生成了新列表
>>> b.append(99)
>>> a
[1, 2]
```

每个对象有三样东西：身份（`id()`，CPython 里是内存地址）、类型、值。`is` 比身份，`==` 比值。

## 二、可变与不可变

| 类型 | 可变？ | 能当字典的键？ | Java 里相近的 |
| --- | --- | --- | --- |
| `int` `float` `bool` `str` `bytes` | 否 | 能 | `Integer`、`String` |
| `tuple` | 否 | 元素都可哈希才能 | `List.of()` 的只读视角 |
| `frozenset` | 否 | 能 | `Set.of()` |
| `list` `dict` `set` | 是 | 不能 | `ArrayList`、`HashMap`、`HashSet` |

不可变对象「修改」后得到的是新对象，名字改指过去：

```pycon
>>> s = "abc"
>>> t = s
>>> s += "d"           # 新建了 "abcd"，s 改指过去
>>> s, t
('abcd', 'abc')
```

列表的 `+=` 不一样，它是**原地扩展**；而 `x = x + [...]` 才会新建：

```pycon
>>> x = [1]; y = x
>>> x += [2]           # 等于 x.extend([2])，y 也变了
>>> y
[1, 2]
>>> x = x + [3]        # 新建列表，x 改指，y 不变
>>> x, y
([1, 2, 3], [1, 2])
```

## 三、传参：改内容看得见，改指向看不见

```python
def change(items, n):
    items.append(4)      # 改对象本身：外面看得见
    items = [0]          # 让局部名字指向新对象：外面看不见
    n += 1               # int 不可变，也只是改了局部名字

nums, k = [1, 2, 3], 10
change(nums, k)
print(nums, k)
```

```output
[1, 2, 3, 4] 10
```

规则和 Java 一致。想把结果带出去，就 `return`，不要依赖修改入参。函数如果确实会改入参，在名字或文档里说清楚，标准库的约定是**原地修改的方法返回 `None`**，例如 `list.sort()`。

## 四、浅拷贝与深拷贝

<figure class="fig">
<svg viewBox="0 0 760 250" class="dg" role="img" aria-label="图 2：浅拷贝只复制外层列表，内层列表仍然共享">
<text class="t" x="20" y="40" dominant-baseline="middle">原列表 grid</text>
<rect class="b1" x="150" y="24" width="50" height="32"/>
<text class="tb" x="175" y="40" text-anchor="middle" dominant-baseline="middle">·</text>
<rect class="b1" x="200" y="24" width="50" height="32"/>
<text class="tb" x="225" y="40" text-anchor="middle" dominant-baseline="middle">·</text>
<text class="t" x="20" y="130" dominant-baseline="middle">浅拷贝</text>
<rect class="b2" x="150" y="114" width="50" height="32"/>
<text class="tb" x="175" y="130" text-anchor="middle" dominant-baseline="middle">·</text>
<rect class="b2" x="200" y="114" width="50" height="32"/>
<text class="tb" x="225" y="130" text-anchor="middle" dominant-baseline="middle">·</text>
<rect class="b" x="380" y="34" width="50" height="32"/>
<text class="tb" x="405" y="50" text-anchor="middle" dominant-baseline="middle">0</text>
<rect class="b" x="430" y="34" width="50" height="32"/>
<text class="tb" x="455" y="50" text-anchor="middle" dominant-baseline="middle">0</text>
<rect class="b" x="380" y="104" width="50" height="32"/>
<text class="tb" x="405" y="120" text-anchor="middle" dominant-baseline="middle">0</text>
<rect class="b" x="430" y="104" width="50" height="32"/>
<text class="tb" x="455" y="120" text-anchor="middle" dominant-baseline="middle">0</text>
<line class="l" x1="175" y1="40" x2="380" y2="46" marker-end="url(#arr)"/>
<line class="l" x1="225" y1="46" x2="380" y2="112" marker-end="url(#arr)"/>
<line class="ld" x1="175" y1="124" x2="380" y2="58" marker-end="url(#arr)"/>
<line class="ld" x1="225" y1="132" x2="380" y2="124" marker-end="url(#arr)"/>
<text class="ts" x="500" y="50" dominant-baseline="middle">第 0 行：两边共用</text>
<text class="ts" x="500" y="120" dominant-baseline="middle">第 1 行：两边共用</text>
<text class="t" x="20" y="210" dominant-baseline="middle">深拷贝</text>
<rect class="b3" x="150" y="194" width="50" height="32"/>
<text class="tb" x="175" y="210" text-anchor="middle" dominant-baseline="middle">·</text>
<rect class="b3" x="200" y="194" width="50" height="32"/>
<text class="tb" x="225" y="210" text-anchor="middle" dominant-baseline="middle">·</text>
<rect class="b3" x="380" y="194" width="50" height="32"/>
<text class="tb" x="405" y="210" text-anchor="middle" dominant-baseline="middle">0</text>
<rect class="b3" x="430" y="194" width="50" height="32"/>
<text class="tb" x="455" y="210" text-anchor="middle" dominant-baseline="middle">0</text>
<rect class="b3" x="500" y="194" width="50" height="32"/>
<text class="tb" x="525" y="210" text-anchor="middle" dominant-baseline="middle">0</text>
<rect class="b3" x="550" y="194" width="50" height="32"/>
<text class="tb" x="575" y="210" text-anchor="middle" dominant-baseline="middle">0</text>
<line class="l" x1="225" y1="210" x2="380" y2="210" marker-end="url(#arr)"/>
<text class="ts" x="660" y="210" text-anchor="middle" dominant-baseline="middle">内层也是新的</text>
</svg>
<figcaption>图 2：虚线是浅拷贝的引用。它和原列表共用内层，所以改内层元素会互相影响</figcaption>
</figure>

```pycon
>>> import copy
>>> grid = [[0, 0], [0, 0]]
>>> shallow = copy.copy(grid)        # 等价于 grid[:] 或 list(grid)
>>> deep = copy.deepcopy(grid)
>>> grid[0][1] = 7
>>> shallow, deep
([[0, 7], [0, 0]], [[0, 0], [0, 0]])
>>> grid.append([9, 9])              # 外层是独立的，浅拷贝不受影响
>>> len(grid), len(shallow)
(3, 2)
```

`deepcopy` 会递归整个对象图，慢，而且会把数据库连接之类的也试着复制（多半直接报错）。多数时候更好的办法是改用不可变数据，或者只重建要改的那一层。

## 例子：`[[0] * 3] * 2` 为什么一改改两行

想建一个 2 行 3 列的表格：

```pycon
>>> bad = [[0] * 3] * 2
>>> bad[0][1] = 5
>>> bad
[[0, 5, 0], [0, 5, 0]]
>>> bad[0] is bad[1]
True
>>> good = [[0] * 3 for _ in range(2)]
>>> good[0][1] = 5
>>> good
[[0, 5, 0], [0, 0, 0]]
```

| 步骤 | 做了什么 | 内存里有几个内层列表 |
| --- | --- | --- |
| `[0] * 3` | 建一个 `[0, 0, 0]` | 1 |
| `[…] * 2` | 把**同一个引用**放两遍 | 1 |
| `bad[0][1] = 5` | 改这唯一的一个 | 1，两行看到同样的结果 |
| 推导式写法 | 每次循环重新执行 `[0] * 3` | 2 |

`[0] * 3` 本身没有问题，因为 `0` 不可变，共享它没有后果。**乘法复制的是引用，元素可变时才出事。**

## 深化：可变默认参数

这是 Python 最有名的坑。默认值在 `def` 执行时**只计算一次**，存在函数对象上，以后每次调用共用：

```python
def add_wrong(meter, group=[]):
    group.append(meter)
    return group

print(add_wrong("M1"))
print(add_wrong("M2"))            # 上次的 M1 还在
print(add_wrong.__defaults__)     # 默认值就存在这里

def add(meter, group=None):
    if group is None:
        group = []                # 每次调用新建
    group.append(meter)
    return group

print(add("M1"), add("M2"))
```

```output
['M1']
['M1', 'M2']
(['M1', 'M2'],)
['M1'] ['M2']
```

放在 Web 服务里，这等于所有请求共用一个列表：A 用户的数据会出现在 B 用户的响应里，而且本地单次测试完全正常。

同样「只算一次」的还有 `def log(ts=datetime.now())`：所有日志都会是服务启动的时间。

> [!TIP] 元组里放列表
> `t = ([1], 2)` 的 `t` 不可变，指的是它持有的引用不能换；`t[0].append(9)` 照样能改里面的列表。这时 `hash(t)` 会报错，所以它也不能当字典的键。

## 常见坑

- **以为 `b = a` 是复制**：列表、字典要用 `a.copy()`、`a[:]` 或 `dict(a)`。
- **默认参数写成 `[]`、`{}` 或函数调用**：写 `None`，在函数里再新建。
- **`x = nums.sort()`**：原地修改的方法返回 `None`，`x` 是空的。要新列表用 `sorted(nums)`。
- **类属性写成可变对象**：`class A: items = []` 会被所有实例共享，见[类与属性](#/oop/class)。
- **用 `id()` 当唯一标识存起来**：对象回收后，地址会被别的对象重用。

## 自测题

> [!QUESTION] `a = [1]; b = a; a = a + [2]` 之后，`b` 是什么？换成 `a += [2]` 呢？
> 前者 `b` 是 `[1]`，因为 `a + [2]` 新建了列表，只有 `a` 改指过去。后者 `b` 是 `[1, 2]`，`+=` 对列表是原地扩展，两个名字仍指向同一个对象。

> [!QUESTION] 为什么 `[0] * 3` 安全，`[[]] * 3` 不安全？
> 乘法复制的是引用。整数不可变，三个位置共享同一个 0 不会互相影响，赋值时只是换掉那个位置的引用。空列表可变，对其中一个 `append`，三个位置看到的是同一个列表。

> [!QUESTION] Python 是值传递还是引用传递？
> 传的是引用的副本，常叫「按对象共享传递」。函数里修改可变对象的内容，外面看得见；让形参指向别的对象，外面看不见。Java 传对象时也是这个规则。

> [!QUESTION] `add_wrong` 的列表存在哪里？什么时候消失？
> 存在函数对象的 `__defaults__` 属性里，和函数活得一样久，通常到进程结束。所以它既会串数据，也可能慢慢积累成内存泄漏。

> [!QUESTION] 浅拷贝在什么情况下就够用？
> 元素全部不可变时，例如数字列表、字符串列表；或者只会增删外层元素、不改内层时。需要改嵌套内容又不想影响原对象，才用深拷贝或重建那一层。
