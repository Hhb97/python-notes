---
level: 进阶
tags: [pandas, 数据清洗, groupby, 时间序列]
summary: 用一份带重复、缺失、乱序和表底归零的电表数据，走一遍清洗、差分、重采样和分组汇总。
---

# pandas：电表数据清洗与聚合

> [!ABSTRACT] 一句话版本
> - `DataFrame` 是带索引的一组列，运算**按索引对齐**，不按位置。
> - 清洗顺序：看类型 → 去重 → 排序 → 处理缺失 → 再计算。跳过任何一步，后面都可能悄悄算错。
> - 分组用 `groupby`，按时间汇总用 `resample`，不写逐行循环。

## 一、先看清数据

```python
from io import StringIO
import pandas as pd

RAW = """meter,ts,total
M1,2026-12-01 00:00,100.0
M1,2026-12-01 01:00,102.0
M1,2026-12-01 01:00,102.0
M1,2026-12-01 03:00,107.5
M1,2026-12-01 02:00,105.0
M2,2026-12-01 00:00,980.0
M2,2026-12-01 01:00,999.0
M2,2026-12-01 02:00,6.0
M2,2026-12-01 03:00,--
"""
df = pd.read_csv(StringIO(RAW), parse_dates=["ts"], na_values=["--"])
print(df.dtypes.astype(str).to_dict())
print(len(df), "行；缺失", int(df["total"].isna().sum()), "；重复", int(df.duplicated().sum()))
```

```output
{'meter': 'object', 'ts': 'datetime64[ns]', 'total': 'float64'}
9 行；缺失 1 ；重复 1
```

拿到数据先看 `dtypes`。如果 `total` 是 `object`，说明里面混了不是数字的东西，这里是 `--`。不写 `na_values`，整列都会变成字符串，后面的减法直接报错。

这份数据里藏着四个问题：M1 的 01:00 重复、02:00 和 03:00 顺序颠倒；M2 的表底从 999 变成 6（**表换了或计数器归零**）、03:00 缺失。

## 二、选取数据

| 写法 | 按什么选 | 例子 |
| --- | --- | --- |
| `df["total"]` | 一列，得到 `Series` | |
| `df[["meter", "total"]]` | 多列，得到 `DataFrame` | |
| `df.loc[行标签, 列名]` | 标签，**两端都包含** | `df.loc[0:2, "total"]` 是 3 行 |
| `df.iloc[行号, 列号]` | 位置，左闭右开 | `df.iloc[0:2, 0]` 是 2 行 |
| `df[条件]` | 布尔条件 | `df[df["total"] > 100]` |

```pycon
>>> len(df.loc[0:2]), len(df.iloc[0:2])
(3, 2)
>>> df.loc[(df["meter"] == "M1") & (df["total"] > 104), "total"].tolist()
[107.5, 105.0]
```

修改满足条件的部分，一步写完：`df.loc[条件, "列"] = 值`。写成 `df[条件]["列"] = 值` 是先取出一份副本再改它，原表不变，会收到 `SettingWithCopyWarning`；pandas 3 起这种写法确定不会生效。

