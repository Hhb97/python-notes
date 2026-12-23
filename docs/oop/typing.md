---
level: 进阶
tags: [类型注解, mypy, 泛型, Pydantic]
summary: 注解怎么写、谁来检查、泛型的新语法，以及用 Pydantic 在系统入口把脏数据挡在外面。
---

# 类型注解与 Pydantic 校验

> [!ABSTRACT] 一句话版本
> - 注解给**工具和人**看，解释器不检查；要有保障就在 CI 里跑 mypy 或 Pyright。
> - 自己写的代码靠静态检查，外面来的数据靠 Pydantic 在运行时校验。
> - 先标注函数签名，局部变量基本不用写，工具能推断出来。

## 一、谁在用这些注解

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 1：类型注解在写代码时由检查工具使用，Pydantic 在运行时使用同一份注解校验外部数据">
<rect class="b1" x="290" y="20" width="180" height="56" rx="8"/>
<text class="tb" x="380" y="38" text-anchor="middle" dominant-baseline="middle">类型注解</text>
<text class="ts" x="380" y="59" text-anchor="middle" dominant-baseline="middle">kwh: float</text>
<rect class="b2" x="60" y="120" width="240" height="60" rx="8"/>
<text class="tb" x="180" y="140" text-anchor="middle" dominant-baseline="middle">写代码时：mypy / Pyright</text>
<text class="ts" x="180" y="161" text-anchor="middle" dominant-baseline="middle">检查自己写的代码是否一致</text>
<rect class="b3" x="460" y="120" width="240" height="60" rx="8"/>
<text class="tb" x="580" y="140" text-anchor="middle" dominant-baseline="middle">运行时：Pydantic</text>
<text class="ts" x="580" y="161" text-anchor="middle" dominant-baseline="middle">校验外面来的数据</text>
<line class="l" x1="330" y1="76" x2="200" y2="120" marker-end="url(#arr)"/>
<line class="l" x1="430" y1="76" x2="560" y2="120" marker-end="url(#arr)"/>
<text class="ta" x="380" y="150" text-anchor="middle" dominant-baseline="middle">解释器自己不看</text>
</svg>
<figcaption>图 1：同一份注解有两个使用者，分别管「代码」和「数据」</figcaption>
</figure>

```pycon
>>> def bill(kwh: float, rate: float = 0.6) -> float:
...     return kwh * rate
...
>>> bill("ab", 3)                  # 违反注解，照样执行
'ababab'
>>> bill.__annotations__["kwh"]
<class 'float'>
```

类型不对却没报错，还得到一个荒唐的结果。用 mypy 检查同一段代码，它会指出第一个参数应为 `float`，实际是 `str`。

## 二、常用写法

| 含义 | 写法（3.10 及以后） | 旧写法 |
| --- | --- | --- |
| 可能为空 | `str \| None` | `Optional[str]` |
| 几种之一 | `int \| str` | `Union[int, str]` |
| 列表、字典 | `list[str]`、`dict[str, float]` | `List[str]`、`Dict[…]` |
| 两个元素的元组 | `tuple[str, float]` | `Tuple[…]` |
| 任意长度的元组 | `tuple[float, ...]` | |
| 函数 | `Callable[[int, str], bool]` | 从 `collections.abc` 导入 |
| 只能取几个值 | `Literal["A", "B", "C"]` | |
| 结构固定的字典 | `TypedDict` | |

参数类型写宽一点，返回类型写准一点：

```python
from collections.abc import Iterable, Mapping

def total(rows: Iterable[Mapping[str, float]]) -> dict[str, float]:
    out: dict[str, float] = {}          # 空容器推断不出元素类型，需要标注
    for row in rows:
        for k, v in row.items():
            out[k] = out.get(k, 0.0) + v
    return out

print(total([{"a": 1.0}, {"a": 2.0, "b": 3.0}]))
```

```output
{'a': 3.0, 'b': 3.0}
```

写 `Iterable` 而不是 `list`，调用方就能传生成器、元组；写 `Mapping` 则说明函数不会修改它。

> [!TIP] Any 和 object 不一样
> `Any` 表示「别检查了」，对它做什么都不报错，还会传染到后面的变量。`object` 表示「什么都可能是」，使用前必须先判断类型。确实不知道类型时，用 `object` 更安全。

