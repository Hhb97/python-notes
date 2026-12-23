---
level: 深入
tags: [特殊方法, 描述符, 鸭子类型, Protocol]
summary: 让自己的类支持 len、下标、加法和 with；看懂属性查找的完整顺序，明白 property 和方法绑定背后都是描述符。
---

# 特殊方法、描述符与协议

> [!ABSTRACT] 一句话版本
> - `len(x)`、`a + b`、`x[0]` 都会变成对特殊方法的调用，实现它们就能融入语言。
> - 能不能传进来，看有没有需要的方法，不看继承了谁；想让工具帮忙检查，用 `Protocol`。
> - `property`、方法绑定 `self`、`classmethod`，底层都是同一个机制：描述符。

## 一、语法背后的方法

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 1：Python 语法会被翻译成对特殊方法的调用">
<rect class="b1" x="20" y="20" width="130" height="34" rx="6"/>
<text class="tm" x="85" y="37" text-anchor="middle" dominant-baseline="middle">len(s)</text>
<line class="l" x1="150" y1="37" x2="190" y2="37" marker-end="url(#arr)"/>
<rect class="b2" x="190" y="20" width="170" height="34" rx="6"/>
<text class="tm" x="275" y="37" text-anchor="middle" dominant-baseline="middle">__len__</text>
<rect class="b1" x="400" y="20" width="130" height="34" rx="6"/>
<text class="tm" x="465" y="37" text-anchor="middle" dominant-baseline="middle">s[0]</text>
<line class="l" x1="530" y1="37" x2="570" y2="37" marker-end="url(#arr)"/>
<rect class="b2" x="570" y="20" width="170" height="34" rx="6"/>
<text class="tm" x="655" y="37" text-anchor="middle" dominant-baseline="middle">__getitem__</text>
<rect class="b1" x="20" y="66" width="130" height="34" rx="6"/>
<text class="tm" x="85" y="83" text-anchor="middle" dominant-baseline="middle">x in s</text>
<line class="l" x1="150" y1="83" x2="190" y2="83" marker-end="url(#arr)"/>
<rect class="b2" x="190" y="66" width="170" height="34" rx="6"/>
<text class="tm" x="275" y="83" text-anchor="middle" dominant-baseline="middle">__contains__</text>
<rect class="b1" x="400" y="66" width="130" height="34" rx="6"/>
<text class="tm" x="465" y="83" text-anchor="middle" dominant-baseline="middle">for v in s</text>
<line class="l" x1="530" y1="83" x2="570" y2="83" marker-end="url(#arr)"/>
<rect class="b2" x="570" y="66" width="170" height="34" rx="6"/>
<text class="tm" x="655" y="83" text-anchor="middle" dominant-baseline="middle">__iter__</text>
<rect class="b1" x="20" y="112" width="130" height="34" rx="6"/>
<text class="tm" x="85" y="129" text-anchor="middle" dominant-baseline="middle">a + b</text>
<line class="l" x1="150" y1="129" x2="190" y2="129" marker-end="url(#arr)"/>
<rect class="b2" x="190" y="112" width="170" height="34" rx="6"/>
<text class="tm" x="275" y="129" text-anchor="middle" dominant-baseline="middle">__add__</text>
<rect class="b1" x="400" y="112" width="130" height="34" rx="6"/>
<text class="tm" x="465" y="129" text-anchor="middle" dominant-baseline="middle">a == b</text>
<line class="l" x1="530" y1="129" x2="570" y2="129" marker-end="url(#arr)"/>
<rect class="b2" x="570" y="112" width="170" height="34" rx="6"/>
<text class="tm" x="655" y="129" text-anchor="middle" dominant-baseline="middle">__eq__</text>
<rect class="b1" x="20" y="158" width="130" height="34" rx="6"/>
<text class="tm" x="85" y="175" text-anchor="middle" dominant-baseline="middle">with s:</text>
<line class="l" x1="150" y1="175" x2="190" y2="175" marker-end="url(#arr)"/>
<rect class="b2" x="190" y="158" width="170" height="34" rx="6"/>
<text class="tm" x="275" y="175" text-anchor="middle" dominant-baseline="middle">__enter__ / __exit__</text>
<rect class="b1" x="400" y="158" width="130" height="34" rx="6"/>
<text class="tm" x="465" y="175" text-anchor="middle" dominant-baseline="middle">s(1)</text>
<line class="l" x1="530" y1="175" x2="570" y2="175" marker-end="url(#arr)"/>
<rect class="b2" x="570" y="158" width="170" height="34" rx="6"/>
<text class="tm" x="655" y="175" text-anchor="middle" dominant-baseline="middle">__call__</text>
</svg>
<figcaption>图 1：左边是平时写的代码，右边是实际被调用的方法</figcaption>
</figure>

