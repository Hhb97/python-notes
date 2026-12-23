<div class="hero">
<div class="eyebrow">Python Notes · 写给 Java 开发者</div>
<h1>正文里的代码，都真跑过</h1>
<p>从对象模型、装饰器、生成器，到 asyncio、pytest、pandas 和 FastAPI。处处对照 Java，例子多用电表读数这类真实业务数据，代码和输出都由脚本逐页执行核对。</p>
<div class="hero-actions">
<a class="btn btn-primary" href="#/start/roadmap">从学习路线开始</a>
<a class="btn btn-ghost" href="#/deep/interview">直接看面试题</a>
</div>
</div>

<div id="reviewBox"></div>
<div id="home-stats"></div>

## 学习地图

<figure class="fig">
<svg viewBox="0 0 760 240" class="dg" role="img" aria-label="学习路线：入门、语言核心、对象与类型、并发、工程化、数据与服务、原理与面试">
<text class="ts" x="380" y="22" text-anchor="middle" dominant-baseline="middle">上排学语言本身，下排用它干活</text>
<a href="#/start/roadmap">
<rect class="b1" x="20" y="40" width="162" height="60" rx="10"/>
<text class="tb" x="101" y="60" text-anchor="middle" dominant-baseline="middle">① 入门</text>
<text class="ts" x="101" y="81" text-anchor="middle" dominant-baseline="middle">环境、语法</text>
</a>
<line class="l" x1="182" y1="70" x2="206" y2="70" marker-end="url(#arr)"/>
<a href="#/core/object-model">
<rect class="b2" x="206" y="40" width="162" height="60" rx="10"/>
<text class="tb" x="287" y="60" text-anchor="middle" dominant-baseline="middle">② 语言核心</text>
<text class="ts" x="287" y="81" text-anchor="middle" dominant-baseline="middle">引用、装饰器、生成器</text>
</a>
<line class="l" x1="368" y1="70" x2="392" y2="70" marker-end="url(#arr)"/>
<a href="#/oop/class">
<rect class="b3" x="392" y="40" width="162" height="60" rx="10"/>
<text class="tb" x="473" y="60" text-anchor="middle" dominant-baseline="middle">③ 对象与类型</text>
<text class="ts" x="473" y="81" text-anchor="middle" dominant-baseline="middle">dataclass、协议</text>
</a>
<line class="l" x1="554" y1="70" x2="578" y2="70" marker-end="url(#arr)"/>
<a href="#/conc/gil">
<rect class="b5" x="578" y="40" width="162" height="60" rx="10"/>
<text class="tb" x="659" y="60" text-anchor="middle" dominant-baseline="middle">④ 并发</text>
<text class="ts" x="659" y="81" text-anchor="middle" dominant-baseline="middle">GIL、asyncio</text>
</a>
<a href="#/eng/project">
<rect class="b1" x="113" y="148" width="162" height="60" rx="10"/>
<text class="tb" x="194" y="168" text-anchor="middle" dominant-baseline="middle">⑤ 工程化</text>
<text class="ts" x="194" y="189" text-anchor="middle" dominant-baseline="middle">结构、测试、性能</text>
</a>
<line class="l" x1="275" y1="178" x2="299" y2="178" marker-end="url(#arr)"/>
<a href="#/app/numpy">
<rect class="b2" x="299" y="148" width="162" height="60" rx="10"/>
<text class="tb" x="380" y="168" text-anchor="middle" dominant-baseline="middle">⑥ 数据与服务</text>
<text class="ts" x="380" y="189" text-anchor="middle" dominant-baseline="middle">NumPy、pandas、接口</text>
</a>
<line class="l" x1="461" y1="178" x2="485" y2="178" marker-end="url(#arr)"/>
<a href="#/deep/memory">
<rect class="b3" x="485" y="148" width="162" height="60" rx="10"/>
<text class="tb" x="566" y="168" text-anchor="middle" dominant-baseline="middle">⑦ 原理与面试</text>
<text class="ts" x="566" y="189" text-anchor="middle" dominant-baseline="middle">内存、高频题</text>
</a>
<line class="l" x1="659" y1="100" x2="659" y2="124"/>
<line class="l" x1="659" y1="124" x2="194" y2="124"/>
<line class="l" x1="194" y1="124" x2="194" y2="148" marker-end="url(#arr)"/>
</svg>
<figcaption>图 1：七个阶段的推荐顺序，方块可点击</figcaption>
</figure>

## 按目标选路线

| 你想做什么 | 怎么读 |
| --- | --- |
| **写过 Java，快速上手** | [学习路线](#/start/roadmap) → [语法速通](#/start/syntax) → [对象模型](#/core/object-model) → [内置容器](#/core/containers) → [函数](#/core/function) → [类与 dataclass](#/oop/class) |
| **写后端接口** | [类型与 Pydantic](#/oop/typing) → [asyncio](#/conc/asyncio) → [FastAPI](#/app/fastapi) → [测试](#/eng/testing) → [项目结构](#/eng/project) |
| **处理数据** | [生成器](#/core/iterator) → [NumPy](#/app/numpy) → [pandas](#/app/pandas) → [性能](#/eng/performance) |
| **批量采集设备** | [字节与 Modbus 报文](#/core/text) → [GIL](#/conc/gil) → [asyncio](#/conc/asyncio) → [限流、超时与取消](#/conc/async-practice) |
| **准备面试** | [装饰器](#/core/decorator) → [生成器](#/core/iterator) → [GIL](#/conc/gil) → [内存管理](#/deep/memory) → [高频题](#/deep/interview) |

<div id="home-cats"></div>

## 每篇怎么用

- **先看「一句话版本」**，再跟着「例子」里的表格，自己推一遍每一步的结果。
- **代码可以从上到下依次复制运行**，同一页的代码块共用变量；标着「输出」的就是实际运行结果。以 Python 3.12 为准，更新的版本里个别报错文字会略有不同。
- **自测题**默认折叠，先自己答再展开；标记掌握程度后，会按 1 / 3 / 7 / 14 / 30 天安排复习，进度只存在本机浏览器。
- 快捷键：<kbd>Ctrl</kbd> + <kbd>K</kbd> 或 <kbd>/</kbd> 打开全文搜索。

相关笔记站：[AI Agent 笔记](https://hhb97.github.io/agent-notes/)（LangGraph、Pydantic AI 等框架）、[神经网络笔记](https://hhb97.github.io/neural-networks/)、[数据结构与算法](https://hhb97.github.io/dsa-notes/)、[Java 后端笔记](https://hhb97.github.io/java-notes/)。
