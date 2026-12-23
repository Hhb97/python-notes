---
level: 基础
tags: [pathlib, datetime, collections, sqlite3, 标准库]
summary: 日常脚本八成的需求标准库就能解决：路径、时间、窗口、CSV 与 JSON、SQLite、子进程，每样给一个能用的写法。
---

# 标准库精选：不装包就能用的

> [!ABSTRACT] 一句话版本
> - 路径用 `pathlib`，时间用带时区的 `datetime`，不要用字符串拼。
> - `deque`、`Counter`、`heapq`、`bisect` 能省掉大半手写的数据结构。
> - 小数据量的存储和查询，`sqlite3` 就够了，一个文件、不用装服务。

## 一、按需求查

| 想做什么 | 用什么 | Java 里相近的 |
| --- | --- | --- |
| 拼路径、遍历目录 | `pathlib.Path` | `java.nio.file.Path` |
| 时间与时区 | `datetime`、`zoneinfo` | `java.time` |
| 计数、分组、滑动窗口 | `collections` | Guava、Stream 收集器 |
| 只取前几名、有序插入 | `heapq`、`bisect` | `PriorityQueue`、`Collections.binarySearch` |
| 精确小数 | `decimal.Decimal` | `BigDecimal` |
| 读写 CSV、JSON、TOML | `csv`、`json`、`tomllib` | Jackson、OpenCSV |
| 嵌入式数据库 | `sqlite3` | H2 |
| 命令行参数 | `argparse` | picocli |
| 调外部程序 | `subprocess` | `ProcessBuilder` |
| 安全随机数 | `secrets` | `SecureRandom` |

## 二、路径

```python
from pathlib import Path

root = Path("data") / "2026" / "12"            # 用 / 拼接，自动适配系统
root.mkdir(parents=True, exist_ok=True)
for name in ("M1.csv", "M2.csv", "note.txt"):
    (root / name).write_text("ts,kwh\n1,2.5\n", encoding="utf-8")

print(sorted(p.stem for p in Path("data").rglob("*.csv")))
p = root / "M1.csv"
print(p.name, p.suffix, p.parent.name, p.with_suffix(".bak").name)
```

```output
['M1', 'M2']
M1.csv .csv 12 M1.bak
```

写重要文件时先写临时文件再改名，读的人就不会看到写了一半的内容：

```python
def atomic_write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)                          # 同一分区内改名是原子操作

atomic_write(root / "state.json", '{"last": 5}')
print((root / "state.json").read_text(encoding="utf-8"), list(root.glob("*.tmp")))
```

```output
{"last": 5} []
```

## 三、时间：永远带时区

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 1：带时区的时间与不带时区的时间在换算时的差别">
<rect class="b1" x="20" y="30" width="200" height="54" rx="8"/>
<text class="tb" x="120" y="47" text-anchor="middle" dominant-baseline="middle">10:00 +08:00</text>
<text class="ts" x="120" y="68" text-anchor="middle" dominant-baseline="middle">北京，带时区</text>
<rect class="b2" x="280" y="30" width="200" height="54" rx="8"/>
<text class="tb" x="380" y="47" text-anchor="middle" dominant-baseline="middle">02:00 UTC</text>
<text class="ts" x="380" y="68" text-anchor="middle" dominant-baseline="middle">同一时刻，入库存这个</text>
<rect class="b1" x="540" y="30" width="200" height="54" rx="8"/>
<text class="tb" x="640" y="47" text-anchor="middle" dominant-baseline="middle">21:00 -05:00</text>
<text class="ts" x="640" y="68" text-anchor="middle" dominant-baseline="middle">纽约，前一天</text>
<line class="l" x1="220" y1="57" x2="280" y2="57" marker-end="url(#arr)"/>
<line class="l" x1="480" y1="57" x2="540" y2="57" marker-end="url(#arr)"/>
<rect class="b4" x="20" y="116" width="200" height="54" rx="8"/>
<text class="tb" x="120" y="133" text-anchor="middle" dominant-baseline="middle">10:00</text>
<text class="ts" x="120" y="154" text-anchor="middle" dominant-baseline="middle">没有时区信息</text>
<rect class="nf" x="280" y="120" width="460" height="46" rx="8"/>
<text class="ta" x="510" y="143" text-anchor="middle" dominant-baseline="middle">到底是哪里的 10 点？换台服务器，答案就变了</text>
<line class="ld" x1="220" y1="143" x2="280" y2="143" marker-end="url(#arr)"/>
</svg>
<figcaption>图 1：带时区的时间在哪里换算都是同一时刻</figcaption>
</figure>

