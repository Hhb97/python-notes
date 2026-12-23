---
level: 基础
tags: [str, bytes, UTF-8, f-string, 正则]
summary: 分清 str 和 bytes，在边界上做编码转换；掌握 f-string 格式化和正则的常用写法，会拆一帧 Modbus 报文。
---

# 字符串、字节与编码

> [!ABSTRACT] 一句话版本
> - `str` 是 Unicode 字符序列，`bytes` 是 0～255 的整数序列，两者**不能混用**，要显式转换。
> - 读进来先解码，写出去再编码，中间只用 `str`；打开文件永远写明 `encoding`。
> - 拼很多段字符串用 `"".join()`，格式化用 f-string。

## 一、str 和 bytes

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 1：字符串「电a」编码成 UTF-8 与 GBK 字节，再用错误的编码解码得到乱码">
<rect class="b1" x="20" y="70" width="130" height="60" rx="8"/>
<text class="tb" x="85" y="90" text-anchor="middle" dominant-baseline="middle">"电a"</text>
<text class="ts" x="85" y="111" text-anchor="middle" dominant-baseline="middle">str：2 个字符</text>
<text class="tb" x="290" y="28" text-anchor="middle" dominant-baseline="middle">UTF-8</text>
<rect class="b2" x="220" y="42" width="40" height="32"/>
<text class="tm" x="240" y="58" text-anchor="middle" dominant-baseline="middle">e7</text>
<rect class="b2" x="260" y="42" width="40" height="32"/>
<text class="tm" x="280" y="58" text-anchor="middle" dominant-baseline="middle">94</text>
<rect class="b2" x="300" y="42" width="40" height="32"/>
<text class="tm" x="320" y="58" text-anchor="middle" dominant-baseline="middle">b5</text>
<rect class="b3" x="340" y="42" width="40" height="32"/>
<text class="tm" x="360" y="58" text-anchor="middle" dominant-baseline="middle">61</text>
<text class="tb" x="290" y="122" text-anchor="middle" dominant-baseline="middle">GBK</text>
<rect class="b2" x="230" y="136" width="40" height="32"/>
<text class="tm" x="250" y="152" text-anchor="middle" dominant-baseline="middle">b5</text>
<rect class="b2" x="270" y="136" width="40" height="32"/>
<text class="tm" x="290" y="152" text-anchor="middle" dominant-baseline="middle">e7</text>
<rect class="b3" x="310" y="136" width="40" height="32"/>
<text class="tm" x="330" y="152" text-anchor="middle" dominant-baseline="middle">61</text>
<line class="l" x1="150" y1="90" x2="220" y2="58" marker-end="url(#arr)"/>
<line class="l" x1="150" y1="110" x2="230" y2="152" marker-end="url(#arr)"/>
<rect class="b2" x="480" y="40" width="260" height="36" rx="6"/>
<text class="t" x="610" y="58" text-anchor="middle" dominant-baseline="middle">按 UTF-8 解码 → 电a</text>
<rect class="b4" x="480" y="134" width="260" height="36" rx="6"/>
<text class="ts" x="610" y="152" text-anchor="middle" dominant-baseline="middle">按 UTF-8 解码 → UnicodeDecodeError</text>
<line class="l" x1="380" y1="58" x2="480" y2="58" marker-end="url(#arr)"/>
<line class="l" x1="350" y1="152" x2="480" y2="152" marker-end="url(#arr)"/>
</svg>
<figcaption>图 1：同一个字在不同编码下字节不同，用错编码解码要么报错，要么乱码</figcaption>
</figure>

```pycon
>>> s = "电a"
>>> len(s), s.encode("utf-8"), s.encode("gbk")
(2, b'\xe7\x94\xb5a', b'\xb5\xe7a')
>>> b"\xb5\xe7a".decode("utf-8")
Traceback (most recent call last):
  ...
UnicodeDecodeError: 'utf-8' codec can't decode byte 0xb5 in position 0: invalid start byte
>>> "电压" + b"220"
Traceback (most recent call last):
  ...
TypeError: can only concatenate str (not "bytes") to str
```

和 Java 的差别：Java 的 `String.length()` 数的是 UTF-16 单元，一个表情符号算 2；Python 的 `len` 数的是码点，算 1。

```pycon
>>> len("⚡"), len("😀")
(1, 1)
```

## 二、在边界上转换

