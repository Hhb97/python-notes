---
level: 基础
tags: [venv, uv, pip, 依赖锁定]
summary: 弄清解释器、虚拟环境和包管理工具各管什么，用 uv 建一个别人能原样复现的项目环境。
---

# 环境与依赖：解释器、虚拟环境与 uv

> [!ABSTRACT] 一句话版本
> - 一个项目一个虚拟环境，它就是一个放着 `python` 和依赖包的目录，删了重建不心疼。
> - `pyproject.toml` 写「能接受的范围」，锁文件写「实际用的版本」，两个都提交。
> - 遇到「明明装了却导入不了」，先看 `sys.executable`，九成是装到了另一个解释器里。

## 一、为什么 Java 没有这个问题

Maven 把不同版本的 jar 都放在 `~/.m2`，每个项目启动时用自己的 classpath 挑选。Python 默认把包装进**解释器自己的目录**，同一个解释器里一个包只能有一个版本。项目 A 要 pandas 1.5，项目 B 要 2.2，装了后者，前者就坏了。

虚拟环境的办法很直接：给每个项目一份独立的安装目录。

<figure class="fig">
<svg viewBox="0 0 760 250" class="dg" role="img" aria-label="图 1：一台机器上两个项目各用各的虚拟环境，共享同一个基础解释器">
<rect class="b1" x="20" y="20" width="200" height="70" rx="8"/>
<text class="tb" x="120" y="44" text-anchor="middle" dominant-baseline="middle">基础解释器</text>
<text class="tm" x="120" y="66" text-anchor="middle" dominant-baseline="middle">Python 3.12.8</text>
<text class="ts" x="120" y="112" text-anchor="middle" dominant-baseline="middle">不要往这里装项目依赖</text>
<rect class="bg" x="320" y="20" width="420" height="88" rx="8"/>
<text class="tm" x="336" y="38" dominant-baseline="middle">billing/.venv</text>
<rect class="b" x="336" y="54" width="120" height="40" rx="6"/>
<text class="t" x="396" y="74" text-anchor="middle" dominant-baseline="middle">python 链接</text>
<rect class="b2" x="472" y="54" width="124" height="40" rx="6"/>
<text class="ts" x="534" y="74" text-anchor="middle" dominant-baseline="middle">pandas 2.2.3</text>
<rect class="b2" x="604" y="54" width="124" height="40" rx="6"/>
<text class="ts" x="666" y="74" text-anchor="middle" dominant-baseline="middle">numpy 2.2.3</text>
<rect class="bg" x="320" y="142" width="420" height="88" rx="8"/>
<text class="tm" x="336" y="160" dominant-baseline="middle">gateway/.venv</text>
<rect class="b" x="336" y="176" width="120" height="40" rx="6"/>
<text class="t" x="396" y="196" text-anchor="middle" dominant-baseline="middle">python 链接</text>
<rect class="b2" x="472" y="176" width="124" height="40" rx="6"/>
<text class="ts" x="534" y="196" text-anchor="middle" dominant-baseline="middle">fastapi 0.140.0</text>
<rect class="b2" x="604" y="176" width="124" height="40" rx="6"/>
<text class="ts" x="666" y="196" text-anchor="middle" dominant-baseline="middle">pydantic 2.13.4</text>
<line class="ld" x1="336" y1="74" x2="290" y2="74"/>
<line class="ld" x1="290" y1="74" x2="290" y2="55"/>
<line class="ld" x1="290" y1="55" x2="220" y2="55" marker-end="url(#arr)"/>
<line class="ld" x1="336" y1="196" x2="270" y2="196"/>
<line class="ld" x1="270" y1="196" x2="270" y2="75"/>
<line class="ld" x1="270" y1="75" x2="220" y2="75" marker-end="url(#arr)"/>
</svg>
<figcaption>图 1：每个项目一份独立的包目录，互不影响；虚线表示它们都基于同一个解释器</figcaption>
</figure>

## 二、虚拟环境到底是什么

它只是一个目录，里面有三样东西：指向基础解释器的 `python`、自己的 `site-packages`、一个记录基础解释器位置的 `pyvenv.cfg`。可以用标准库建一个来看：

```python
import pathlib, venv

venv.create("demo_env", with_pip=False)
root = pathlib.Path("demo_env")
print((root / "pyvenv.cfg").exists())
print(sorted(p.name for p in root.rglob("site-packages")))
```