```python
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

bj = datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
utc = bj.astimezone(timezone.utc)
print(utc.isoformat(), "|", bj.astimezone(ZoneInfo("America/New_York")).isoformat())
print(bj == utc, utc + timedelta(minutes=15))

naive = datetime(2026, 12, 1, 10, 0)           # 没有时区
try:
    print(naive < bj)
except TypeError as e:
    print(e)
```

```output
2026-12-01T02:00:00+00:00 | 2026-11-30T21:00:00-05:00
True 2026-12-01 02:15:00+00:00
can't compare offset-naive and offset-aware datetimes
```

规则：**入口处转成 UTC，存储和计算都用 UTC，只在展示时转成当地时间**。取当前时间写 `datetime.now(timezone.utc)`；`datetime.utcnow()` 返回的是不带时区的时间，3.12 起已弃用。

Windows 没有系统时区数据库，`ZoneInfo` 报找不到时区时，装一个 `tzdata` 包。

测量耗时用 `time.perf_counter()`，不要用两次 `datetime.now()` 相减，系统校时会让结果出错甚至变成负数。

## 四、容器与查找

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 2：deque(maxlen=3) 滑动窗口在读入 5 个读数时的变化">
<text class="ts" x="82" y="24" text-anchor="middle" dominant-baseline="middle">读入 10</text>
<rect class="b3" x="20" y="44" width="42" height="34"/>
<text class="tb" x="41" y="61" text-anchor="middle" dominant-baseline="middle">10</text>
<rect class="b" x="62" y="44" width="42" height="34"/>
<rect class="b" x="104" y="44" width="42" height="34"/>
<text class="t" x="82" y="104" text-anchor="middle" dominant-baseline="middle">均值 10.0</text>
<text class="ts" x="228" y="24" text-anchor="middle" dominant-baseline="middle">读入 20</text>
<rect class="b2" x="166" y="44" width="42" height="34"/>
<text class="tb" x="187" y="61" text-anchor="middle" dominant-baseline="middle">10</text>
<rect class="b3" x="208" y="44" width="42" height="34"/>
<text class="tb" x="229" y="61" text-anchor="middle" dominant-baseline="middle">20</text>
<rect class="b" x="250" y="44" width="42" height="34"/>
<text class="t" x="228" y="104" text-anchor="middle" dominant-baseline="middle">均值 15.0</text>
<text class="ts" x="374" y="24" text-anchor="middle" dominant-baseline="middle">读入 30</text>
<rect class="b2" x="312" y="44" width="42" height="34"/>
<text class="tb" x="333" y="61" text-anchor="middle" dominant-baseline="middle">10</text>
<rect class="b2" x="354" y="44" width="42" height="34"/>
<text class="tb" x="375" y="61" text-anchor="middle" dominant-baseline="middle">20</text>
<rect class="b3" x="396" y="44" width="42" height="34"/>
<text class="tb" x="417" y="61" text-anchor="middle" dominant-baseline="middle">30</text>
<text class="t" x="374" y="104" text-anchor="middle" dominant-baseline="middle">均值 20.0</text>
<text class="ts" x="520" y="24" text-anchor="middle" dominant-baseline="middle">读入 40</text>
<rect class="b2" x="458" y="44" width="42" height="34"/>
<text class="tb" x="479" y="61" text-anchor="middle" dominant-baseline="middle">20</text>
<rect class="b2" x="500" y="44" width="42" height="34"/>
<text class="tb" x="521" y="61" text-anchor="middle" dominant-baseline="middle">30</text>
<rect class="b3" x="542" y="44" width="42" height="34"/>
<text class="tb" x="563" y="61" text-anchor="middle" dominant-baseline="middle">40</text>
<text class="t" x="520" y="104" text-anchor="middle" dominant-baseline="middle">均值 30.0</text>
<text class="ts" x="666" y="24" text-anchor="middle" dominant-baseline="middle">读入 80</text>
<rect class="b2" x="604" y="44" width="42" height="34"/>
<text class="tb" x="625" y="61" text-anchor="middle" dominant-baseline="middle">30</text>
<rect class="b2" x="646" y="44" width="42" height="34"/>
<text class="tb" x="667" y="61" text-anchor="middle" dominant-baseline="middle">40</text>
<rect class="b3" x="688" y="44" width="42" height="34"/>
<text class="tb" x="709" y="61" text-anchor="middle" dominant-baseline="middle">80</text>
<text class="t" x="666" y="104" text-anchor="middle" dominant-baseline="middle">均值 50.0</text>
<text class="ta" x="380" y="150" text-anchor="middle" dominant-baseline="middle">满 3 个后，再 append 会自动从左边丢掉最旧的</text>
</svg>
<figcaption>图 2：固定长度的窗口，移动平均只要几行</figcaption>
</figure>

