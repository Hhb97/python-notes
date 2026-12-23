// Python 笔记目录：入门 → 语言核心 → 面向对象与类型 → 并发 → 工程 → 数据与服务 → 原理与面试
window.NAV = [
  {
    id: 'start', title: '① 入门', desc: '写过 Java 怎么快速切到 Python：思路差异、环境与语法',
    children: [
      { title: '开始之前', children: [
        { title: '学习路线：从 Java 到 Python', path: 'start/roadmap' },
        { title: '环境与依赖：解释器、虚拟环境与 uv', path: 'start/env' },
        { title: '语法速通：缩进、解包与推导式', path: 'start/syntax' }
      ]}
    ]
  },
  {
    id: 'core', title: '② 语言核心', desc: '引用与可变性、容器、字符串、函数、装饰器、生成器与异常',
    children: [
      { title: '数据', children: [
        { title: '对象模型：名字、引用与可变性', path: 'core/object-model' },
        { title: '内置容器：list、dict 与 set', path: 'core/containers' },
        { title: '字符串、字节与编码', path: 'core/text' }
      ]},
      { title: '函数与控制流', children: [
        { title: '函数：参数、作用域与闭包', path: 'core/function' },
        { title: '装饰器：原理与常用写法', path: 'core/decorator' },
        { title: '迭代器与生成器', path: 'core/iterator' },
        { title: '异常与上下文管理器', path: 'core/exception' }
      ]}
    ]
  },
  {
    id: 'oop', title: '③ 面向对象与类型', desc: '类与属性、特殊方法与协议、类型注解与运行时校验',
    children: [
      { title: '类与类型', children: [
        { title: '类、属性与 dataclass', path: 'oop/class' },
        { title: '特殊方法、描述符与协议', path: 'oop/protocol' },
        { title: '类型注解与 Pydantic 校验', path: 'oop/typing' }
      ]}
    ]
  },
  {
    id: 'conc', title: '④ 并发', desc: 'GIL 下线程与进程怎么选，asyncio 怎么写对',
    children: [
      { title: '并发模型', children: [
        { title: 'GIL：线程、进程怎么选', path: 'conc/gil' },
        { title: 'asyncio：协程与事件循环', path: 'conc/asyncio' },
        { title: '异步实战：限流、超时与取消', path: 'conc/async-practice' }
      ]}
    ]
  },
  {
    id: 'eng', title: '⑤ 工程化', desc: '项目结构、标准库、测试与性能优化',
    children: [
      { title: '写成能交付的代码', children: [
        { title: '模块、包与项目结构', path: 'eng/project' },
        { title: '标准库精选：不装包就能用的', path: 'eng/stdlib' },
        { title: '测试：pytest 从断言到替身', path: 'eng/testing' },
        { title: '性能：先测量，再优化', path: 'eng/performance' }
      ]}
    ]
  },
  {
    id: 'app', title: '⑥ 数据与服务', desc: 'NumPy 与 pandas 处理数据，FastAPI 对外提供接口',
    children: [
      { title: '数据处理与接口', children: [
        { title: 'NumPy：数组、广播与向量化', path: 'app/numpy' },
        { title: 'pandas：电表数据清洗与聚合', path: 'app/pandas' },
        { title: 'FastAPI：写一个校验完整的接口', path: 'app/fastapi' }
      ]}
    ]
  },
  {
    id: 'deep', title: '⑦ 原理与面试', desc: '引用计数与垃圾回收，以及面试高频题',
    children: [
      { title: '原理与复习', children: [
        { title: '内存管理：引用计数与垃圾回收', path: 'deep/memory' },
        { title: '面试高频题与答题思路', path: 'deep/interview' }
      ]}
    ]
  }
];