<figure class="fig">
<svg viewBox="0 0 760 150" class="dg" role="img" aria-label="图 2：程序内部只用 str，在读入和写出的边界上做编码转换">
<rect class="b3" x="20" y="40" width="170" height="64" rx="8"/>
<text class="tb" x="105" y="62" text-anchor="middle" dominant-baseline="middle">外部：bytes</text>
<text class="ts" x="105" y="83" text-anchor="middle" dominant-baseline="middle">文件、网络、串口</text>
<rect class="b1" x="295" y="40" width="170" height="64" rx="8"/>
<text class="tb" x="380" y="62" text-anchor="middle" dominant-baseline="middle">程序内部：str</text>
<text class="ts" x="380" y="83" text-anchor="middle" dominant-baseline="middle">只在这里处理文本</text>
<rect class="b3" x="570" y="40" width="170" height="64" rx="8"/>
<text class="tb" x="655" y="62" text-anchor="middle" dominant-baseline="middle">外部：bytes</text>
<text class="ts" x="655" y="83" text-anchor="middle" dominant-baseline="middle">写文件、发报文</text>
<line class="l" x1="190" y1="72" x2="295" y2="72" marker-end="url(#arr)"/>
<line class="l" x1="465" y1="72" x2="570" y2="72" marker-end="url(#arr)"/>
<text class="tm" x="242" y="56" text-anchor="middle" dominant-baseline="middle">decode</text>
<text class="tm" x="517" y="56" text-anchor="middle" dominant-baseline="middle">encode</text>
<text class="ts" x="380" y="130" text-anchor="middle" dominant-baseline="middle">编码名称只出现在两条箭头上</text>
</svg>
<figcaption>图 2：把编码问题挡在边界上，业务代码里不出现 bytes</figcaption>
</figure>

```python
from pathlib import Path

p = Path("meter.csv")
p.write_text("编号,电压\nM1,231.4\n", encoding="utf-8")

with open(p, encoding="utf-8") as f:     # 永远写明 encoding
    print(f.readline().strip())

print(p.read_bytes()[:3])                # 看原始字节，排查乱码的第一步
```

```output
编号,电压
b'\xe7\xbc\x96'
```

不写 `encoding` 时，用的是系统默认编码：Linux 多半是 UTF-8，中文 Windows 是 GBK。**本机好好的、上线就乱码**，或者反过来，大多是这个原因。Python 3.15 起默认改为 UTF-8（PEP 686），但线上多半还有旧版本，自己写明最稳妥。

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `UnicodeDecodeError: 'gbk' codec…` | Windows 上用默认编码读 UTF-8 文件 | 加 `encoding="utf-8"` |
| 第一列名变成 `\ufeff编号` | 文件带 BOM（Excel 另存的 CSV） | 用 `encoding="utf-8-sig"` 读 |
| 用 Excel 打开 CSV 中文乱码 | Excel 按本地编码猜 | 用 `encoding="utf-8-sig"` 写 |
| 个别坏字节，只想先看内容 | 数据损坏 | `errors="replace"`，坏字节显示为 `�`，不要用于入库 |

## 三、f-string 格式化

```pycon
>>> name, v, n = "M1", 231.4567, 1234567
>>> f"{name}: {v:.2f} V"
'M1: 231.46 V'
>>> f"{n:,} | {0.1234:.1%} | {42:08d} | {255:#04x}"
'1,234,567 | 12.3% | 00000042 | 0xff'
>>> f"[{name:<6}] [{name:>6}] [{name:^6}]"     # 左、右、居中对齐
'[M1    ] [    M1] [  M1  ]'
>>> f"{v=:.1f}"                                # 调试用：连变量名一起打印
'v=231.5'
>>> from datetime import datetime
>>> f"{datetime(2026, 12, 1, 9, 5):%Y-%m-%d %H:%M}"
'2026-12-01 09:05'
```

冒号后面是格式说明：`[填充][对齐][宽度][,][.精度][类型]`。