```python
from collections import deque

window, out = deque(maxlen=3), []
for v in (10, 20, 30, 40, 80):
    window.append(v)
    out.append(round(sum(window) / len(window), 1))
print(out)
```

```output
[10.0, 15.0, 20.0, 30.0, 50.0]
```

`bisect` 在有序列表里做二分查找，用来查阶梯电价的档位很合适：

```pycon
>>> from bisect import bisect_left
>>> limits = [180, 280]                    # 一档到 180，二档到 280，以上是三档
>>> rates = [0.52, 0.57, 0.82]
>>> [rates[bisect_left(limits, kwh)] for kwh in (100, 180, 181, 300)]
[0.52, 0.52, 0.57, 0.82]
>>> import heapq
>>> heapq.nlargest(2, {"M1": 20, "M2": 35, "M3": 28}.items(), key=lambda kv: kv[1])
[('M2', 35), ('M3', 28)]
```

边界值 180 落在一档。要让它落到二档，就换成 `bisect_right`。

金额用 `Decimal`，并且**从字符串创建**：

```pycon
>>> 0.1 + 0.2, round(2.675, 2)
(0.30000000000000004, 2.67)
>>> from decimal import Decimal, ROUND_HALF_UP
>>> (Decimal("2.675")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
Decimal('2.68')
>>> Decimal(0.1) == Decimal("0.1")         # 从 float 创建，误差已经带进来了
False
```

## 五、CSV、JSON 与 SQLite

```python
import csv, json, sqlite3
from contextlib import closing

Path("r.csv").write_text('meter,kwh,note\nM1,12.5,"一楼,东侧"\nM2,30,\nM1,7.5,\n', encoding="utf-8")

with open("r.csv", encoding="utf-8", newline="") as f:      # newline="" 是 csv 模块的要求
    rows = [(r["meter"], float(r["kwh"])) for r in csv.DictReader(f)]

with closing(sqlite3.connect("meter.db")) as db:            # closing 负责关闭连接
    with db:                                                # 这个 with 负责提交或回滚
        db.execute("CREATE TABLE reading (meter TEXT, kwh REAL)")
        db.executemany("INSERT INTO reading VALUES (?, ?)", rows)
    top = db.execute(
        "SELECT meter, SUM(kwh) FROM reading WHERE kwh > ? GROUP BY meter ORDER BY 2 DESC", (0,)
    ).fetchall()

print(json.dumps(dict(top), ensure_ascii=False))
```

