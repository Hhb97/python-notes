---
level: 基础
tags: [参数, 作用域, 闭包, lambda]
summary: 位置参数、关键字参数与 *args、**kwargs 怎么配合，名字按什么顺序查找，闭包为什么会记错值。
---

# 函数：参数、作用域与闭包

> [!ABSTRACT] 一句话版本
> - Python 没有重载，用**默认值和关键字参数**代替；`*` 后面的参数必须写名字传。
> - 名字按 L → E → G → B（局部、外层函数、全局、内置）查找；在函数里赋值就默认是局部变量。
> - 闭包记住的是**变量**，不是变量当时的值，循环里建函数要特别小心。

## 一、参数的五种写法

```python
def query(meter, /, start, end="now", *fields, limit=100, **extra):
    return f"{meter=} {start=} {end=} {fields=} {limit=} {extra=}"

print(query("M1", "09:00"))
print(query("M1", "09:00", "10:00", "kwh", "volt", limit=5, unit="V"))
```

```output
meter='M1' start='09:00' end='now' fields=() limit=100 extra={}
meter='M1' start='09:00' end='10:00' fields=('kwh', 'volt') limit=5 extra={'unit': 'V'}
```

| 写法 | 含义 | 例子里的参数 |
| --- | --- | --- |
| `/` 之前 | 只能按位置传，以后改名不影响调用方 | `meter` |
| 普通参数 | 位置、名字都行 | `start`、`end` |
| `*fields` | 收走多余的位置参数，得到元组 | `fields` |
| `*` 之后 | **只能按名字传** | `limit` |
| `**extra` | 收走多余的关键字参数，得到字典 | `extra` |

调用时的 `*` 和 `**` 方向相反，是把容器拆开传进去：

```pycon
>>> def area(w, h): return w * h
>>> size = {"w": 3, "h": 4}
>>> area(**size), area(*[5, 6])
(12, 30)
```

布尔开关和容易记混的参数，都应该放在单独的 `*` 之后，强制写名字：

```pycon
>>> def export(path, *, overwrite=False, header=True): return overwrite, header
>>> export("a.csv", overwrite=True)
(True, True)
>>> export("a.csv", True)             # 看不懂 True 是什么意思，直接不让传
Traceback (most recent call last):
  ...
TypeError: export() takes 1 positional argument but 2 were given
```

## 二、作用域：LEGB

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：LEGB 名字查找顺序，从最内层函数向外找">
<rect class="b" x="20" y="20" width="720" height="190" rx="8"/>
<text class="tb" x="34" y="34" dominant-baseline="middle">B 内置：len、print、sum</text>
<rect class="b1" x="50" y="50" width="560" height="146" rx="8"/>
<text class="tb" x="64" y="64" dominant-baseline="middle">G 模块全局：RATE = 0.6</text>
<rect class="b2" x="80" y="80" width="420" height="102" rx="8"/>
<text class="tb" x="94" y="94" dominant-baseline="middle">E 外层函数：total = 0</text>
<rect class="b3" x="110" y="110" width="280" height="56" rx="8"/>
<text class="tb" x="124" y="124" dominant-baseline="middle">L 局部：kwh</text>
<text class="t" x="250" y="150" text-anchor="middle" dominant-baseline="middle">查 total：L 没有 → E 有，停</text>
</svg>
<figcaption>图 1：从里往外找，找到就停；赋值默认发生在最里层</figcaption>
</figure>

解释器在**编译函数时**就决定每个名字属于哪一层：函数体里只要出现过对它的赋值，它在整个函数里都是局部变量。所以下面的代码会报错：

```pycon
>>> count = 0
>>> def hit():
...     count += 1           # 有赋值，count 被当成局部变量，但还没有值
...
>>> hit()
Traceback (most recent call last):
  ...
UnboundLocalError: cannot access local variable 'count' where it is not associated with a value
```

要改外层的变量，得声明：`global` 指向模块级，`nonlocal` 指向外层函数。只读不需要声明。

```python
def make_counter():
    total = 0
    def add(kwh):
        nonlocal total       # 去掉这行就是上面的错误
        total += kwh
        return total
    return add

c1, c2 = make_counter(), make_counter()
print(c1(10), c1(5), c2(1))
```

```output
10 15 1
```

`c1` 和 `c2` 各有一份 `total`，互不影响。

