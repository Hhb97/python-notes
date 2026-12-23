---
level: 进阶
tags: [pytest, fixture, 参数化, mock]
summary: 用 pytest 从一条断言写到参数化、fixture 和测试替身，并学会让代码本身变得好测。
---

# 测试：pytest 从断言到替身

> [!ABSTRACT] 一句话版本
> - 普通函数加普通 `assert` 就是测试，失败时 pytest 会把两边的值都打印出来。
> - 同一逻辑的多组数据用 `parametrize`，公共的准备和清理用 fixture。
> - 难测说明依赖写死了；把时间、网络、随机数作为参数传进来，比打补丁更可靠。

## 一、第一个测试

被测代码是一个分时电价函数：

```python
# 文件：tariff.py
def bill(kwh, hour):
    if kwh < 0:
        raise ValueError("用电量不能为负")
    if not 0 <= hour <= 23:
        raise ValueError(f"小时超出范围：{hour}")
    if 8 <= hour < 22:
        return round(kwh * 1.0, 2)       # 峰
    return round(kwh * 0.4, 2)           # 谷
```

```python
# 文件：test_basic.py
import pytest
from tariff import bill

def test_peak():
    assert bill(10, 12) == 10.0

def test_negative_is_rejected():
    with pytest.raises(ValueError, match="不能为负"):
        bill(-1, 12)
```

```python
import subprocess, sys

def pytest_run(*args):
    r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *args],
                       capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip().splitlines()

print(pytest_run("-q", "test_basic.py")[-1])
```

```output
2 passed in ...
```

文件名以 `test_` 开头、函数名以 `test_` 开头就会被自动发现，不需要继承类，也不用 `assertEquals`。

`match` 是正则，用来确认**是预期的那个错误**。只写 `pytest.raises(Exception)`，连参数名拼错的 `TypeError` 也会算通过。

断言失败时，pytest 会显示中间值：

```python
# 文件：test_fail.py
from tariff import bill

def test_wrong():
    assert bill(10, 23) == 10.0
```

```python
print("\n".join(l for l in pytest_run("-q", "test_fail.py") if l.startswith("E")))
```

```output
E       assert 4.0 == 10.0
E        +  where 4.0 = bill(10, 23)
```

## 二、参数化：专门测边界

时间分段最容易错在边界上，所以把边界两侧都列出来：

```python
# 文件：test_edge.py
import pytest
from tariff import bill

@pytest.mark.parametrize(
    ("hour", "expected"),
    [(7, 4.0), (8, 10.0), (21, 10.0), (22, 4.0), (0, 4.0), (23, 4.0)],
)
def test_boundary(hour, expected):
    assert bill(10, hour) == expected

@pytest.mark.parametrize("hour", [-1, 24])
def test_invalid_hour(hour):
    with pytest.raises(ValueError, match="超出范围"):
        bill(1, hour)
```

```python
print(pytest_run("-q", "test_edge.py")[-1])
```

```output
8 passed in ...
```

每组数据是独立的一条测试，一条失败不影响其他条，报告里也能看到是哪组数据。写成一个 `for` 循环的话，第一个失败后面就不跑了。

## 三、fixture：准备与清理

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 1：fixture 的执行顺序：yield 之前准备，测试运行，yield 之后清理">
<rect class="b1" x="40" y="40" width="190" height="60" rx="8"/>
<text class="tb" x="135" y="60" text-anchor="middle" dominant-baseline="middle">准备</text>
<text class="ts" x="135" y="81" text-anchor="middle" dominant-baseline="middle">建临时库、插数据</text>
<line class="l" x1="230" y1="70" x2="280" y2="70" marker-end="url(#arr)"/>
<rect class="b2" x="280" y="40" width="190" height="60" rx="8"/>
<text class="tb" x="375" y="60" text-anchor="middle" dominant-baseline="middle">测试函数</text>
<text class="ts" x="375" y="81" text-anchor="middle" dominant-baseline="middle">拿到 yield 出来的值</text>
<line class="l" x1="470" y1="70" x2="520" y2="70" marker-end="url(#arr)"/>
<rect class="b3" x="520" y="40" width="190" height="60" rx="8"/>
<text class="tb" x="615" y="60" text-anchor="middle" dominant-baseline="middle">清理</text>
<text class="ts" x="615" y="81" text-anchor="middle" dominant-baseline="middle">关连接、删文件</text>
<text class="tm" x="135" y="120" text-anchor="middle" dominant-baseline="middle">yield 之前</text>
<text class="tm" x="615" y="120" text-anchor="middle" dominant-baseline="middle">yield 之后</text>
<rect class="nf" x="280" y="136" width="430" height="44" rx="8"/>
<text class="ta" x="495" y="158" text-anchor="middle" dominant-baseline="middle">测试失败了，清理照样执行</text>
</svg>
<figcaption>图 1：准备、使用、清理写在同一个函数里，不会忘记配对</figcaption>
</figure>

