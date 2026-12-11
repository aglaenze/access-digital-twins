# The multiple-choice questions whose right answer is longer than every other option (her rule of 2026-12-11: at
# least one or two other options about as long, so that the length never gives the answer away). Usage:
#   python tools/check_choices.py [folder]   (lists them; exit code 1 if any)
import warnings; warnings.simplefilter("ignore")
import ast, os, sys, json
root = sys.argv[1] if len(sys.argv) > 1 else '.'
out = []
def opts_of(call):
    if len(call.args) < 2 or not isinstance(call.args[1], (ast.List, ast.Tuple)):
        return None
    res = []
    for e in call.args[1].elts:
        if isinstance(e, ast.Constant) and isinstance(e.value, str): res.append(e.value)
        else: res.append(ast.unparse(e))
    return res
def scan_code(code, f, base):
    try: t = ast.parse(code)
    except SyntaxError: return
    for n in ast.walk(t):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "choice":
            o = opts_of(n)
            if not o: continue
            ans = next((k.value for k in n.keywords if k.arg == "answer"), None)
            if not isinstance(ans, ast.Constant) or not isinstance(ans.value, int): continue
            a = ans.value; L = [len(x) for x in o]
            title = next((k.value.value for k in n.keywords if k.arg == "title" and isinstance(k.value, ast.Constant)), "")
            out.append(dict(file=f, line=base + n.lineno - 1, title=title, ans=a, lens=L))
for d, _, fs in os.walk(root):
    if any(x in d for x in ("pages", "node_modules", ".git", "work", "_trash", "__pycache__")): continue
    for fn in fs:
        if not fn.endswith(".py"): continue
        f = os.path.join(d, fn); src = open(f, encoding="utf-8").read()
        if "choice(" not in src: continue
        try: t = ast.parse(src)
        except SyntaxError: continue
        scan_code(src, f, 1)
        for n in ast.walk(t):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and "choice(" in n.value:
                scan_code(n.value, f, n.lineno)
seen = set(); bad = []
for r in out:
    k = (r["file"], r["line"], r["title"])
    if k in seen: continue
    seen.add(k)
    L = r["lens"]; c = L[r["ans"]]; others = [x for i, x in enumerate(L) if i != r["ans"]]
    close = sum(1 for x in others if x >= 0.8 * c)
    r["close"] = close
    if close == 0: bad.append(r)
print(len(seen), "questions;", len(bad), "where no other option is at least 80 % as long as the right one")
for r in bad: print(os.path.relpath(r["file"]), r["line"], r["title"], r["lens"], "ans", r["ans"])
sys.exit(1 if bad else 0)
