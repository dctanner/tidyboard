"""Lossless atom lexer for KiCad's parenthesized documents (no interpretation of numeric/escaped atoms)."""
import re
from pathlib import Path
rx=re.compile(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+',re.S)
def parse(s):
    root=[]; stack=[root]
    for m in rx.finditer(s):
        a=m[0]
        if a=='(': stack[-1].append([]); stack.append(stack[-1][-1])
        elif a==')': stack.pop()
        else: stack[-1].append(a)
    assert len(stack)==1 and len(root)==1
    return root[0]
def load(f): return parse(Path(f).read_text())
def dump(x): return '('+' '.join(map(dump,x))+')' if isinstance(x,list) else x
def save(f,x): Path(f).write_text('('+x[0]+'\n'+'\n'.join(dump(y) for y in x[1:])+')\n')
def kids(x,k):return [n for n in x if isinstance(n,list) and n[0]==k]
def kid(x,k):return kids(x,k)[0]
def walk(x):
    yield x
    for n in x:
        if isinstance(n,list):yield from walk(n)
def q(s):return '"'+str(s)+'"'
def val(x):return x.strip('"')
def prop(x,k):return next(n for n in kids(x,'property') if val(n[1])==k)