```output
True
['site-packages']
```

「激活」做的事情也很少：把虚拟环境的可执行目录放到 `PATH` 最前面。所以不激活也能用，直接写全路径即可，这在定时任务和服务配置里更可靠：

```bash
.venv/bin/python app.py              # Linux / macOS
.venv\Scripts\python.exe app.py      # Windows
```

程序里判断自己是否在虚拟环境中，比较两个前缀：

```python
import sys

def in_venv() -> bool:
    # prefix 是当前环境，base_prefix 是创建它的基础解释器
    return sys.prefix != sys.base_prefix
```

## 三、工具怎么选

| 工具 | 管什么 | 建议 |
| --- | --- | --- |
| `venv` | 建虚拟环境 | 标准库自带，服务器上没别的可用时用它 |
| `pip` | 往当前环境装包 | 够用，但自己不锁定完整依赖树 |
| `uv` | 解释器版本、虚拟环境、依赖、锁文件 | 新项目首选，一个工具全包，安装快 |
| `poetry` / `pdm` | 虚拟环境、依赖、锁文件 | 老项目在用就继续用 |
| `conda` | Python 包，以及 CUDA、MKL 等非 Python 依赖 | 科学计算、驱动难装时用；注意官方频道的商用许可 |

对照 Java 理解：`uv` 大致相当于「SDKMAN + Maven」，`pyproject.toml` 相当于 `pom.xml`，PyPI 相当于 Maven Central。

## 四、用 uv 走一遍

```bash
uv init billing              # 生成 pyproject.toml 等文件
cd billing
uv python pin 3.12           # 固定解释器版本，没装会自动下载
uv add "pandas>=2.2,<3"      # 加运行依赖：更新 pyproject、锁文件和 .venv
uv add --dev pytest          # 加开发依赖，发布时不会带上
uv run pytest                # 在项目环境里运行，不需要先激活
```

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 2：pyproject.toml 写范围，锁文件写精确版本，虚拟环境按锁文件安装">
<rect class="b1" x="20" y="40" width="190" height="64" rx="8"/>
<text class="tb" x="115" y="62" text-anchor="middle" dominant-baseline="middle">pyproject.toml</text>
<text class="ts" x="115" y="83" text-anchor="middle" dominant-baseline="middle">人写：pandas&gt;=2.2,&lt;3</text>
<rect class="b3" x="285" y="40" width="190" height="64" rx="8"/>
<text class="tb" x="380" y="62" text-anchor="middle" dominant-baseline="middle">uv.lock</text>
<text class="ts" x="380" y="83" text-anchor="middle" dominant-baseline="middle">工具算：2.2.3 + 哈希</text>
<rect class="b2" x="550" y="40" width="190" height="64" rx="8"/>
<text class="tb" x="645" y="62" text-anchor="middle" dominant-baseline="middle">.venv</text>
<text class="ts" x="645" y="83" text-anchor="middle" dominant-baseline="middle">照着装，人人一样</text>
<line class="l" x1="210" y1="72" x2="285" y2="72" marker-end="url(#arr)"/>
<line class="l" x1="475" y1="72" x2="550" y2="72" marker-end="url(#arr)"/>
<text class="ts" x="247" y="56" text-anchor="middle" dominant-baseline="middle">uv lock</text>
<text class="ts" x="512" y="56" text-anchor="middle" dominant-baseline="middle">uv sync</text>
<rect class="nf" x="20" y="136" width="455" height="40" rx="8"/>
<text class="t" x="247" y="156" text-anchor="middle" dominant-baseline="middle">这两个文件提交到 Git</text>
<rect class="nf" x="550" y="136" width="190" height="40" rx="8"/>
<text class="t" x="645" y="156" text-anchor="middle" dominant-baseline="middle">这个目录写进 .gitignore</text>
</svg>
<figcaption>图 2：范围 → 精确版本 → 实际安装，三样东西各有分工</figcaption>
</figure>

同事拿到代码后只要一条 `uv sync`。CI 里用 `uv sync --locked`：如果有人改了 `pyproject.toml` 却忘了更新锁文件，它会直接失败，而不是悄悄换一套版本。

## 例子：读懂版本范围

