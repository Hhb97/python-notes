---
level: 基础
tags: [语法, 解包, 推导式, match]
summary: 只讲和 Java 不一样的语法：真值、解包、切片、推导式、海象运算符和 match，每条都配可运行的例子。
---

# 语法速通：缩进、解包与推导式

> [!ABSTRACT] 一句话版本
> - 缩进就是花括号；空容器、`0`、`None`、空串在条件里都算假。
> - 解包和推导式是读懂别人代码的门槛，务必先练熟。
> - `==` 比值，`is` 比身份；只有 `None` 这类单例才用 `is`。

## 一、控制流：和 Java 的差异

```python
def grade(load):
    if load >= 0.9:
        return "过载"
    elif load >= 0.7:        # 不是 else if
        return "偏高"
    return "正常"

print(grade(0.95), grade(0.8), grade(0.3))

for i, name in enumerate(["A 相", "B 相", "C 相"], start=1):
    print(i, name, end="; ")
print()

for n in (4, 6, 8):
    if n % 2:
        print("有奇数")
        break
else:                         # 循环没有被 break 才执行
    print("全是偶数")
```

```output
过载 偏高 正常
1 A 相; 2 B 相; 3 C 相; 
全是偶数
```

`for … else` 读作「找了一圈没找到」。它省掉一个 `found = false` 标志位，但不熟悉的人容易看错，团队里不习惯就别用。

### 条件里的真与假

```pycon
>>> [bool(x) for x in (0, 0.0, "", [], {}, None)]
[False, False, False, False, False, False]
>>> [bool(x) for x in (-1, "0", [0], " ")]
[True, True, True, True]
>>> 0 < 5 <= 10          # 可以连写，等于 0 < 5 and 5 <= 10
True
>>> "" or "默认值"        # and / or 返回的是操作数本身，不是布尔值
'默认值'
```

> [!WARNING] `if value:` 会把 0 当成没有
> 电表读数 0.0 是有效值。判断「有没有传」要写 `if value is not None:`。同理，`kwh or 100` 会把 0 替换成 100。

## 二、解包：把容器拆成名字

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 1：解包赋值 first, *mid, last = [3, 8, 5, 9] 的对应关系">
<text class="t" x="20" y="50" dominant-baseline="middle">右边的列表</text>
<rect class="b1" x="200" y="34" width="90" height="34"/>
<text class="tb" x="245" y="51" text-anchor="middle" dominant-baseline="middle">3</text>
<rect class="b2" x="290" y="34" width="90" height="34"/>
<text class="tb" x="335" y="51" text-anchor="middle" dominant-baseline="middle">8</text>
<rect class="b2" x="380" y="34" width="90" height="34"/>
<text class="tb" x="425" y="51" text-anchor="middle" dominant-baseline="middle">5</text>
<rect class="b3" x="470" y="34" width="90" height="34"/>
<text class="tb" x="515" y="51" text-anchor="middle" dominant-baseline="middle">9</text>
<text class="t" x="20" y="150" dominant-baseline="middle">左边的名字</text>
<rect class="b1" x="200" y="134" width="90" height="34" rx="6"/>
<text class="tb" x="245" y="151" text-anchor="middle" dominant-baseline="middle">first = 3</text>
<rect class="b2" x="300" y="134" width="160" height="34" rx="6"/>
<text class="tb" x="380" y="151" text-anchor="middle" dominant-baseline="middle">mid = [8, 5]</text>
<rect class="b3" x="470" y="134" width="90" height="34" rx="6"/>
<text class="tb" x="515" y="151" text-anchor="middle" dominant-baseline="middle">last = 9</text>
<line class="l" x1="245" y1="68" x2="245" y2="134" marker-end="url(#arr)"/>
<line class="l" x1="335" y1="68" x2="360" y2="134" marker-end="url(#arr)"/>
<line class="l" x1="425" y1="68" x2="400" y2="134" marker-end="url(#arr)"/>
<line class="l" x1="515" y1="68" x2="515" y2="134" marker-end="url(#arr)"/>
<text class="ta" x="660" y="151" text-anchor="middle" dominant-baseline="middle">* 收走剩下的</text>
<text class="ts" x="660" y="51" text-anchor="middle" dominant-baseline="middle">共 4 个元素</text>
</svg>
<figcaption>图 1：带星号的名字收走中间剩下的全部元素，得到的一定是列表</figcaption>
</figure>