> [!CAUTION] 不要用 f-string 拼 SQL 或命令行
> `f"SELECT * FROM meter WHERE id = '{mid}'"` 会造成 SQL 注入。用参数占位：`cur.execute("SELECT * FROM meter WHERE id = ?", (mid,))`，示例见[标准库精选](#/eng/stdlib)。

## 四、常用方法与正则

```pycon
>>> " M1, 12.5 ,, \n".strip().split(",")
['M1', ' 12.5 ', '', '']
>>> [x.strip() for x in " M1, 12.5 ,, \n".split(",") if x.strip()]
['M1', '12.5']
>>> "a  b \t c".split()              # 不给参数：按任意空白切，自动去掉空段
['a', 'b', 'c']
>>> "meter_01.csv".removesuffix(".csv")
'meter_01'
>>> "key=a=b".partition("=")         # 只切第一处，固定返回三段
('key', '=', 'a=b')
```

> [!WARNING] `strip` 的参数是字符集合，不是后缀
> `"data.csv".rstrip(".csv")` 会把末尾所有属于 `.`、`c`、`s`、`v` 的字符都删掉。对 `"docs.csv"` 结果是 `"do"`。去后缀用 `removesuffix`。

正则表达式写成**原始字符串** `r"…"`，反斜杠才不会被提前转义。给分组起名字，读起来清楚得多：

```python
import re

LINE = re.compile(r"(?P<meter>M\d+)\s+(?P<name>\w+)=(?P<value>-?\d+(?:\.\d+)?)")

for m in LINE.finditer("M1 voltage=231.4 M2 temp=-3 M3 bad=x"):
    print(m["meter"], m["name"], float(m["value"]))
```

```output
M1 voltage 231.4
M2 temp -3.0
```

`M3 bad=x` 不满足数字格式，被直接跳过。`(?:…)` 表示只分组不捕获。

## 例子：拆一帧 Modbus RTU 响应

设备返回 9 个字节：`01 03 04 09 0A 00 32 58 78`。含义是 1 号从站、功能码 03、后面 4 个数据字节（两个寄存器），最后两个字节是 CRC。

```python
import struct

def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc

body = bytes.fromhex("01 03 04 09 0A 00 32")
frame = body + struct.pack("<H", crc16(body))        # CRC 低字节在前
print(frame.hex(" "))

slave, func, size = frame[0], frame[1], frame[2]     # 取单个下标得到 int
volt, amp = struct.unpack(">HH", frame[3:3 + size])  # 大端、两个无符号 16 位
assert crc16(frame[:-2]) == struct.unpack("<H", frame[-2:])[0]
print(slave, func, size, volt / 10, amp / 10)
```

```output
01 03 04 09 0a 00 32 58 78
1 3 4 231.4 5.0
```

| 字节 | 十六进制 | 解释 |
| --- | --- | --- |
| 0 | `01` | 从站地址 1 |
| 1 | `03` | 读保持寄存器 |
| 2 | `04` | 后面有 4 个数据字节 |
| 3～4 | `09 0A` | 9 × 256 + 10 = 2314，除以 10 得 231.4 V |
| 5～6 | `00 32` | 50，除以 10 得 5.0 A |
| 7～8 | 见输出 | CRC16，**低字节在前**，和数据的大端相反 |

`struct` 格式串里 `>` 是大端、`<` 是小端，`H` 是无符号 16 位，`h` 是有符号，`f` 是 32 位浮点。

## 深化：循环里 `+=` 拼字符串

字符串不可变，`s += x` 理论上每次都要新建并复制前面的全部内容，n 段拼接是 O(n²)。CPython 有个优化：如果 `s` 只有一个引用，会尝试原地扩展，所以有时看不出慢。但这个优化不属于语言规范，把字符串存在对象属性里（`self.buf += x`）就用不上。

稳妥写法是先收集再合并，一次算好总长度，只复制一遍：

```pycon
>>> parts = [f"{i}:{i * i}" for i in range(4)]
>>> ",".join(parts)
'0:0,1:1,2:4,3:9'
>>> ",".join([1, 2])                 # 元素必须是字符串
Traceback (most recent call last):
  ...
TypeError: sequence item 0: expected str instance, int found
```

这相当于 Java 里用 `StringBuilder`。处理二进制流时，可变的对应物是 `bytearray`。

## 常见坑

- **`open(path)` 不写编码**：Windows 与 Linux 行为不同。可以用 `python -X warn_default_encoding` 运行，让它提示每一处遗漏。
- **`str(b"abc")` 想得到 `abc`**：得到的是 `"b'abc'"` 这 6 个字符，要用 `.decode()`。
- **`bytes[0]` 和 `bytes[0:1]` 搞混**：前者是整数，后者是长度为 1 的 `bytes`。
- **正则忘了写 `r` 前缀**：`"\bword"` 里的 `\b` 是退格符，不是单词边界。
- **用正则解析 JSON、HTML 或带引号的 CSV**：用 `json`、`csv` 等现成的解析器。

## 自测题

> [!QUESTION] `len("电压")` 和 `len("电压".encode("utf-8"))` 各是多少？
> 2 和 6。`str` 按字符数算；常用汉字在 UTF-8 里占 3 个字节。数据库字段如果按字节限长，要用后者判断。

> [!QUESTION] CSV 读进来第一列名是 `\ufeff编号`，怎么处理？
> 文件开头有 UTF-8 BOM。读取时用 `encoding="utf-8-sig"`，它会自动去掉 BOM，没有 BOM 也能正常读。

> [!QUESTION] `struct.unpack(">HH", …)` 换成 `"<HH"`，电压会变成多少？
> 字节 `09 0A` 按小端解释是 0x0A09 = 2569，除以 10 得 256.9 V。这个数看着还算合理，所以字节序错误不一定能一眼发现，要用已知值核对。

> [!QUESTION] `"docs.csv".rstrip(".csv")` 为什么得到 `"do"`？
> 参数被当作字符集合 `{'.', 'c', 's', 'v'}`，从右往左只要字符在集合里就删，一直删到 `o` 才停。去后缀应该用 `removesuffix(".csv")`。

> [!QUESTION] 为什么推荐 `"".join(parts)` 而不是循环 `+=`？
> `join` 先算总长度，只分配一次、复制一遍，是 O(n)。`+=` 每次都可能重新分配并复制，最坏 O(n²)；CPython 的原地优化有前提条件，不能依赖。
