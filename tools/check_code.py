#!/usr/bin/env python3
"""代码校验：在仓库根目录运行 `python tools/check_code.py [页面路径 ...]`，例如 `core/iterator`；不带参数检查全部。

正文就是程序。每个页面的代码块在一个全新的进程和临时目录里，从上到下依次执行，共用同一个命名空间：

- ```python   直接执行；第一行是 `# 示意` 的跳过；第一行是 `# 文件：路径` 的写成文件，供后面的代码导入
- ```output   与上一个 python 块的标准输出比对（可用 ... 省略）
- ```pycon    按交互式会话执行，逐条比对输出（可用 ... 省略）
"""
import concurrent.futures as cf
import contextlib
import doctest
import io
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import traceback
import types

for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding='utf-8', errors='replace')

FLAGS = doctest.ELLIPSIS
BLOCK = re.compile(r'^```(python|pycon|output)[^\n]*\n([\s\S]*?)^```', re.M)


def run_page(md):
    text = pathlib.Path(md).read_text(encoding='utf-8')
    main = types.ModuleType('__main__')
    sys.modules['__main__'] = main          # dataclass、类型注解求值都会按模块名回查
    ns, last = main.__dict__, None
    sys.path.insert(0, os.getcwd())
    runner = doctest.DocTestRunner(verbose=False, optionflags=FLAGS)
    for m in BLOCK.finditer(text):
        lang, body = m.groups()
        where = f'第 {text.count(chr(10), 0, m.start()) + 1} 行的 {lang} 块'
        if lang == 'python':
            first = body.split('\n', 1)[0].strip()
            if first.startswith('# 示意'):
                last = None
                continue
            f = re.match(r'# 文件：(\S+)', first)
            if f:
                path = pathlib.Path(f.group(1))
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body, encoding='utf-8')
                last = None
                continue
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    exec(compile(body, where, 'exec'), ns)
            except BaseException:
                return f'{where}执行失败\n{traceback.format_exc()[-900:]}'
            last = buf.getvalue()
        elif lang == 'output':
            if last is None:
                return f'{where}前面没有可执行的 python 块'
            if not doctest.OutputChecker().check_output(body, last, FLAGS):
                return f'{where}与实际输出不同\n--- 正文\n{body}--- 实际\n{last}'
        else:
            test = doctest.DocTestParser().get_doctest(body, {}, where, None, 0)
            if not test.examples:
                return f'{where}没有 >>> 语句'
            test.globs = ns                 # 与其他代码块共用变量
            out = []
            if runner.run(test, out=out.append, clear_globs=False).failed:
                return f'{where}输出不符\n' + ''.join(out)[-900:]
    return None


def spawn(item):
    key, md = item
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        try:
            r = subprocess.run([sys.executable, os.path.abspath(__file__), '--page', str(md)],
                               cwd=tmp, env=env, capture_output=True, timeout=90)
        except subprocess.TimeoutExpired:
            return f'{key}: 运行超过 90 秒'
    if r.returncode:
        return f'{key}: ' + (r.stdout + r.stderr).decode('utf-8', 'replace').strip()


def main():
    docs = pathlib.Path('docs').resolve()
    only = set(sys.argv[1:])
    items = [(p.relative_to(docs).as_posix()[:-3], p) for p in sorted(docs.rglob('*.md'))]
    items = [i for i in items if not only or i[0] in only]
    with cf.ThreadPoolExecutor(4) as ex:
        problems = [p for p in ex.map(spawn, items) if p]
    print('pages', len(items))
    print('\n'.join(problems) if problems else 'NO PROBLEMS')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--page']:
        err = run_page(sys.argv[2])
        if err:
            print(err)
            sys.exit(1)
    else:
        main()