```python
class Series:
    """一段等间隔的读数"""
    def __init__(self, values): self._v = list(values)
    def __len__(self): return len(self._v)
    def __getitem__(self, i):
        got = self._v[i]
        return Series(got) if isinstance(i, slice) else got   # 切片仍返回 Series
    def __repr__(self): return f"Series({self._v})"
    def __add__(self, other):
        if not isinstance(other, Series):
            return NotImplemented                              # 让 Python 去试另一边
        return Series(a + b for a, b in zip(self._v, other._v, strict=True))

s = Series([1, 2, 3])
print(len(s), s[-1], s[1:], s + Series([10, 20, 30]))
print(2 in s, max(s), [x * 2 for x in s])        # 只靠 __getitem__ 就能遍历
```

```output
3 3 Series([2, 3]) Series([11, 22, 33])
True 3 [2, 4, 6]
```

`__getitem__` 加整数下标是老式的迭代协议，所以没写 `__iter__` 也能 `for`。新代码建议把 `__iter__` 也写上，语义更清楚，遍历也更快。

> [!TIP] 返回 NotImplemented，不要抛 NotImplementedError
> `a + b` 时，如果 `a.__add__(b)` 返回 `NotImplemented`，解释器会接着试 `b.__radd__(a)`，两边都不行才抛 `TypeError`。自己抛异常就断了后面的机会。

`__repr__` 是最值得写的一个。调试器、日志、容器打印里看到的都是它；没写的话只有 `<Series object at 0x…>`。

## 二、鸭子类型与 Protocol

函数只关心有没有 `read` 方法，不关心类叫什么、继承谁：

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class Source(Protocol):
    def read(self) -> float: ...

class ModbusSource:                 # 没有继承 Source
    def read(self) -> float: return 231.4

class FakeSource:                   # 测试用的假数据源，同样不用继承
    def __init__(self, *values): self._it = iter(values)
    def read(self) -> float: return next(self._it)

def average(src: Source, n: int) -> float:
    return sum(src.read() for _ in range(n)) / n