测试函数的**参数名**和 fixture 的名字相同，pytest 就会自动传进来。这是一种很轻的依赖注入：

```python
# 文件：test_db.py
import sqlite3
import pytest

@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE reading (meter TEXT, kwh REAL)")
    yield conn                      # 交给测试
    conn.close()                    # 测试结束后执行，失败也会执行

@pytest.fixture
def db_with_data(db):               # fixture 可以依赖另一个 fixture
    db.executemany("INSERT INTO reading VALUES (?, ?)", [("M1", 1.5), ("M1", 2.5)])
    return db

def test_empty(db):
    assert db.execute("SELECT COUNT(*) FROM reading").fetchone() == (0,)

def test_sum(db_with_data):
    assert db_with_data.execute("SELECT SUM(kwh) FROM reading").fetchone() == (4.0,)

def test_export(tmp_path):          # 内置 fixture：每个测试一个独立的临时目录
    f = tmp_path / "out.csv"
    f.write_text("M1,1.5", encoding="utf-8")
    assert f.read_text(encoding="utf-8").startswith("M1")
```

```python
print(pytest_run("-q", "test_db.py")[-1])
```

```output
3 passed in ...
```

| 作用域 | 多久建一次 | 适合 |
| --- | --- | --- |
| `function`（默认） | 每个测试 | 会被修改的数据 |
| `module` | 每个文件 | 只读的较重数据 |
| `session` | 整次运行 | 启动容器、建连接池 |

跨文件共用的 fixture 放进 `conftest.py`，同目录及子目录自动可用，不需要导入。

## 四、测试替身：先考虑传参，再考虑打补丁

下面的函数直接读系统时间、直接发请求，很难测：

```python
# 示意：不好测的写法
def current_bill(meter):
    kwh = requests.get(f"http://gateway/{meter}").json()["kwh"]
    return bill(kwh, datetime.now().hour)
```

把依赖变成参数，测试就只是传两个假的函数：

```python
# 文件：service.py
from tariff import bill

def current_bill(meter, read, now):
    try:
        kwh = read(meter)
    except TimeoutError:
        return None                  # 设备没响应，这次不计费
    return bill(kwh, now().hour)
```

```python
# 文件：test_service.py
from datetime import datetime
from unittest.mock import Mock
from service import current_bill

NIGHT = lambda: datetime(2026, 12, 1, 23, 0)

def test_night_rate():
    read = Mock(return_value=10)
    assert current_bill("M1", read, NIGHT) == 4.0
    read.assert_called_once_with("M1")

def test_timeout_returns_none():
    read = Mock(side_effect=TimeoutError)
    assert current_bill("M1", read, NIGHT) is None
```

```python
print(pytest_run("-q", "test_service.py")[-1])
```

```output
2 passed in ...
```

改不了的老代码，再用 `monkeypatch`（pytest 内置）或 `unittest.mock.patch`。这时有一条最容易错的规则：**在使用的地方打补丁，不是在定义的地方**。

```python
# 文件：test_patch.py
import service

def test_patch_where_used(monkeypatch):
    monkeypatch.setattr("tariff.bill", lambda *a: -1)      # 没用：service 早已把 bill 绑到自己名下
    assert service.bill(10, 12) == 10.0
    monkeypatch.setattr("service.bill", lambda *a: -1)     # 有效
    assert service.bill(10, 12) == -1
```

```python
print(pytest_run("-q", "test_patch.py")[-1])
```

```output
1 passed in ...
```