```output
{"M2": 30.0, "M1": 20.0}
```

三个容易错的地方：带引号的字段里有逗号，手写 `split(",")` 会切错；`with db` 只管事务，**不会关闭连接**；`json.dumps` 默认把中文转成 `\uXXXX`，要加 `ensure_ascii=False`。

## 例子：调用外部命令

```python
import subprocess, sys

def run(cmd, timeout=10):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=timeout)
    if r.returncode:
        raise RuntimeError(f"退出码 {r.returncode}：{r.stderr.strip()}")
    return r.stdout.strip()

print(run([sys.executable, "-c", "print('ok')"]))
try:
    run([sys.executable, "-c", "import sys; sys.exit('磁盘已满')"])
except RuntimeError as e:
    print(e)
```

```output
ok
退出码 1：磁盘已满
```

| 参数 | 不写会怎样 |
| --- | --- |
| 命令用列表，不用字符串 | 用字符串加 `shell=True`，文件名里带 `; rm -rf` 就会被执行 |
| 检查 `returncode`（或 `check=True`） | 失败了程序照样往下走 |
| `timeout` | 对方卡住，自己也永远卡住 |
| `encoding` | Windows 上默认按本地编码解码，中文乱码或报错 |

## 深化：round 为什么把 2.675 变成 2.67

有两个原因叠在一起。第一，2.675 不能用二进制精确表示，实际存的比它小一点：

```pycon
>>> Decimal(2.675)
Decimal('2.67499999999999982236431605997495353221893310546875')
>>> [round(x) for x in (0.5, 1.5, 2.5, 3.5)]
[0, 2, 2, 4]
```

第二，`round` 遇到正好一半时取**偶数**（银行家舍入），所以 2.5 得到 2。这种规则能让大量数据的舍入误差互相抵消，但和财务要求的四舍五入不同。涉及结算金额时，用 `Decimal` 并写明 `ROUND_HALF_UP`；Java 里的 `BigDecimal` 也是同样的讲究。

## 常见坑

- **用 `random` 生成令牌、密码**：它可以预测，安全用途必须用 `secrets.token_urlsafe()`。
- **`pickle.loads` 读外部数据**：会执行任意代码，只能读自己写的可信数据。
- **`json` 的键变成字符串**：`{1: "a"}` 存进去再读出来，键是 `"1"`。
- **`datetime.now()` 存库**：换一台时区不同的服务器，数据就错位 8 小时。
- **`shutil.rmtree` 的路径来自变量**：变量为空时可能删到上级目录，删之前先校验路径。

## 自测题

> [!QUESTION] 存库的时间为什么推荐用 UTC？
> UTC 没有夏令时，不会出现重复或缺失的一小时，不同地区的数据可以直接比较和相减。显示给用户时再按对方时区转换。

> [!QUESTION] `with sqlite3.connect(...) as db:` 退出后连接关闭了吗？
> 没有。它只负责成功时提交、出错时回滚。要关闭连接，用 `contextlib.closing` 包住，或者显式调用 `db.close()`。

> [!QUESTION] `bisect_left(limits, 180)` 和 `bisect_right(limits, 180)` 在 `[180, 280]` 上各返回什么？
> 0 和 1。前者返回相等元素的左侧位置，180 度算第一档；后者返回右侧位置，算第二档。选哪个取决于「180 及以下」还是「180 以下」是一档。

> [!QUESTION] `Decimal(0.1)` 有什么问题？
> 0.1 这个浮点数本身已经有误差，转换时会把误差原样带过来。应该用字符串 `Decimal("0.1")`，从源头保持精确。

> [!QUESTION] 为什么命令要写成列表而不是一整个字符串？
> 列表形式直接把每个参数传给程序，不经过 shell 解释，空格和特殊字符都安全。字符串加 `shell=True` 时，参数里的 `;`、`&&` 会被当成新命令，造成命令注入。
