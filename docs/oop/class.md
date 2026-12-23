---
level: 基础
tags: [class, property, dataclass, 继承]
summary: 类属性与实例属性的查找规则、property 的用法、dataclass 省掉样板代码，以及 super 在多继承下的真实含义。
---

# 类、属性与 dataclass

> [!ABSTRACT] 一句话版本
> - 实例属性写在 `__init__` 里，写在类体里的是**所有实例共享**的类属性。
> - 不写 getter / setter，需要校验时再换成 `property`，调用方一行都不用改。
> - 主要用来装数据的类用 `@dataclass`，相当于 Java 的 `record` 或 Lombok。

## 一、类的基本写法

```python
class Meter:
    unit = "kWh"                      # 类属性，全体共享

    def __init__(self, name, kwh=0.0):
        self.name = name              # 实例属性，在这里声明并赋值
        self._kwh = kwh               # 单下划线：约定为内部使用

    def describe(self):               # self 必须显式写出来
        return f"{self.name}: {self._kwh} {self.unit}"

m1, m2 = Meter("M1", 3.0), Meter("M2")
print(m1.describe(), "|", m2.describe())
```

```output
M1: 3.0 kWh | M2: 0.0 kWh
```

`m1.describe()` 就是 `Meter.describe(m1)`，`self` 只是第一个参数的习惯名字。

| Java | Python |
| --- | --- |
| `private` | 没有。`_name` 是约定，`__name` 会被改名为 `_类名__name`，主要防止子类误覆盖 |
| `static` 方法 | `@staticmethod`，但多数时候写成模块级函数就行 |
| 静态工厂 `of()` | `@classmethod`，第一个参数是类本身，子类调用得到子类实例 |
| `toString()` | `__repr__`（给开发者看）、`__str__`（给用户看） |
| 构造函数重载 | 默认参数，或多个 `classmethod` |

## 二、属性查找：先实例，后类

<figure class="fig">
<svg viewBox="0 0 760 220" class="dg" role="img" aria-label="图 1：读取 m1.unit 时先查实例字典，再查类字典；给 m1.unit 赋值只写进实例字典">
<rect class="b1" x="20" y="40" width="210" height="130" rx="8"/>
<text class="tb" x="125" y="60" text-anchor="middle" dominant-baseline="middle">实例 m1</text>
<rect class="b" x="36" y="78" width="178" height="28" rx="5"/>
<text class="tm" x="125" y="92" text-anchor="middle" dominant-baseline="middle">name = "M1"</text>
<rect class="b3" x="36" y="116" width="178" height="28" rx="5"/>
<text class="tm" x="125" y="130" text-anchor="middle" dominant-baseline="middle">unit = "MWh"</text>
<rect class="b1" x="280" y="40" width="210" height="130" rx="8"/>
<text class="tb" x="385" y="60" text-anchor="middle" dominant-baseline="middle">实例 m2</text>
<rect class="b" x="296" y="78" width="178" height="28" rx="5"/>
<text class="tm" x="385" y="92" text-anchor="middle" dominant-baseline="middle">name = "M2"</text>
<text class="ts" x="385" y="130" text-anchor="middle" dominant-baseline="middle">没有 unit，去类里找</text>
<rect class="b2" x="540" y="40" width="200" height="130" rx="8"/>
<text class="tb" x="640" y="60" text-anchor="middle" dominant-baseline="middle">类 Meter</text>
<rect class="b" x="556" y="78" width="168" height="28" rx="5"/>
<text class="tm" x="640" y="92" text-anchor="middle" dominant-baseline="middle">unit = "kWh"</text>
<rect class="b" x="556" y="116" width="168" height="28" rx="5"/>
<text class="t" x="640" y="130" text-anchor="middle" dominant-baseline="middle">方法 describe</text>
<line class="l" x1="474" y1="130" x2="556" y2="94" marker-end="url(#arr)"/>
<text class="tm" x="125" y="196" text-anchor="middle" dominant-baseline="middle">m1.unit → "MWh"</text>
<text class="tm" x="385" y="196" text-anchor="middle" dominant-baseline="middle">m2.unit → "kWh"</text>
</svg>
<figcaption>图 1：读取沿着实例 → 类往上找，赋值永远落在实例上</figcaption>
</figure>

```pycon
>>> m1.unit = "MWh"             # 在实例上新建同名属性，遮住类属性
>>> m1.unit, m2.unit, Meter.unit
('MWh', 'kWh', 'kWh')
>>> m1.__dict__
{'name': 'M1', '_kwh': 3.0, 'unit': 'MWh'}
>>> del m1.unit                  # 删掉后又看到类属性
>>> m1.unit
'kWh'
```

读会往上找，写只写在实例上。所以类属性放**可变对象**会出事：