```pycon
>>> first, *mid, last = [3, 8, 5, 9]
>>> first, mid, last
(3, [8, 5], 9)
>>> a, b = 1, 2
>>> a, b = b, a            # 交换，右边先整体算完再赋值
>>> a, b
(2, 1)
>>> base = {"unit": "kWh", "rate": 0.6}
>>> {**base, "rate": 0.8}  # 合并字典，后面的覆盖前面的
{'unit': 'kWh', 'rate': 0.8}
>>> [*range(3), *"ab"]
[0, 1, 2, 'a', 'b']
```

数量对不上会直接报错，这是好事，能及早发现数据格式变了：

```pycon
>>> x, y = [1, 2, 3]
Traceback (most recent call last):
  ...
ValueError: too many values to unpack (expected 2)
```

## 三、切片：`[起点:终点:步长]`

左闭右开，和 `substring` 一样；负数从末尾数；越界不报错，只返回能取到的部分。

```pycon
>>> s = [10, 20, 30, 40, 50]
>>> s[1:3], s[-2:], s[::-1]
([20, 30], [40, 50], [50, 40, 30, 20, 10])
>>> s[3:100]               # 切片越界不报错
[40, 50]
>>> s[100]                 # 下标越界报错
Traceback (most recent call last):
  ...
IndexError: list index out of range
```

左闭右开的好处：`s[:k]` 和 `s[k:]` 正好把列表切成不重不漏的两半，长度就是 `终点 - 起点`。

## 四、推导式：带过滤和转换的循环

<figure class="fig">
<svg viewBox="0 0 760 220" class="dg" role="img" aria-label="图 2：列表推导式各部分的执行顺序">
<rect class="nf" x="40" y="20" width="680" height="46" rx="8"/>
<rect class="b3" x="60" y="28" width="150" height="30" rx="5"/>
<text class="tb" x="135" y="43" text-anchor="middle" dominant-baseline="middle">k.upper()</text>
<rect class="b1" x="220" y="28" width="230" height="30" rx="5"/>
<text class="tb" x="335" y="43" text-anchor="middle" dominant-baseline="middle">for k, v in data.items()</text>
<rect class="b2" x="460" y="28" width="150" height="30" rx="5"/>
<text class="tb" x="535" y="43" text-anchor="middle" dominant-baseline="middle">if v &gt; 10</text>
<text class="ts" x="135" y="86" text-anchor="middle" dominant-baseline="middle">第 3 步：产出</text>
<text class="ts" x="335" y="86" text-anchor="middle" dominant-baseline="middle">第 1 步：取一个</text>
<text class="ts" x="535" y="86" text-anchor="middle" dominant-baseline="middle">第 2 步：留不留</text>
<rect class="b1" x="250" y="108" width="170" height="26" rx="5"/>
<text class="t" x="335" y="121" text-anchor="middle" dominant-baseline="middle">a, 5</text>
<line class="l" x1="420" y1="121" x2="460" y2="121" marker-end="url(#arr)"/>
<rect class="b4" x="460" y="108" width="150" height="26" rx="5"/>
<text class="t" x="535" y="121" text-anchor="middle" dominant-baseline="middle">5 &gt; 10 否</text>
<line class="ld" x1="250" y1="121" x2="210" y2="121"/>
<rect class="b4" x="60" y="108" width="150" height="26" rx="5"/>
<text class="t" x="135" y="121" text-anchor="middle" dominant-baseline="middle">丢弃</text>
<rect class="b1" x="250" y="142" width="170" height="26" rx="5"/>
<text class="t" x="335" y="155" text-anchor="middle" dominant-baseline="middle">b, 12</text>
<line class="l" x1="420" y1="155" x2="460" y2="155" marker-end="url(#arr)"/>
<rect class="b2" x="460" y="142" width="150" height="26" rx="5"/>
<text class="t" x="535" y="155" text-anchor="middle" dominant-baseline="middle">12 &gt; 10 是</text>
<line class="ld" x1="250" y1="155" x2="210" y2="155"/>
<rect class="b2" x="60" y="142" width="150" height="26" rx="5"/>
<text class="t" x="135" y="155" text-anchor="middle" dominant-baseline="middle">产出 B</text>
<rect class="b1" x="250" y="176" width="170" height="26" rx="5"/>
<text class="t" x="335" y="189" text-anchor="middle" dominant-baseline="middle">c, 30</text>
<line class="l" x1="420" y1="189" x2="460" y2="189" marker-end="url(#arr)"/>
<rect class="b2" x="460" y="176" width="150" height="26" rx="5"/>
<text class="t" x="535" y="189" text-anchor="middle" dominant-baseline="middle">30 &gt; 10 是</text>
<line class="ld" x1="250" y1="189" x2="210" y2="189"/>
<rect class="b2" x="60" y="176" width="150" height="26" rx="5"/>
<text class="t" x="135" y="189" text-anchor="middle" dominant-baseline="middle">产出 C</text>
<text class="tm" x="670" y="155" text-anchor="middle" dominant-baseline="middle">['B', 'C']</text>
</svg>
<figcaption>图 2：写的时候产出在最前面，执行时它在最后</figcaption>
</figure>