## 三、按索引对齐

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：按索引对齐：两个 Series 相加时按标签匹配，不按位置">
<text class="tb" x="105" y="26" text-anchor="middle" dominant-baseline="middle">a</text>
<rect class="b" x="40" y="44" width="60" height="34"/>
<text class="tm" x="70" y="61" text-anchor="middle" dominant-baseline="middle">M1</text>
<rect class="b1" x="100" y="44" width="70" height="34"/>
<text class="tb" x="135" y="61" text-anchor="middle" dominant-baseline="middle">10</text>
<rect class="b" x="40" y="78" width="60" height="34"/>
<text class="tm" x="70" y="95" text-anchor="middle" dominant-baseline="middle">M2</text>
<rect class="b1" x="100" y="78" width="70" height="34"/>
<text class="tb" x="135" y="95" text-anchor="middle" dominant-baseline="middle">20</text>
<rect class="b" x="40" y="112" width="60" height="34"/>
<text class="tm" x="70" y="129" text-anchor="middle" dominant-baseline="middle">M3</text>
<rect class="b1" x="100" y="112" width="70" height="34"/>
<text class="tb" x="135" y="129" text-anchor="middle" dominant-baseline="middle">30</text>
<text class="th" x="212" y="94" text-anchor="middle" dominant-baseline="middle">+</text>
<text class="tb" x="319" y="26" text-anchor="middle" dominant-baseline="middle">b</text>
<rect class="b" x="254" y="44" width="60" height="34"/>
<text class="tm" x="284" y="61" text-anchor="middle" dominant-baseline="middle">M2</text>
<rect class="b3" x="314" y="44" width="70" height="34"/>
<text class="tb" x="349" y="61" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b" x="254" y="78" width="60" height="34"/>
<text class="tm" x="284" y="95" text-anchor="middle" dominant-baseline="middle">M3</text>
<rect class="b3" x="314" y="78" width="70" height="34"/>
<text class="tb" x="349" y="95" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b" x="254" y="112" width="60" height="34"/>
<text class="tm" x="284" y="129" text-anchor="middle" dominant-baseline="middle">M4</text>
<rect class="b3" x="314" y="112" width="70" height="34"/>
<text class="tb" x="349" y="129" text-anchor="middle" dominant-baseline="middle">3</text>
<text class="th" x="426" y="94" text-anchor="middle" dominant-baseline="middle">=</text>
<text class="tb" x="535" y="26" text-anchor="middle" dominant-baseline="middle">a + b</text>
<rect class="b" x="470" y="44" width="60" height="34"/>
<text class="tm" x="500" y="61" text-anchor="middle" dominant-baseline="middle">M1</text>
<rect class="b2" x="530" y="44" width="70" height="34"/>
<text class="tb" x="565" y="61" text-anchor="middle" dominant-baseline="middle">NaN</text>
<rect class="b" x="470" y="78" width="60" height="34"/>
<text class="tm" x="500" y="95" text-anchor="middle" dominant-baseline="middle">M2</text>
<rect class="b2" x="530" y="78" width="70" height="34"/>
<text class="tb" x="565" y="95" text-anchor="middle" dominant-baseline="middle">21</text>
<rect class="b" x="470" y="112" width="60" height="34"/>
<text class="tm" x="500" y="129" text-anchor="middle" dominant-baseline="middle">M3</text>
<rect class="b2" x="530" y="112" width="70" height="34"/>
<text class="tb" x="565" y="129" text-anchor="middle" dominant-baseline="middle">32</text>
<rect class="b" x="470" y="146" width="60" height="34"/>
<text class="tm" x="500" y="163" text-anchor="middle" dominant-baseline="middle">M4</text>
<rect class="b2" x="530" y="146" width="70" height="34"/>
<text class="tb" x="565" y="163" text-anchor="middle" dominant-baseline="middle">NaN</text>
<text class="ts" x="616" y="62" dominant-baseline="middle">只有一边有</text>
<text class="ts" x="616" y="164" dominant-baseline="middle">只有一边有</text>
<text class="t" x="380" y="208" text-anchor="middle" dominant-baseline="middle">想把缺的当 0：a.add(b, fill_value=0)</text>
</svg>
<figcaption>图 1：标签相同的才相加，只有一边有的得到 NaN</figcaption>
</figure>

```pycon
>>> a = pd.Series([10, 20, 30], index=["M1", "M2", "M3"])
>>> b = pd.Series([1, 2, 3], index=["M2", "M3", "M4"])
>>> (a + b).to_dict()
{'M1': nan, 'M2': 21.0, 'M3': 32.0, 'M4': nan}
>>> a.add(b, fill_value=0).to_dict()
{'M1': 10.0, 'M2': 21.0, 'M3': 32.0, 'M4': 3.0}
```

结果里突然多出 `NaN`，先检查两边索引是否一致。过滤或排序后索引会不连续，需要按位置处理时先 `reset_index(drop=True)`。