## 三、收窄与泛型

检查工具能看懂 `if`，在分支里自动把类型变窄：

```python
def show(value: float | None) -> str:
    if value is None:
        return "缺测"
    return f"{value:.1f}"       # 到这里 value 一定是 float

print(show(None), show(3.14159))
```

```output
缺测 3.1
```

去掉那个 `if`，检查工具就会报 `None` 不支持这种格式化。**漏判 `None` 是它抓得最多、也最有价值的一类错误。**

泛型从 3.12 起有了专门的语法，和 Java 的 `<T>` 很像：

```python
def first[T](items: list[T], default: T) -> T:
    return items[0] if items else default

class Box[T]:
    def __init__(self, item: T) -> None: self.item = item
    def get(self) -> T: return self.item

type Reading = tuple[str, float]        # 类型别名

r: Reading = first([("M1", 1.5)], ("-", 0.0))
print(r, Box(3).get())
```

```output
('M1', 1.5) 3
```

老代码里会看到 `T = TypeVar("T")` 加 `Generic[T]`，含义相同。

## 四、Pydantic：运行时校验

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 2：外部 JSON 经过 Pydantic 模型后，要么得到类型正确的对象，要么得到完整的错误列表">
<rect class="b" x="20" y="60" width="180" height="90" rx="8"/>
<text class="tm" x="110" y="84" text-anchor="middle" dominant-baseline="middle">"meter": "M1"</text>
<text class="tm" x="110" y="106" text-anchor="middle" dominant-baseline="middle">"kwh": "12.5"</text>
<text class="tm" x="110" y="128" text-anchor="middle" dominant-baseline="middle">"ts": "2026-12-01…"</text>
<rect class="b1" x="280" y="72" width="170" height="64" rx="8"/>
<text class="tb" x="365" y="94" text-anchor="middle" dominant-baseline="middle">ReadingIn</text>
<text class="ts" x="365" y="115" text-anchor="middle" dominant-baseline="middle">转换 + 校验</text>
<rect class="b2" x="540" y="20" width="200" height="72" rx="8"/>
<text class="tb" x="640" y="44" text-anchor="middle" dominant-baseline="middle">合法：模型对象</text>
<text class="ts" x="640" y="68" text-anchor="middle" dominant-baseline="middle">kwh = 12.5（float）</text>
<rect class="b4" x="540" y="120" width="200" height="72" rx="8"/>
<text class="tb" x="640" y="144" text-anchor="middle" dominant-baseline="middle">不合法：ValidationError</text>
<text class="ts" x="640" y="168" text-anchor="middle" dominant-baseline="middle">列出每个字段的问题</text>
<line class="l" x1="200" y1="105" x2="280" y2="105" marker-end="url(#arr)"/>
<line class="l" x1="450" y1="92" x2="540" y2="60" marker-end="url(#arr)"/>
<line class="l" x1="450" y1="116" x2="540" y2="150" marker-end="url(#arr)"/>
</svg>
<figcaption>图 2：在入口处把字符串变成类型正确的对象，错误一次列全</figcaption>
</figure>

```python
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

class ReadingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")     # 多余的字段也报错

    meter: str = Field(pattern=r"^M\d+$")
    kwh: float = Field(ge=0, le=1_000_000)
    phase: Literal["A", "B", "C"] = "A"
    ts: datetime

    @field_validator("ts")
    @classmethod
    def must_have_tz(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("时间必须带时区")
        return v

r = ReadingIn.model_validate_json('{"meter": "M1", "kwh": "12.5", "ts": "2026-12-01T10:00:00+08:00"}')
print(type(r.kwh).__name__, r.kwh, r.phase, r.ts.utcoffset())
print(r.model_dump_json())
```

```output
float 12.5 A 8:00:00
{"meter":"M1","kwh":12.5,"phase":"A","ts":"2026-12-01T10:00:00+08:00"}
```

字符串 `"12.5"` 被转成了浮点数，这是默认的宽松模式。不想自动转换，用 `ConfigDict(strict=True)`。

校验失败时，它会**一次报告所有问题**，而不是碰到第一个就停：

```python
try:
    ReadingIn.model_validate({"meter": "X1", "kwh": -3, "ts": "2026-12-01T10:00:00", "volt": 1})
except ValidationError as e:
    for err in e.errors():
        print(err["loc"], err["type"], "|", err["msg"])
```