```pycon
>>> data = {"a": 5, "b": 12, "c": 30}
>>> [k.upper() for k, v in data.items() if v > 10]
['B', 'C']
>>> {k: v * 2 for k, v in data.items()}      # 字典推导式
{'a': 10, 'b': 24, 'c': 60}
>>> {v % 5 for v in data.values()}           # 集合推导式，自动去重：余数 0、2、0
{0, 2}
>>> sum(v for v in data.values())            # 生成器表达式，不建中间列表
47
```

对照 Java：`stream().filter(…).map(…).toList()`。书写顺序是「产出、循环、条件」，执行顺序是「循环、条件、产出」。

多层循环按从左到右、从外到内读：

```pycon
>>> [(p, h) for p in "AB" for h in (1, 2)]
[('A', 1), ('A', 2), ('B', 1), ('B', 2)]
```

超过两层循环，或者条件写不进一行，就老老实实写 `for`。

## 五、两个新语法：海象运算符与 match

`:=` 在表达式里顺便赋值，适合「算一次、判断一次、再用一次」：

```python
import re

line = "2026-12-01 10:15 M1 voltage=231.4"
if m := re.search(r"voltage=([\d.]+)", line):
    print(float(m.group(1)))
```

```output
231.4
```

`match`（3.10 起）不只是 `switch`，它能按结构匹配并把里面的值取出来：

```python
def handle(msg):
    match msg:
        case {"type": "reading", "meter": meter, "kwh": float() | int() as kwh}:
            return f"{meter} 用电 {kwh}"
        case {"type": "alarm", "level": level} if level >= 3:
            return "严重告警"
        case {"type": "alarm"}:
            return "一般告警"
        case _:
            return "未知消息"

print(handle({"type": "reading", "meter": "M1", "kwh": 3.5, "ts": 1}))
print(handle({"type": "alarm", "level": 4}))
print(handle({"type": "alarm", "level": 1}))
print(handle({"type": "reading", "meter": "M1", "kwh": "3.5"}))
```

```output
M1 用电 3.5
严重告警
一般告警
未知消息
```

第一条多了 `ts` 字段也能匹配，字典模式只要求写出来的键存在。最后一条的 `kwh` 是字符串，类型模式不满足，落到兜底分支。

## 例子：用推导式处理一行日志

把 `"M1:12.5,M2:-1,M3:,M4:8"` 解析成字典，丢掉空值和负数。

