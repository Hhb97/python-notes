---
level: 进阶
tags: [FastAPI, 接口, 依赖注入, 测试]
summary: 用类型注解写出自带校验和文档的接口，搞清 async def 与 def 的区别、依赖注入和统一错误处理。
---

# FastAPI：写一个校验完整的接口

> [!ABSTRACT] 一句话版本
> - 参数的类型注解就是校验规则，不合法的请求在进入函数之前就被 422 拦下。
> - 用同步库就写 `def`，用异步库才写 `async def`；写反了会拖垮整个服务。
> - 依赖注入用 `Depends`，测试时可以整个换掉，不需要打补丁。

## 一、请求经过哪些步骤

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：一次请求在 FastAPI 中经过的步骤，以及每一步失败时返回的状态码">
<rect class="b" x="16" y="40" width="128" height="60" rx="8"/>
<text class="tb" x="80" y="60" text-anchor="middle" dominant-baseline="middle">请求进来</text>
<text class="ts" x="80" y="81" text-anchor="middle" dominant-baseline="middle">JSON 文本</text>
<line class="l" x1="144" y1="70" x2="164" y2="70" marker-end="url(#arr)"/>
<rect class="b1" x="164" y="40" width="128" height="60" rx="8"/>
<text class="tb" x="228" y="60" text-anchor="middle" dominant-baseline="middle">解析校验</text>
<text class="ts" x="228" y="81" text-anchor="middle" dominant-baseline="middle">按注解转换</text>
<line class="l" x1="292" y1="70" x2="312" y2="70" marker-end="url(#arr)"/>
<rect class="b3" x="312" y="40" width="128" height="60" rx="8"/>
<text class="tb" x="376" y="60" text-anchor="middle" dominant-baseline="middle">依赖注入</text>
<text class="ts" x="376" y="81" text-anchor="middle" dominant-baseline="middle">鉴权、连库</text>
<line class="l" x1="440" y1="70" x2="460" y2="70" marker-end="url(#arr)"/>
<rect class="b2" x="460" y="40" width="128" height="60" rx="8"/>
<text class="tb" x="524" y="60" text-anchor="middle" dominant-baseline="middle">接口函数</text>
<text class="ts" x="524" y="81" text-anchor="middle" dominant-baseline="middle">业务逻辑</text>
<line class="l" x1="588" y1="70" x2="608" y2="70" marker-end="url(#arr)"/>
<rect class="b1" x="608" y="40" width="128" height="60" rx="8"/>
<text class="tb" x="672" y="60" text-anchor="middle" dominant-baseline="middle">响应模型</text>
<text class="ts" x="672" y="81" text-anchor="middle" dominant-baseline="middle">过滤字段</text>
<rect class="b4" x="164" y="150" width="128" height="36" rx="6"/>
<text class="t" x="228" y="168" text-anchor="middle" dominant-baseline="middle">422 字段有误</text>
<line class="ld" x1="228" y1="100" x2="228" y2="150" marker-end="url(#arr)"/>
<rect class="b4" x="312" y="150" width="128" height="36" rx="6"/>
<text class="t" x="376" y="168" text-anchor="middle" dominant-baseline="middle">401 / 403</text>
<line class="ld" x1="376" y1="100" x2="376" y2="150" marker-end="url(#arr)"/>
<rect class="b4" x="460" y="150" width="128" height="36" rx="6"/>
<text class="t" x="524" y="168" text-anchor="middle" dominant-baseline="middle">404 / 409</text>
<line class="ld" x1="524" y1="100" x2="524" y2="150" marker-end="url(#arr)"/>
<text class="ta" x="380" y="212" text-anchor="middle" dominant-baseline="middle">校验或鉴权失败时，接口函数根本不会执行</text>
</svg>
<figcaption>图 1：校验和鉴权都在进入接口函数之前完成</figcaption>
</figure>

| Spring Boot | FastAPI |
| --- | --- |
| `@RestController` + `@RequestMapping` | `APIRouter(prefix=…)` |
| `@RequestBody` + `@Valid` + DTO | 参数类型写成 Pydantic 模型 |
| `@PathVariable`、`@RequestParam` | 路径里出现的是路径参数，其余简单类型是查询参数 |
| `@Autowired` | `Depends(函数)` |
| `@RestControllerAdvice` | `@app.exception_handler` |
| springdoc | 自带，访问 `/docs` |

## 二、一个完整的例子