## 四、groupby 与合并

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 2：groupby 的拆分、计算、合并三步">
<rect class="b1" x="20" y="40" width="60" height="34"/>
<text class="tm" x="50" y="57" text-anchor="middle" dominant-baseline="middle">M1</text>
<rect class="b1" x="80" y="40" width="50" height="34"/>
<text class="tb" x="105" y="57" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b3" x="20" y="74" width="60" height="34"/>
<text class="tm" x="50" y="91" text-anchor="middle" dominant-baseline="middle">M2</text>
<rect class="b3" x="80" y="74" width="50" height="34"/>
<text class="tb" x="105" y="91" text-anchor="middle" dominant-baseline="middle">5</text>
<rect class="b1" x="20" y="108" width="60" height="34"/>
<text class="tm" x="50" y="125" text-anchor="middle" dominant-baseline="middle">M1</text>
<rect class="b1" x="80" y="108" width="50" height="34"/>
<text class="tb" x="105" y="125" text-anchor="middle" dominant-baseline="middle">3</text>
<rect class="b3" x="20" y="142" width="60" height="34"/>
<text class="tm" x="50" y="159" text-anchor="middle" dominant-baseline="middle">M2</text>
<rect class="b3" x="80" y="142" width="50" height="34"/>
<text class="tb" x="105" y="159" text-anchor="middle" dominant-baseline="middle">7</text>
<rect class="b1" x="260" y="50" width="54" height="34"/>
<text class="tb" x="287" y="67" text-anchor="middle" dominant-baseline="middle">M1</text>
<rect class="b1" x="314" y="50" width="54" height="34"/>
<text class="tb" x="341" y="67" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b1" x="368" y="50" width="54" height="34"/>
<text class="tb" x="395" y="67" text-anchor="middle" dominant-baseline="middle">3</text>
<line class="l" x1="130" y1="108" x2="260" y2="67" marker-end="url(#arr)"/>
<line class="l" x1="422" y1="67" x2="520" y2="67" marker-end="url(#arr)"/>
<text class="tm" x="471" y="54" text-anchor="middle" dominant-baseline="middle">sum</text>
<rect class="b1" x="560" y="74" width="60" height="34"/>
<text class="tm" x="590" y="91" text-anchor="middle" dominant-baseline="middle">M1</text>
<rect class="b1" x="620" y="74" width="60" height="34"/>
<text class="tb" x="650" y="91" text-anchor="middle" dominant-baseline="middle">5</text>
<line class="l" x1="520" y1="67" x2="558" y2="91" marker-end="url(#arr)"/>
<rect class="b3" x="260" y="126" width="54" height="34"/>
<text class="tb" x="287" y="143" text-anchor="middle" dominant-baseline="middle">M2</text>
<rect class="b3" x="314" y="126" width="54" height="34"/>
<text class="tb" x="341" y="143" text-anchor="middle" dominant-baseline="middle">5</text>
<rect class="b3" x="368" y="126" width="54" height="34"/>
<text class="tb" x="395" y="143" text-anchor="middle" dominant-baseline="middle">7</text>
<line class="l" x1="130" y1="108" x2="260" y2="143" marker-end="url(#arr)"/>
<line class="l" x1="422" y1="143" x2="520" y2="143" marker-end="url(#arr)"/>
<text class="tm" x="471" y="130" text-anchor="middle" dominant-baseline="middle">sum</text>
<rect class="b3" x="560" y="108" width="60" height="34"/>
<text class="tm" x="590" y="125" text-anchor="middle" dominant-baseline="middle">M2</text>
<rect class="b3" x="620" y="108" width="60" height="34"/>
<text class="tb" x="650" y="125" text-anchor="middle" dominant-baseline="middle">12</text>
<line class="l" x1="520" y1="143" x2="558" y2="125" marker-end="url(#arr)"/>
<text class="ts" x="75" y="196" text-anchor="middle" dominant-baseline="middle">原表</text>
<text class="ts" x="341" y="196" text-anchor="middle" dominant-baseline="middle">拆分</text>
<text class="ts" x="620" y="196" text-anchor="middle" dominant-baseline="middle">合并</text>
</svg>
<figcaption>图 2：先按键拆开，每组各自计算，再拼回一张表</figcaption>
</figure>

```python
usage = pd.DataFrame({"meter": ["M1", "M2", "M1", "M2"], "kwh": [2, 5, 3, 7]})
info = pd.DataFrame({"meter": ["M1", "M2", "M3"], "site": ["东区", "西区", "东区"]})

stat = usage.groupby("meter", as_index=False).agg(total=("kwh", "sum"), peak=("kwh", "max"))
out = info.merge(stat, on="meter", how="left", validate="one_to_one")
print(out.to_string(index=False))

usage["ratio"] = usage["kwh"] / usage.groupby("meter")["kwh"].transform("sum")
print(usage["ratio"].round(2).tolist())
```

```output
meter site  total  peak
   M1   东区    5.0   3.0
   M2   西区   12.0   7.0
   M3   东区    NaN   NaN
[0.4, 0.42, 0.6, 0.58]
```

- `agg` 每组得到一行；`transform` 返回和原表**一样长**的结果，适合算占比。
- `merge` 相当于 SQL 的 `JOIN`。左连接后 M3 没有数据，整数列因此变成了浮点数，因为 `NaN` 是浮点。
- `validate` 会检查键是否唯一。右表有重复键时，行数会成倍增加，合计也跟着翻倍，这是合并最常见的错误。

## 例子：从表底读数算出每小时用电量

表底是累计值，用电量等于后一次减前一次。按顺序处理四个问题：