```output
('meter',) string_pattern_mismatch | String should match pattern '^M\d+$'
('kwh',) greater_than_equal | Input should be greater than or equal to 0
('ts',) value_error | Value error, 时间必须带时区
('volt',) extra_forbidden | Extra inputs are not permitted
```

## 例子：dataclass、TypedDict、Pydantic 怎么分工

同一条读数，经过系统时应该换三种形态：

| 位置 | 用什么 | 为什么 |
| --- | --- | --- |
| 接口入参、消息队列、配置文件 | Pydantic 模型 | 数据不可信，要校验并给出清楚的错误 |
| 业务逻辑内部 | `dataclass(frozen=True)` | 已经可信，不必重复校验，创建更快 |
| 只是给现成字典补类型 | `TypedDict` | 运行时还是普通字典，零开销 |

```python
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Reading2:
    meter: str
    kwh: float

def to_domain(payload: str) -> Reading2:
    dto = ReadingIn.model_validate_json(payload)      # 边界：校验
    return Reading2(dto.meter, dto.kwh)               # 内部：只留业务需要的字段

print(to_domain('{"meter": "M8", "kwh": 7, "ts": "2026-12-01T02:00:00Z"}'))
```

```output
Reading2(meter='M8', kwh=7.0)
```

小项目不必分这么细，直接用 Pydantic 对象走到底也可以。当接口字段开始和业务字段不一致时，再拆成两个。

## 深化：注解什么时候求值

3.13 及以前，函数注解在**定义时就求值**，所以引用后面才定义的类会报 `NameError`。常见的解决办法是加引号，或者在文件开头写 `from __future__ import annotations`，让注解全部变成字符串。

3.14 起默认**延迟求值**（PEP 649），用到时才计算，上面两种写法基本不再需要。

这件事会影响运行时读取注解的库。Pydantic 和 FastAPI 都要拿到真实的类型，如果把某个类的导入放进 `if TYPE_CHECKING:` 里，静态检查能通过，运行时却找不到这个名字，建模型时就报错。**给运行时库用的类型，要正常导入。**

泛型参数在运行时同样不检查：`isinstance(x, list[int])` 会直接抛 `TypeError`，要校验元素类型，用 Pydantic 的 `TypeAdapter`：

```pycon
>>> from pydantic import TypeAdapter
>>> TypeAdapter(list[int]).validate_python(["1", 2])
[1, 2]
```

## 常见坑

- **写了注解但没人检查**：注解会过时，过时的注解比没有更误导人。把检查放进 CI。
- **`def f(x: int = None)`**：应写 `int | None = None`。
- **到处 `# type: ignore`**：至少写上错误码，如 `# type: ignore[arg-type]`，并说明原因。
- **把 `float` 用于金额**：注解和校验都救不了精度，用 `Decimal`。
- **给老项目一次性开最严格模式**：几千条错误没人改得完。先对新文件从严，再逐步扩大。

## 自测题

> [!QUESTION] `bill("ab", 3)` 为什么能运行？
> 注解在运行时不检查。字符串乘整数是合法操作，结果是重复三遍。要拦住它，需要静态检查工具，或者在入口用 Pydantic 校验。

> [!QUESTION] 参数标注 `Iterable[str]` 和 `list[str]` 有什么差别？
> 前者只要求能遍历，生成器、元组、集合都能传；后者只接受列表。如果函数里要用 `len`、下标或遍历两次，就不能标 `Iterable`，应该用 `Sequence` 或 `list`。

> [!QUESTION] Pydantic 把 `"12.5"` 转成 12.5，什么时候这是问题？
> 当上游类型出错本身就该被发现时，例如对账接口。宽松模式会掩盖对方的缺陷，可以对整个模型或单个字段开启 `strict=True`。

> [!QUESTION] `Any` 和 `object` 作参数类型有什么区别？
> 两者都能接收任何值。`Any` 会关掉检查，对它调用任何方法都不提示；`object` 则要求先用 `isinstance` 收窄才能使用，错误能被发现。

> [!QUESTION] 为什么不在业务内部的每个函数都用 Pydantic 校验一遍？
> 数据在边界校验过就是可信的，内部重复校验既慢又啰嗦。内部的类型一致性由静态检查保证，两者分工不同。