```pycon
>>> class Group:
...     members = []             # 错误：全体共享一个列表
...     def add(self, m): self.members.append(m)
...
>>> g1, g2 = Group(), Group()
>>> g1.add("M1")
>>> g2.members
['M1']
```

`append` 是读取后修改内容，没有对 `self.members` 赋值，所以改的是类上那一份。

## 三、property：字段升级成方法

先公开字段，等到需要校验或计算时再换，访问语法不变：

```python
class Load:
    def __init__(self, current, limit):
        self.limit = limit
        self.current = current        # 走下面的 setter，构造时也会校验

    @property
    def current(self):
        return self._current

    @current.setter
    def current(self, value):
        if value < 0:
            raise ValueError(f"电流不能为负：{value}")
        self._current = value

    @property
    def ratio(self):                  # 只读，每次现算
        return self._current / self.limit

load = Load(80, 100)
load.current = 95
print(load.ratio)
try:
    load.current = -1
except ValueError as e:
    print(e)
```

```output
0.95
电流不能为负：-1
```

`property` 看起来像字段，所以里面不要做查库、发请求这种慢操作，也不要有副作用。

## 四、dataclass：装数据的类

```python
from dataclasses import dataclass, field, replace

@dataclass(frozen=True, slots=True)
class Reading:
    meter: str
    kwh: float
    tags: tuple[str, ...] = ()
    raw: bytes = field(default=b"", repr=False, compare=False)

a = Reading("M1", 12.5)
print(a)
print(a == Reading("M1", 12.5, raw=b"\x01"))    # raw 不参与比较
print(replace(a, kwh=13.0))                      # 不可变，改字段要生成新对象
print(len({a, Reading("M1", 12.5)}))             # frozen 后可哈希，能放进集合
```

```output
Reading(meter='M1', kwh=12.5, tags=())
True
Reading(meter='M1', kwh=13.0, tags=())
1
```

| 选项 | 作用 | 建议 |
| --- | --- | --- |
| `frozen=True` | 不能改字段，自动可哈希 | 值对象默认加上，类似 `record` |
| `slots=True` | 不用 `__dict__`，省内存，拼错属性名会报错 | 实例很多时加 |
| `order=True` | 按字段顺序生成大小比较 | 需要排序时加 |
| `kw_only=True` | 构造时必须写字段名 | 字段超过四五个时加 |