> [!NOTE] if 和 for 不产生作用域
> 和 Java 不同，`for i in range(3)` 结束后 `i` 仍然存在，值是 2。只有函数、类、模块和推导式才有自己的作用域。

## 三、函数也是对象

函数可以放进字典、当参数传、当返回值。用字典做分发，比一长串 `if` 清楚：

```python
def by_flat(kwh): return kwh * 0.6
def by_step(kwh): return min(kwh, 100) * 0.5 + max(kwh - 100, 0) * 0.9

PRICING = {"flat": by_flat, "step": by_step}

print(PRICING["flat"](150), PRICING["step"](150))
```

```output
90.0 95.0
```

阶梯价手算：前 100 度 × 0.5 = 50，剩下 50 度 × 0.9 = 45，合计 95。

`lambda` 只能写一个表达式，适合当 `key` 这种一次性的小函数。需要取名字的，就用 `def`，报错时堆栈里也能看到名字。

## 四、闭包记住的是变量

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 2：三个 lambda 共享同一个变量 i，循环结束后都得到 2">
<text class="tm" x="190" y="24" text-anchor="middle" dominant-baseline="middle">lambda: i（晚绑定）</text>
<text class="tm" x="570" y="24" text-anchor="middle" dominant-baseline="middle">lambda i=i: i（早绑定）</text>
<rect class="b1" x="30" y="46" width="110" height="34" rx="6"/>
<text class="tb" x="85" y="63" text-anchor="middle" dominant-baseline="middle">函数 0</text>
<line class="l" x1="140" y1="63" x2="240" y2="113" marker-end="url(#arr)"/>
<rect class="b1" x="420" y="46" width="110" height="34" rx="6"/>
<text class="tb" x="475" y="63" text-anchor="middle" dominant-baseline="middle">函数 0</text>
<line class="l" x1="530" y1="63" x2="620" y2="63" marker-end="url(#arr)"/>
<rect class="b2" x="620" y="46" width="100" height="34" rx="6"/>
<text class="t" x="670" y="63" text-anchor="middle" dominant-baseline="middle">默认值 0</text>
<rect class="b1" x="30" y="96" width="110" height="34" rx="6"/>
<text class="tb" x="85" y="113" text-anchor="middle" dominant-baseline="middle">函数 1</text>
<line class="l" x1="140" y1="113" x2="240" y2="113" marker-end="url(#arr)"/>
<rect class="b1" x="420" y="96" width="110" height="34" rx="6"/>
<text class="tb" x="475" y="113" text-anchor="middle" dominant-baseline="middle">函数 1</text>
<line class="l" x1="530" y1="113" x2="620" y2="113" marker-end="url(#arr)"/>
<rect class="b2" x="620" y="96" width="100" height="34" rx="6"/>
<text class="t" x="670" y="113" text-anchor="middle" dominant-baseline="middle">默认值 1</text>
<rect class="b1" x="30" y="146" width="110" height="34" rx="6"/>
<text class="tb" x="85" y="163" text-anchor="middle" dominant-baseline="middle">函数 2</text>
<line class="l" x1="140" y1="163" x2="240" y2="113" marker-end="url(#arr)"/>
<rect class="b1" x="420" y="146" width="110" height="34" rx="6"/>
<text class="tb" x="475" y="163" text-anchor="middle" dominant-baseline="middle">函数 2</text>
<line class="l" x1="530" y1="163" x2="620" y2="163" marker-end="url(#arr)"/>
<rect class="b2" x="620" y="146" width="100" height="34" rx="6"/>
<text class="t" x="670" y="163" text-anchor="middle" dominant-baseline="middle">默认值 2</text>
<rect class="b4" x="240" y="96" width="110" height="34" rx="6"/>
<text class="tb" x="295" y="113" text-anchor="middle" dominant-baseline="middle">变量 i = 2</text>
<text class="ts" x="295" y="150" text-anchor="middle" dominant-baseline="middle">循环结束时的值</text>
</svg>
<figcaption>图 2：左边三个函数读的是同一个变量，右边各自存了一份</figcaption>
</figure>

```pycon
>>> late = [lambda: i for i in range(3)]
>>> [f() for f in late]
[2, 2, 2]
>>> early = [lambda i=i: i for i in range(3)]     # 默认值在定义时求值，各存一份
>>> [f() for f in early]
[0, 1, 2]
```