原因就是 `from tariff import bill` 在 `service` 里新建了一个名字，见[模块与包](#/eng/project)。

## 例子：测试抓到一个真实的边界错误

假设有人把条件写成 `8 <= hour <= 22`，把 22 点也算进了高峰：

| hour | 7 | 8 | 21 | **22** | 23 |
| --- | --- | --- | --- | --- | --- |
| 正确价格 | 谷 4.0 | 峰 10.0 | 峰 10.0 | **谷 4.0** | 谷 4.0 |
| 错误实现 | 4.0 | 10.0 | 10.0 | **10.0** | 4.0 |

```python
from pathlib import Path
src = Path("tariff.py").read_text(encoding="utf-8")
Path("tariff.py").write_text(src.replace("8 <= hour < 22", "8 <= hour <= 22"), encoding="utf-8")
print([l for l in pytest_run("-q", "test_edge.py", "test_basic.py") if l.startswith("FAILED") or "passed" in l])
Path("tariff.py").write_text(src, encoding="utf-8")
```

```output
['FAILED test_edge.py::test_boundary[22-4.0] - assert 10.0 == 4.0', '1 failed, 9 passed in ...']
```

只有 `22` 这一组失败。如果测试只挑 12 点和凌晨 3 点这种「中间值」，两种实现都能通过，错误就会一直带到账单上。

## 深化：哪些该测，测到什么程度

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 2：测试金字塔，以及每一层在本页例子里对应什么">
<rect class="b4" x="270" y="16" width="220" height="58" rx="8"/>
<text class="tb" x="380" y="35" text-anchor="middle" dominant-baseline="middle">端到端</text>
<text class="ts" x="380" y="56" text-anchor="middle" dominant-baseline="middle">真实环境，几条</text>
<rect class="b3" x="190" y="82" width="380" height="58" rx="8"/>
<text class="tb" x="380" y="101" text-anchor="middle" dominant-baseline="middle">集成测试</text>
<text class="ts" x="380" y="122" text-anchor="middle" dominant-baseline="middle">真实数据库或接口，几十条</text>
<rect class="b2" x="110" y="148" width="540" height="58" rx="8"/>
<text class="tb" x="380" y="167" text-anchor="middle" dominant-baseline="middle">单元测试</text>
<text class="ts" x="380" y="188" text-anchor="middle" dominant-baseline="middle">纯函数、假数据源，几百条</text>
<text class="ts" x="54" y="45" text-anchor="middle" dominant-baseline="middle">慢、易碎</text>
<text class="ts" x="54" y="177" text-anchor="middle" dominant-baseline="middle">快、稳定</text>
<line class="l" x1="54" y1="160" x2="54" y2="62" marker-end="url(#arr)"/>
</svg>
<figcaption>图 2：越往下越多、越快；上面几层只验证「接得上」</figcaption>
</figure>

- **覆盖率是下限，不是目标**。没覆盖到的一定没测，覆盖到的不一定测对了：没有断言的测试也能刷满覆盖率。
- **优先测会算错钱、会丢数据的逻辑**，其次是曾经出过错的地方。每修一个 bug，先写一条能复现它的测试。
- **替身越多，测试越不可信**。`Mock()` 默认接受任何调用，被替换的方法改名了测试照样通过。加上 `create_autospec(真实对象)`，签名对不上就会报错。
- **数据库逻辑用真的数据库测**。SQLite 和 PostgreSQL 的语法、锁行为不同，SQL 复杂时用 Testcontainers 启动真实的数据库。

测异步函数要装 `pytest-asyncio`，或者直接在普通测试里调用 `asyncio.run(...)`。测 FastAPI 接口见 [FastAPI](#/app/fastapi)。

## 常见坑

- **测试之间有依赖**：前一个插的数据后一个要用，换个顺序就失败。每个测试自己准备数据。
- **断言浮点数相等**：用 `pytest.approx(0.3)`，它允许很小的误差。
- **测试里真的 `sleep`**：把等待函数作为参数传入，几百条测试才能几秒跑完。
- **一个测试里断言十件事**：第一个失败后，后面的都不知道对不对。
- **在 `test_` 函数里写 `return a == b`**：没有断言，永远通过。

## 自测题

> [!QUESTION] fixture 里 `yield` 之后的代码，测试失败时还执行吗？
> 执行。pytest 会在测试结束后恢复生成器完成清理，和测试结果无关。但如果 `yield` 之前就抛了异常，后面的清理不会执行。

> [!QUESTION] 为什么在 `tariff.bill` 上打补丁对 `service` 没有效果？
> `service` 里写的是 `from tariff import bill`，导入时已经把函数绑到 `service.bill`。之后替换 `tariff` 模块里的名字，不影响 `service` 自己的名字。

> [!QUESTION] 把 `parametrize` 换成 `for` 循环有什么损失？
> 第一组失败后循环中断，看不到其他组的结果；报告里也只有一条测试，不能单独重跑某一组。

> [!QUESTION] 本页的峰谷函数，最少要测哪几个小时？
> 每个边界的两侧：7 和 8、21 和 22，再加上合法范围的两端 0 和 23，以及越界的 -1 和 24。中间值再多也抓不到 `<` 写成 `<=` 的错误。

> [!QUESTION] 覆盖率 100% 能说明没有 bug 吗？
> 不能。它只说明每行都执行过。断言可能缺失，边界值可能没测，多个条件的组合也可能没覆盖。更有用的问题是：改错一个比较符号，有没有测试会失败？