```python
clean = (
    df.dropna(subset=["total"])                          # ① 缺失行去掉，不当成 0
      .drop_duplicates(["meter", "ts"], keep="last")     # ② 同一时刻只留一条
      .sort_values(["meter", "ts"])                      # ③ 先排序，才能求差
      .reset_index(drop=True)
)
clean["kwh"] = clean.groupby("meter")["total"].diff()    # ④ 每块表内部求差

ROLLOVER = 1000                                          # 这种表满 1000 归零
neg = clean["kwh"] < 0
clean.loc[neg, "kwh"] += ROLLOVER

clean["hour"] = clean["ts"].dt.strftime("%H:%M")
print(clean[["meter", "hour", "total", "kwh"]].to_string(index=False))
print(clean.groupby("meter")["kwh"].sum().to_dict())
```

```output
meter  hour  total  kwh
   M1 00:00  100.0  NaN
   M1 01:00  102.0  2.0
   M1 02:00  105.0  3.0
   M1 03:00  107.5  2.5
   M2 00:00  980.0  NaN
   M2 01:00  999.0 19.0
   M2 02:00    6.0  7.0
{'M1': 7.5, 'M2': 26.0}
```

核对一下：M1 从 100 到 107.5，共 7.5，和各小时之和一致。M2 从 980 走到 1000 归零再到 6，共 26，也一致。

每一步跳过的后果：

| 跳过 | 会算成什么 |
| --- | --- |
| ① 把缺失填 0 | M2 的 03:00 变成 0 - 6 = -6，又被当作归零加上 1000，凭空多出 994 度 |
| ② 不去重 | 多一行 0 度，总量不变，但按条数算的平均值会偏低 |
| ③ 不排序 | M1 出现 107.5 - 102 = 5.5 和 105 - 107.5 = -2.5，负数被误判为归零 |
| ④ 不分组求差 | M2 的第一条变成 980 - 107.5 = 872.5 度 |

> [!CAUTION] 归零和换表要分清
> 只有确认表计的量程，才能加回满量程值。换表后的读数和旧表没有关系，必须从换表记录里取旧表止码和新表起码，不能靠 `+1000` 猜。

## 深化：重采样与缺失时段

按时间汇总用 `resample`，它要求时间列是索引。一个重要细节是：**没有数据的时段，求和会得到 0，求均值会得到 NaN**：

```python
s = pd.Series([1.0, 2.0, 4.0], index=pd.to_datetime(["2026-12-01 00:10", "2026-12-01 00:40", "2026-12-01 02:20"]))
h = s.resample("1h")
print(pd.DataFrame({"sum": h.sum(), "sum_min1": h.sum(min_count=1), "count": h.count()}).to_string())
```

```output
                     sum  sum_min1  count
2026-12-01 00:00:00  3.0       3.0      2
2026-12-01 01:00:00  0.0       NaN      0
2026-12-01 02:00:00  4.0       4.0      1
```

01:00 那一小时是「没采到数据」，不是「用了 0 度」。报表上两者必须区分，写 `min_count=1`，或者同时输出采集条数。

大文件处理的几个办法：只读需要的列（`usecols`）；重复很多的字符串列转成 `category`；用 `chunksize` 分块读再合并；存成 Parquet 代替 CSV，更小、更快，还保留类型。数据比内存大很多时，换用 DuckDB 或 Polars。

## 常见坑

- **`apply(axis=1)` 当默认写法**：比整列运算慢上千倍，见[性能](#/eng/performance)。
- **`inplace=True`**：不会更快，还不能链式调用，不推荐。
- **`df["a"] == None` 找缺失**：永远是假，用 `isna()`。
- **CSV 里的编号丢了前导 0**：`001` 被读成 1，写 `dtype={"meter": str}`。
- **`groupby` 默认丢掉键为空的行**：合计对不上时，加 `dropna=False` 看看。

## 自测题

> [!QUESTION] `df.loc[0:2]` 和 `df.iloc[0:2]` 各返回几行？
> 默认索引下分别是 3 行和 2 行。`loc` 按标签取，两端都包含；`iloc` 按位置取，左闭右开。

> [!QUESTION] 例子里如果不先排序就求差，M1 会出现什么？
> 出现 -2.5，被误判为表底归零再加 1000，变成 997.5 度。差分类运算的前提是组内按时间有序。

> [!QUESTION] `agg` 和 `transform` 的区别是什么？
> `agg` 把每组压缩成一行；`transform` 把组内的结果填回每一行，长度和原表相同，适合算占比、做组内标准化。

> [!QUESTION] `merge` 之后总电量翻了一倍，最可能是什么原因？
> 连接键在另一张表里有重复，一行匹配到多行。用 `validate="many_to_one"` 让它直接报错，或者合并前检查 `duplicated()`。

> [!QUESTION] 按小时 `resample().sum()` 得到 0，能说明这一小时没用电吗？
> 不能。没有任何记录的时段，求和默认也是 0。用 `sum(min_count=1)` 让空时段显示为 `NaN`，或结合 `count()` 判断。