Java 编译器要求捕获的变量是 effectively final，直接堵死了这个坑。Python 不拦你。

更清楚的写法是用 `functools.partial`，把参数提前绑好：

```pycon
>>> from functools import partial
>>> tasks = [partial(pow, 2, n) for n in (3, 5, 10)]
>>> [t() for t in tasks]
[8, 32, 1024]
```

## 例子：带状态的过载检测

要求：连续 3 次超过阈值才告警，中间只要有一次正常就清零。

```python
def overload_detector(limit, times=3):
    streak = 0                       # 被闭包记住的状态
    def feed(value):
        nonlocal streak
        streak = streak + 1 if value > limit else 0
        return streak >= times
    return feed

feed = overload_detector(limit=100)
print([feed(v) for v in (101, 105, 90, 120, 130, 140, 150, 80)])
```

```output
[False, False, False, False, False, True, True, False]
```

| 读数 | 101 | 105 | 90 | 120 | 130 | 140 | 150 | 80 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `streak` | 1 | 2 | 0 | 1 | 2 | 3 | 4 | 0 |
| 告警？ | 否 | 否 | 否 | 否 | 否 | **是** | **是** | 否 |

150 那次仍然返回真。如果只想在刚触发时通知一次，把条件改成 `streak == times`。

闭包适合「一点状态 + 一个动作」。如果还需要重置、查询当前计数，就该换成类了。

## 深化：看看闭包存在哪里

外层函数返回后，`streak` 没有消失，它被放进了一个叫 cell 的对象里，由内层函数引用：

```pycon
>>> feed.__code__.co_freevars            # 从外层借来的变量名，按字母序
('limit', 'streak', 'times')
>>> [c.cell_contents for c in feed.__closure__]
[100, 0, 3]
```

`streak` 现在是 0，因为最后一个读数 80 把它清零了。`nonlocal` 改的就是 cell 里的内容。

这也解释了晚绑定：三个 `lambda` 的 `__closure__` 指向**同一个 cell**，循环结束后里面是 2。而默认值存在每个函数自己的 `__defaults__` 里，互不相干。

另一个后果是内存：闭包会让它引用的对象一直活着。如果外层有个很大的 DataFrame，而内层函数只用了其中一个数，应该先把那个数取出来再闭包。

## 常见坑

- **可变默认参数**：`def f(x, acc=[])` 的列表是所有调用共用的，见[对象模型](#/core/object-model)。
- **函数里给全局变量赋值却没生效**：只是新建了同名的局部变量。更好的办法是作为参数传入、作为结果返回。
- **用内置名当变量名**：`list = [1, 2]` 之后，`list("ab")` 就报 `'list' object is not callable`。常见的还有 `id`、`type`、`input`、`sum`。
- **用 `**kwargs` 一路透传**：参数名拼错不会报错，IDE 也没有提示。对外的函数把参数写全。
- **忘了 `return`**：函数默默返回 `None`，调用处再出错时离原因已经很远。

## 自测题

> [!QUESTION] `def f(a, *, b)` 里的星号有什么用？
> 星号之后的参数只能用名字传，`f(1, b=2)` 可以，`f(1, 2)` 报 `TypeError`。适合布尔开关这类只看值猜不出意思的参数。

> [!QUESTION] 函数里只读全局变量 `RATE` 要写 `global` 吗？
> 不用。查找会自动从局部走到全局。只有要在函数里给它重新赋值时才需要 `global`。修改全局列表的内容（如 `append`）也不需要，因为没有对名字赋值。

> [!QUESTION] `[lambda: i for i in range(3)]` 为什么全返回 2？
> 三个函数引用同一个变量 `i`，调用时才去取值，这时循环已经结束，`i` 是 2。用默认参数 `lambda i=i: i` 或 `partial` 可以在创建时就把值固定下来。

> [!QUESTION] 例子中的检测器，读数依次是 101、102、103、99、101 时返回什么？
> 假、假、真、假、假。`streak` 依次是 1、2、3、0、1，只有第三个达到 3。

> [!QUESTION] 没有方法重载，怎么支持「传 ID 或传对象」两种调用？
> 常见做法是写两个名字清楚的函数，或者用关键字参数区分。按类型分发可以用 `functools.singledispatch`，它根据第一个参数的类型选择实现。