`pyproject.toml` 里写的是范围，工具从可用版本里挑一个满足条件的最新版：

```python
import tomllib

text = """
[project]
name = "billing"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["pandas>=2.2,<3", "httpx~=0.28.1"]
"""
conf = tomllib.loads(text)
print(conf["project"]["dependencies"])
```

```output
['pandas>=2.2,<3', 'httpx~=0.28.1']
```

假设 pandas 可用的版本有 2.1.4、2.2.0、2.2.3、3.0.0，httpx 有 0.28.0、0.28.1、0.28.4、0.29.0：

| 写法 | 含义 | 能匹配到 | 会选 |
| --- | --- | --- | --- |
| `pandas>=2.2,<3` | 2.2 起，不跨大版本 | 2.2.0、2.2.3 | 2.2.3 |
| `httpx~=0.28.1` | 等于 `>=0.28.1, ==0.28.*` | 0.28.1、0.28.4 | 0.28.4 |
| `httpx~=0.28` | 等于 `>=0.28, ==0.*` | 四个全部 | 0.29.0 |
| `httpx==0.28.1` | 只要这一个 | 0.28.1 | 0.28.1 |

第二、三行只差一位数字，含义差很多：`~=` 放开的是**写出来的最后一位**。

> [!WARNING] 库和应用的写法不同
> 应用（自己部署的服务）靠锁文件固定版本。库（给别人安装的包）只写范围，不要写 `==`，否则别人的项目里很容易出现无解的版本冲突。

## 深化：「装了却导入不了」怎么查

`ModuleNotFoundError` 几乎都是**装包的解释器和运行的解释器不是同一个**。按顺序看三件事：

```bash
python -c "import sys; print(sys.executable)"   # 现在运行的是谁
python -m pip show pandas                       # 这个解释器里有没有
python -c "import pandas; print(pandas.__file__)"   # 实际从哪里导入
```

关键是写 `python -m pip`，不要单独写 `pip`。`pip` 是 `PATH` 里碰到的第一个，可能属于另一个 Python；`python -m pip` 一定装进当前这个 `python`。

还有一种情况是**文件名撞了**。当前目录有个 `json.py` 或 `random.py`，导入时会优先找到它。看 `__file__` 就能发现：

```python
import json
print(pathlib.Path(json.__file__).parent.name)   # 标准库的 json 是一个包目录
```

```output
json
```

如果这里打印的是你自己的项目目录，改掉那个文件名就好。导入顺序的细节见[模块与包](#/eng/project)。

## 常见坑

- **用 `sudo pip install` 往系统 Python 里装**：Linux 的系统工具依赖它，装坏了会影响系统命令。较新的发行版会直接拒绝，并提示 `externally-managed-environment`。
- **把 `.venv` 提交到 Git，或拷到另一台机器用**：里面写死了绝对路径，搬动后就坏了。应该提交锁文件，到新机器上重建。
- **`pip freeze > requirements.txt` 当依赖清单**：它会把间接依赖也混进来，以后分不清哪些是自己要的。
- **Docker 里每次改代码都重装依赖**：先复制 `pyproject.toml` 和锁文件并安装，再复制源码，这样依赖层能命中缓存。

## 自测题

> [!QUESTION] 不激活虚拟环境，怎么运行里面的程序？
> 直接用它的解释器全路径，例如 `.venv/bin/python app.py`，或者 `uv run python app.py`。激活只是改 `PATH`，不是必须的步骤。

> [!QUESTION] `~=2.2` 和 `~=2.2.0` 有什么区别？
> `~=2.2` 等于 `>=2.2, ==2.*`，能升到 2.9；`~=2.2.0` 等于 `>=2.2.0, ==2.2.*`，只能升补丁版本。放开的是写出来的最后一位。

> [!QUESTION] 有了 `pyproject.toml` 为什么还要锁文件？
> `pyproject.toml` 写的是范围，今天和下个月安装，得到的版本可能不同，间接依赖更不受控制。锁文件记录整棵依赖树的精确版本和哈希，保证同事、CI 和线上装出同一套东西。

> [!QUESTION] `pip install pandas` 成功了，运行却提示没有 pandas，先查什么？
> 先比较两个解释器：`python -c "import sys; print(sys.executable)"` 和 `pip --version` 显示的路径。不一致就是装错了地方，改用 `python -m pip install`。