```python
from datetime import datetime
from typing import Annotated
from fastapi import Depends, FastAPI, Header, HTTPException, Path, Query, Request
from fastapi.responses import JSONResponse
from pydantic import AwareDatetime, BaseModel, Field

class ReadingIn(BaseModel):
    kwh: float = Field(ge=0, le=1_000_000)
    ts: AwareDatetime                          # 必须带时区

class ReadingOut(BaseModel):
    meter: str
    kwh: float
    ts: datetime

class Store:                                   # 用内存代替数据库
    def __init__(self): self.rows: list[dict] = []

store = Store()
def get_store() -> Store: return store

def current_user(x_token: Annotated[str, Header()]) -> str:
    if x_token != "demo-token":
        raise HTTPException(401, "令牌无效")
    return "operator"

app = FastAPI(title="电表服务")
MeterId = Annotated[str, Path(pattern=r"^M\d+$")]

@app.post("/meters/{meter}/readings", status_code=201, response_model=ReadingOut)
def create(meter: MeterId, body: ReadingIn, user: Annotated[str, Depends(current_user)],
           db: Annotated[Store, Depends(get_store)]):
    if any(r["meter"] == meter and r["ts"] == body.ts for r in db.rows):
        raise HTTPException(409, "该时刻的读数已存在")
    row = {"meter": meter, **body.model_dump(), "created_by": user}
    db.rows.append(row)
    return row                                 # created_by 不在 ReadingOut 里，会被过滤

@app.get("/meters/{meter}/readings", response_model=list[ReadingOut])
def query(meter: MeterId, db: Annotated[Store, Depends(get_store)],
          limit: Annotated[int, Query(ge=1, le=100)] = 20):
    return [r for r in db.rows if r["meter"] == meter][:limit]
```

启动用 `uvicorn main:app --reload`，打开 `/docs` 就能看到可以直接调试的接口文档。上面的令牌写死只为演示，真实项目用 JWT 或网关鉴权。

## 三、不启动服务就能测

```python
from fastapi.testclient import TestClient

client = TestClient(app)
auth = {"X-Token": "demo-token"}
good = {"kwh": 12.5, "ts": "2026-12-01T10:00:00+08:00"}

r = client.post("/meters/M1/readings", json=good, headers=auth)
print(r.status_code, r.json())
print(client.post("/meters/M1/readings", json=good, headers=auth).json())
print(client.get("/meters/M1/readings", params={"limit": 0}).status_code)

r = client.post("/meters/X9/readings", json={"kwh": -1, "ts": "2026-12-01T10:00:00"}, headers=auth)
for e in r.json()["detail"]:
    print(r.status_code, e["loc"], e["type"])
```

```output
201 {'meter': 'M1', 'kwh': 12.5, 'ts': '2026-12-01T10:00:00+08:00'}
{'detail': '该时刻的读数已存在'}
422
422 ['path', 'meter'] string_pattern_mismatch
422 ['body', 'kwh'] greater_than_equal
422 ['body', 'ts'] timezone_aware
```

最后一个请求有三处错误，一次全部列出，并指明在路径还是请求体里。接口函数里没有写一行校验代码。

`response_model` 除了生成文档，还负责**过滤输出**。没有它，`created_by` 甚至密码哈希这类内部字段会直接返回给调用方。

## 四、async def 还是 def

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：async def 接口在事件循环里执行，def 接口被放进线程池">
<rect class="b1" x="20" y="70" width="130" height="44" rx="8"/>
<text class="tb" x="85" y="92" text-anchor="middle" dominant-baseline="middle">请求</text>
<rect class="b2" x="260" y="20" width="200" height="56" rx="8"/>
<text class="tb" x="360" y="38" text-anchor="middle" dominant-baseline="middle">async def</text>
<text class="ts" x="360" y="59" text-anchor="middle" dominant-baseline="middle">直接在事件循环里跑</text>
<rect class="b3" x="260" y="112" width="200" height="56" rx="8"/>
<text class="tb" x="360" y="130" text-anchor="middle" dominant-baseline="middle">def</text>
<text class="ts" x="360" y="151" text-anchor="middle" dominant-baseline="middle">自动放进线程池</text>
<line class="l" x1="150" y1="84" x2="260" y2="50" marker-end="url(#arr)"/>
<line class="l" x1="150" y1="100" x2="260" y2="138" marker-end="url(#arr)"/>
<text class="t" x="480" y="42" dominant-baseline="middle">里面只能用 await 的库</text>
<text class="ta" x="480" y="62" dominant-baseline="middle">出现阻塞调用，所有请求一起停</text>
<text class="t" x="480" y="134" dominant-baseline="middle">可以用同步库</text>
<text class="ts" x="480" y="154" dominant-baseline="middle">并发受线程数限制，默认 40</text>
</svg>
<figcaption>图 2：两种写法的执行位置不同，选错的后果也不同</figcaption>
</figure>

| 接口里用的库 | 应该写 |
| --- | --- |
| `httpx.AsyncClient`、`asyncpg`、SQLAlchemy 异步引擎 | `async def` + `await` |
| `requests`、`psycopg2`、同步 SQLAlchemy、pandas | `def` |
| 不确定 | `def`，最多慢一点，不会卡死全部请求 |