print(average(ModbusSource(), 3), average(FakeSource(1, 2, 6), 3))
print(isinstance(ModbusSource(), Source), isinstance("abc", Source))
```

```output
231.4 3.0
True False
```

| | `Protocol` | `ABC` 抽象基类 |
| --- | --- | --- |
| 实现方要不要继承 | 不用，方法对得上就行 | 要继承（或注册） |
| 漏写方法什么时候发现 | 静态检查时 | 创建实例时抛 `TypeError` |
| 能不能放公共实现 | 可以，但一般不放 | 可以，适合模板方法 |
| 适合 | 给**别人的类**定接口、写测试替身 | 自己的一族子类，要共享代码 |

`runtime_checkable` 只检查方法**存不存在**，不检查参数和返回类型，别把它当成真正的校验。

## 三、属性查找的完整顺序

<figure class="fig">
<svg viewBox="0 0 760 250" class="dg" role="img" aria-label="图 2：读取 obj.x 时的完整查找顺序">
<rect class="b3" x="150" y="16" width="440" height="42" rx="8"/>
<text class="tb" x="170" y="37" dominant-baseline="middle">① 类里的数据描述符</text>
<text class="ts" x="575" y="37" text-anchor="end" dominant-baseline="middle">有 __set__，如 property</text>
<line class="l" x1="370" y1="58" x2="370" y2="73" marker-end="url(#arr)"/>
<rect class="b1" x="150" y="73" width="440" height="42" rx="8"/>
<text class="tb" x="170" y="94" dominant-baseline="middle">② 实例的 __dict__</text>
<text class="ts" x="575" y="94" text-anchor="end" dominant-baseline="middle">普通实例属性</text>
<line class="l" x1="370" y1="115" x2="370" y2="130" marker-end="url(#arr)"/>
<rect class="b2" x="150" y="130" width="440" height="42" rx="8"/>
<text class="tb" x="170" y="151" dominant-baseline="middle">③ 类里的其他属性</text>
<text class="ts" x="575" y="151" text-anchor="end" dominant-baseline="middle">函数、类变量</text>
<line class="l" x1="370" y1="172" x2="370" y2="187" marker-end="url(#arr)"/>
<rect class="b4" x="150" y="187" width="440" height="42" rx="8"/>
<text class="tb" x="170" y="208" dominant-baseline="middle">④ __getattr__</text>
<text class="ts" x="575" y="208" text-anchor="end" dominant-baseline="middle">都没有才调用</text>
<text class="ts" x="75" y="37" text-anchor="middle" dominant-baseline="middle">从这里开始</text>
<text class="ts" x="668" y="208" text-anchor="middle" dominant-baseline="middle">没定义就抛</text>
<text class="ts" x="668" y="224" text-anchor="middle" dominant-baseline="middle">AttributeError</text>
</svg>
<figcaption>图 2：property 排在实例字典前面，所以不会被同名的实例属性覆盖</figcaption>
</figure>

`__getattr__` 只在前面都找不到时才调用，适合做转发和懒加载：

```python
class Safe:
    """包一层字典，用点号访问"""
    def __init__(self, data): self._data = data
    def __getattr__(self, name):
        try:
            return self._data[name]
        except KeyError:
            raise AttributeError(name) from None    # 必须抛 AttributeError

conf = Safe({"host": "10.0.0.8"})
print(conf.host, getattr(conf, "port", 502), hasattr(conf, "port"))
```

```output
10.0.0.8 502 False
```

如果漏了转换、直接抛出 `KeyError`，`getattr` 的默认值和 `hasattr` 都会失效，因为它们只认 `AttributeError`。

## 四、描述符：property 的底层

类属性如果是一个带 `__get__` / `__set__` 的对象，读写时就会转去调用它。校验规则因此可以写一次、到处用：

```python
class Range:
    def __init__(self, low, high): self.low, self.high = low, high
    def __set_name__(self, owner, name):        # 定义类时自动告诉它叫什么名字
        self.name = name
    def __get__(self, obj, owner=None):
        return self if obj is None else obj.__dict__[self.name]
    def __set__(self, obj, value):
        if not self.low <= value <= self.high:
            raise ValueError(f"{self.name}={value} 超出 [{self.low}, {self.high}]")
        obj.__dict__[self.name] = value

class Sample:
    voltage = Range(0, 500)
    pf = Range(-1, 1)
    def __init__(self, voltage, pf): self.voltage, self.pf = voltage, pf

print(Sample(231.4, 0.95).__dict__)
try:
    Sample(231.4, 95)                           # 功率因数把百分数传进来了
except ValueError as e:
    print(e)