```python
raw = "M1:12.5,M2:-1,M3:,M4:8"

result = {
    meter: value
    for part in raw.split(",")
    for meter, text in [part.split(":")]     # 用单元素列表做一次「局部赋值」
    if text and (value := float(text)) >= 0
}
print(result)
```

```output
{'M1': 12.5, 'M4': 8.0}
```

| part | meter, text | `text` 为真？ | value | 保留？ |
| --- | --- | --- | --- | --- |
| `M1:12.5` | M1, "12.5" | 是 | 12.5 | 是 |
| `M2:-1` | M2, "-1" | 是 | -1.0 | 否，小于 0 |
| `M3:` | M3, "" | 否 | 不计算 | 否 |
| `M4:8` | M4, "8" | 是 | 8.0 | 是 |

`M3` 那一行能活下来靠的是 `and` 的短路：空串先判假，就不会执行 `float("")` 而抛异常。

这段代码能写成一个表达式，但已经到了可读性的上限。放到项目里，我会把解析单段的逻辑抽成函数。

## 深化：`==` 和 `is`

`==` 比较值，调用对象的 `__eq__`；`is` 比较是不是同一个对象。这和 Java 刚好反过来：Java 的 `==` 对引用类型是比身份，`equals` 才是比值。

```pycon
>>> a = [1, 2]; b = [1, 2]; c = a
>>> a == b, a is b, a is c
(True, False, True)
>>> x = None
>>> x is None
True
```

判断 `None` 要用 `is`，因为 `__eq__` 可以被重写。NumPy 数组和 `None` 用 `==` 比较时会逐个元素比，得到一个数组而不是真假值。

有人发现 `a = 256; b = 256; a is b` 为真，就用 `is` 比整数。那是 CPython 把 -5 到 256 的小整数缓存成了单例，超过这个范围结果就不确定。Java 的 `Integer` 缓存（-128 到 127）是同样的坑。

## 常见坑

- **`print(x, end="; ")` 之类忘了换行**：`print` 默认以换行结尾，改了 `end` 就要自己补。
- **单元素元组漏掉逗号**：`(1)` 是整数 1，`(1,)` 才是元组。
- **用 `is` 比较字符串或数字**：有时为真只是因为缓存，Python 3.8 起对字面量这样写会给出 `SyntaxWarning`。
- **边遍历边删列表**：会漏掉元素。改成推导式生成新列表，细节见[内置容器](#/core/containers)。
- **推导式里做有副作用的事**：`[print(x) for x in xs]` 会白白建一个全是 `None` 的列表，直接写 `for`。

## 自测题

> [!QUESTION] `first, *mid, last = [1, 2]` 会怎样？
> 不报错。`first` 是 1，`last` 是 2，`mid` 是空列表 `[]`。带星号的名字可以接住零个元素；但如果右边只有一个元素，就会抛 `ValueError`。

> [!QUESTION] `kwh = data.get("kwh") or 100` 有什么问题？
> 读数为 0 或 0.0 时，`or` 会认为它是假，返回 100，把真实的 0 改掉了。应该写 `data.get("kwh", 100)`，或者取出后用 `is None` 判断。

> [!QUESTION] `s[5]` 和 `s[5:]` 在长度为 5 的列表上分别得到什么？
> `s[5]` 抛 `IndexError`，因为最大下标是 4。`s[5:]` 返回空列表 `[]`，切片越界不报错。

> [!QUESTION] 推导式 `[f(x) for x in xs if g(x)]` 里，`f` 和 `g` 谁先执行？
> 对每个元素先执行 `g(x)`，为真才执行 `f(x)`。书写顺序是产出在前，执行顺序是循环、条件、产出。

> [!QUESTION] `match` 里 `case {"type": "alarm"}` 能匹配多了其他键的字典吗？
> 能。映射模式只要求列出的键存在且匹配，多余的键忽略。如果想拿到剩下的键，写 `case {"type": "alarm", **rest}`。