`async def` 里调用了 `requests.get`，对方 3 秒没响应，这 3 秒里**连健康检查都不会回应**，Kubernetes 可能因此把实例重启。原理见 [asyncio](#/conc/asyncio)。

计算量很大的任务，两种写法都不合适：交给任务队列（如 Celery），接口立即返回任务编号，由客户端查询进度。

## 例子：测试时换掉依赖

依赖是普通函数，测试时用另一个函数代替即可：

```python
fake = Store()
app.dependency_overrides[get_store] = lambda: fake
app.dependency_overrides[current_user] = lambda: "tester"

r = client.post("/meters/M2/readings", json=good)        # 不带令牌也能通过
print(r.status_code, len(fake.rows), len(store.rows), fake.rows[0]["created_by"])
app.dependency_overrides.clear()
print(client.post("/meters/M2/readings", json=good).status_code)
```

```output
201 1 1 tester
422
```

| 请求 | 用的存储 | 用的身份 | 结果 |
| --- | --- | --- | --- |
| 替换后 | `fake`，写入 1 条 | `tester` | 201，正式的 `store` 仍是之前的 1 条 |
| 恢复后 | `store` | 需要请求头 | 422，缺少必填的 `X-Token` |

第二行是 422 而不是 401：请求头缺失属于参数校验失败，还没走到比较令牌那一步。想统一返回 401，把参数改成可空，在函数里自己判断。

需要清理的依赖用 `yield` 写，和 pytest 的 fixture 一样：`yield` 之前打开会话，之后关闭。

## 深化：统一错误格式

默认的 422 结构和自己抛的错误不一样，前端要写两套解析。用异常处理器统一：

```python
from fastapi.exceptions import RequestValidationError

async def on_invalid(request: Request, exc: RequestValidationError):
    fields = [{"field": ".".join(map(str, e["loc"][1:])), "msg": e["msg"]} for e in exc.errors()]
    return JSONResponse({"code": "INVALID", "message": "参数有误", "fields": fields}, 422)

app2 = FastAPI(exception_handlers={RequestValidationError: on_invalid})
app2.include_router(app.router)

r = TestClient(app2).post("/meters/M1/readings", json={"kwh": -1}, headers=auth)
print(r.json()["code"], [f["field"] for f in r.json()["fields"]])
```

```output
INVALID ['kwh', 'ts']
```

这里新建了 `app2`，因为**处理器必须在应用处理第一个请求之前注册**。前面的 `app` 已经接过请求，这时再用 `@app.exception_handler` 不会报错，但也不会生效。平时在创建应用的文件里注册，就没有这个问题。

不要把 `exc.errors()` 原样返回：里面带有用户提交的原始输入，可能包含密码，也会原样进日志。

上线前要补的几件事：

- **进程数**：`uvicorn --workers N`，每个进程有自己的内存，上面那种内存里的 `store` 就不能用了，计数和缓存要放 Redis。
- **启动与关闭**：连接池在 `lifespan` 里创建和关闭，不要写在模块顶层。
- **超时与限流**：一般放在网关层做。
- **健康检查**：存活检查只返回 200，不要去查数据库，否则数据库一抖动，所有实例会被一起重启。

## 常见坑

- **`async def` 里用同步库**：本地单人测试正常，一有并发全部卡住。
- **路由顺序**：`/meters/{id}` 写在 `/meters/summary` 前面，`summary` 会被当成 id。固定路径放前面。
- **返回 ORM 对象却没配置 `from_attributes=True`**：响应模型读不到属性，报 500。
- **`BackgroundTasks` 里跑重要任务**：进程一重启任务就丢，重要的用任务队列。
- **`allow_origins=["*"]` 加允许携带凭证**：等于任何网站都能以用户身份调接口，应写明具体域名。

## 自测题

> [!QUESTION] 请求体缺一个必填字段，接口函数会执行吗？返回什么？
> 不会执行。校验在调用函数之前完成，返回 422，响应里写明缺失字段的位置。

> [!QUESTION] 接口里用同步的 SQLAlchemy，写 `async def` 会怎样？
> 查询期间事件循环被阻塞，同一进程的所有请求都停下来等。应写成普通 `def`，框架会把它放进线程池执行。

> [!QUESTION] 为什么返回值里的 `created_by` 没有出现在响应中？
> 设置了 `response_model=ReadingOut`，输出时只保留模型里声明的字段。这能防止内部字段泄露。

> [!QUESTION] 本页的测试为什么不需要 `mock.patch`？
> 存储和身份都通过 `Depends` 传入，`dependency_overrides` 可以用替代函数换掉它们，不必知道接口内部怎么导入。

> [!QUESTION] 用 `--workers 4` 启动后，内存里的 `store` 会出什么问题？
> 四个进程各有一份，写入落在其中一个，查询可能落到另一个，结果时有时无。共享状态要放到数据库或 Redis。