```

```output
{'voltage': 231.4, 'pf': 0.95}
pf=95 超出 [-1, 1]
```

它定义了 `__set__`，属于**数据描述符**，优先级高于实例字典，所以同名的值放在 `obj.__dict__` 里也不会绕过校验。Django 的模型字段、SQLAlchemy 的列，都是这个机制。

## 例子：方法为什么会自动带上 self

函数本身就是描述符。从实例上取，得到绑定了 `self` 的方法；从类上取，得到原来的函数：

```pycon
>>> class M:
...     def f(self, x): return (self is m, x)
...
>>> m = M()
>>> type(M.f).__name__, type(m.f).__name__
('function', 'method')
>>> m.f(1) == M.f(m, 1) == M.__dict__["f"].__get__(m, M)(1)
True
>>> m.f is m.f                      # 每次访问都新建一个绑定方法对象
False
>>> m.g = lambda x: x               # 放在实例上的函数不会绑定
>>> m.g(5)
5
```

| 写法 | 查到的东西 | 有没有触发 `__get__` | 结果 |
| --- | --- | --- | --- |
| `m.f` | 类字典里的函数 | 有，传入 `m` | 绑定方法，自动带 `self` |
| `M.f` | 类字典里的函数 | 有，实例为 `None` | 原函数 |
| `m.g` | **实例**字典里的函数 | 没有 | 原函数，不带 `self` |

描述符只有放在**类**上才生效。`staticmethod` 的 `__get__` 原样返回函数，`classmethod` 的 `__get__` 绑定类，一条规则解释了三种方法。

## 深化：__eq__ 与 __hash__ 必须配套

两个对象相等，哈希值就必须相等，否则在字典里会「存得进、查不到」。自定义 `__eq__` 后，Python 会把 `__hash__` 置为 `None`，强制你想清楚：

```python
class Point:
    def __init__(self, x, y): self.x, self.y = x, y
    def __eq__(self, o):
        return (self.x, self.y) == (o.x, o.y) if isinstance(o, Point) else NotImplemented
    def __hash__(self): return hash((self.x, self.y))      # 用参与比较的同一组字段

p = Point(1, 2)
seen = {p}
print(Point(1, 2) in seen)
p.x = 9                              # 放进集合后又改了字段
print(p in seen, len(seen))
```

```output
True
False 1
```

第二行的 `p` 明明在集合里却查不到：它按旧哈希存放，用新哈希去找。所以**可哈希的对象应该不可变**，用 `@dataclass(frozen=True)` 就自动满足。

## 常见坑

- **给所有类都实现一堆运算符**：`meter1 + meter2` 是什么意思？含义不直观就写成有名字的方法。
- **`__bool__` 没定义但定义了 `__len__`**：空容器对象在 `if obj:` 里为假。想判断有没有传入，写 `is not None`。
- **重写 `__getattribute__`**：它拦截每一次访问，稍不注意就无限递归。绝大多数情况需要的是 `__getattr__`。
- **`__del__` 里做清理**：执行时机不确定，用 `with`。
- **在实例上放特殊方法**：`obj.__len__ = lambda: 3` 对 `len(obj)` 无效，隐式调用只在类上查找。

## 自测题

> [!QUESTION] `Series` 没写 `__iter__`，为什么能用 `for` 遍历？
> 解释器找不到 `__iter__` 时，会退回用 `__getitem__`，从 0 开始依次取下标，直到 `IndexError`。`in` 和 `max` 也是这样工作的。

> [!QUESTION] `Protocol` 和 Java 接口最大的不同是什么？
> 实现方不需要声明。只要方法名和签名对得上，静态检查就认为它满足协议，所以可以给第三方库里的类补接口，不用改它的源码。

> [!QUESTION] 为什么 `property` 不会被实例字典里的同名键覆盖？
> `property` 定义了 `__set__`，是数据描述符，查找顺序排在实例字典前面。而普通函数只有 `__get__`，是非数据描述符，实例上的同名属性可以盖住它。

> [!QUESTION] `__getattr__` 里抛 `KeyError` 会造成什么问题？
> `hasattr(obj, "x")` 和 `getattr(obj, "x", 默认值)` 只处理 `AttributeError`，`KeyError` 会直接穿出来，调用方看到莫名其妙的错误。`copy`、`pickle` 等会探测特殊属性的库也会出错。

> [!QUESTION] 把可变对象放进集合后修改字段，会发生什么？
> 哈希值变了，集合还按旧哈希存放，于是查不到、删不掉，对象却还占着位置。解决办法是让参与哈希的字段不可变。