可变默认值要用 `field(default_factory=list)`。直接写 `= []` 会在定义时就报错，算是把[可变默认参数](#/core/object-model)的坑堵上了：

```pycon
>>> @dataclass
... class Bad:
...     items: list = []
...
Traceback (most recent call last):
  ...
ValueError: mutable default <class 'list'> for field items is not allowed: use default_factory
```

注意 `dataclass` **不校验类型**，`Reading("M1", "abc")` 照样能建出来。外部输入要校验用 [Pydantic](#/oop/typing)。

## 例子：让 dataclass 在构造时校验

`__post_init__` 在自动生成的 `__init__` 之后执行，适合放校验和派生字段：

```python
@dataclass
class Tariff:
    peak: float
    valley: float
    ratio: float = field(init=False)        # 不由外部传入

    def __post_init__(self):
        if not 0 < self.valley <= self.peak:
            raise ValueError(f"谷价 {self.valley} 应大于 0 且不高于峰价 {self.peak}")
        self.ratio = round(self.peak / self.valley, 2)

    @classmethod
    def from_text(cls, text):               # 代替构造函数重载
        peak, valley = map(float, text.split("/"))
        return cls(peak, valley)

print(Tariff.from_text("1.2/0.4"))
for text in ("0.4/1.2", "1.2/0"):
    try:
        Tariff.from_text(text)
    except ValueError as e:
        print(e)
```

```output
Tariff(peak=1.2, valley=0.4, ratio=3.0)
谷价 1.2 应大于 0 且不高于峰价 0.4
谷价 0.0 应大于 0 且不高于峰价 1.2
```

| 输入 | peak, valley | `0 < valley <= peak` | 结果 |
| --- | --- | --- | --- |
| `1.2/0.4` | 1.2, 0.4 | 成立 | ratio = 3.0 |
| `0.4/1.2` | 0.4, 1.2 | 1.2 > 0.4，不成立 | 报错，多半是写反了 |
| `1.2/0` | 1.2, 0.0 | 0 不大于 0，不成立 | 报错，避免了后面的除零 |

校验放在构造里，好处是**只要拿到一个 `Tariff` 对象，它就一定合法**，后面的代码不用反复检查。

## 深化：super 调的是「下一个」，不是父类

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 2：多继承类 SmartMeter 的方法解析顺序">
<rect class="b" x="310" y="20" width="140" height="36" rx="6"/>
<text class="tb" x="380" y="38" text-anchor="middle" dominant-baseline="middle">Device</text>
<rect class="b2" x="170" y="80" width="140" height="36" rx="6"/>
<text class="tb" x="240" y="98" text-anchor="middle" dominant-baseline="middle">NetMixin</text>
<rect class="b3" x="450" y="80" width="140" height="36" rx="6"/>
<text class="tb" x="520" y="98" text-anchor="middle" dominant-baseline="middle">LogMixin</text>
<rect class="b1" x="310" y="140" width="140" height="36" rx="6"/>
<text class="tb" x="380" y="158" text-anchor="middle" dominant-baseline="middle">SmartMeter</text>
<line class="l" x1="240" y1="80" x2="340" y2="56" marker-end="url(#arr)"/>
<line class="l" x1="520" y1="80" x2="420" y2="56" marker-end="url(#arr)"/>
<line class="l" x1="340" y1="140" x2="260" y2="116" marker-end="url(#arr)"/>
<line class="l" x1="420" y1="140" x2="500" y2="116" marker-end="url(#arr)"/>
<text class="ts" x="20" y="40" dominant-baseline="middle">实线：继承自</text>
<text class="tb" x="666" y="120" text-anchor="middle" dominant-baseline="middle">查找顺序</text>
<text class="ts" x="666" y="142" text-anchor="middle" dominant-baseline="middle">① SmartMeter</text>
<text class="ts" x="666" y="158" text-anchor="middle" dominant-baseline="middle">② NetMixin  ③ LogMixin</text>
<text class="ts" x="666" y="174" text-anchor="middle" dominant-baseline="middle">④ Device  ⑤ object</text>
</svg>
<figcaption>图 2：继承关系是菱形，查找顺序是一条线，每个类只出现一次</figcaption>
</figure>

```python
class Device:
    def start(self): return ["Device"]

class NetMixin(Device):
    def start(self): return ["Net", *super().start()]

class LogMixin(Device):
    def start(self): return ["Log", *super().start()]

class SmartMeter(NetMixin, LogMixin):
    def start(self): return ["Smart", *super().start()]

print(SmartMeter().start())
print([c.__name__ for c in SmartMeter.__mro__])
```

```output
['Smart', 'Net', 'Log', 'Device']
['SmartMeter', 'NetMixin', 'LogMixin', 'Device', 'object']
```

`NetMixin` 的父类是 `Device`，但它里面的 `super().start()` 调到了 `LogMixin`。因为 `super()` 沿着**实际对象的 MRO**（方法解析顺序）找下一个，`Device` 只会执行一次，不会出现菱形继承里重复初始化的问题。

由此得到两条规则：参与多继承的每个类都要调用 `super()`，断一环后面的就不执行；方法签名要一致。真正的建议是少用多继承，**优先组合**，混入类只加一两个方法、不带状态。

## 常见坑

- **忘了写 `self`**：报 `takes 0 positional arguments but 1 was given`，多出来的那个就是实例自己。
- **子类 `__init__` 没调 `super().__init__()`**：父类的字段不存在，用到时才报 `AttributeError`。
- **属性名拼错不报错**：`m.knh = 5` 会悄悄新建一个属性。加 `slots=True` 或用静态检查。
- **`property` 里返回 `self.current` 自己**：无限递归，内部要用另一个名字 `self._current`。
- **重写了 `__eq__` 却没管 `__hash__`**：Python 会把 `__hash__` 设为 `None`，对象不能再放进集合。

## 自测题

> [!QUESTION] `g1.add("M1")` 之后为什么 `g2.members` 也有 M1？
> `members` 定义在类体里，是类属性。`self.members.append` 先查实例，找不到就用类上的列表并原地修改，所以所有实例都看得到。应在 `__init__` 里写 `self.members = []`。

> [!QUESTION] `_x` 和 `__x` 有什么区别？
> `_x` 只是约定「内部使用」，没有任何限制。`__x` 在类体里会被改名为 `_类名__x`，目的是避免子类无意中用了同名属性；知道规则仍能从外部访问，不是真正的私有。

> [!QUESTION] `@classmethod` 和 `@staticmethod` 怎么选？
> 需要创建本类对象时用 `classmethod`，它拿到的 `cls` 是实际调用的类，子类调用会返回子类实例。完全不用 `self` 和 `cls` 的函数才是 `staticmethod`，这种多半直接写成模块级函数更好。

> [!QUESTION] `dataclass` 和 `namedtuple` 怎么选？
> 一般选 `dataclass(frozen=True, slots=True)`：有名字、可加方法、不会和普通元组相等。`NamedTuple` 的优势是本身就是元组，能解包、能传给要求元组的接口。

> [!QUESTION] 例子里 `NetMixin` 的 `super().start()` 为什么不是调用 `Device`？
> `super()` 按实例的 MRO 找当前类之后的下一个。对象是 `SmartMeter`，MRO 里 `NetMixin` 后面是 `LogMixin`。如果直接 `NetMixin().start()`，下一个才是 `Device`。
