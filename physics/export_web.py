"""把 Python 里的常数、公式代码和核对答案写进网页。

用法（在仓库根目录）：python physics/export_web.py frontend/index.html
改了 rehit_physics 里的常数或公式后运行一次，再刷新网页。网页自己也会算一遍，并在卡片上显示与 Python 的差。
注意：改了公式的写法（不只是常数），网页里的 JavaScript 也要跟着改，否则卡片会显示对不上。
"""
import inspect, json, pathlib, re, sys
import numpy as np
from rehit_physics import flight, formulas as F

ROOT = pathlib.Path(__file__).resolve().parents[1]


def snippet(fn):
    lines, at = inspect.getsourcelines(fn)
    return dict(file=pathlib.Path(inspect.getsourcefile(fn)).resolve().relative_to(ROOT).as_posix(), line=at, code="".join(lines).rstrip())


def cases(n=8, seed=26):
    """随机取 n 个瞬间，包含有风、不同气压和重力的情况。"""
    g = np.random.default_rng(seed); r = lambda lo, hi: round(float(g.uniform(lo, hi)), 3); out = []
    for _ in range(n):
        w = [r(-300, 300) for _ in range(3)]
        out.append(dict(p=[r(0, 24), r(-4, 4), r(.1, 3)], v=[r(5, 40), r(-8, 8), r(-10, 10)], om=w, rpm=r(-3000, 4000), wind=[r(-12, 12), 0, 0], g=r(1, 25),
                        pressure_hpa=r(500, 1100), temp_c=r(-10, 45), launch=dict(speed=r(5, 50), elev=r(-10, 60), azim=r(-30, 30), topspin=r(-3000, 4000)),
                        net=dict(y=r(-6, 6), z=r(.2, 3)), bounce=dict(before=[r(5, 30), r(-5, 5), r(-15, -2)], after=[r(5, 25), r(-5, 5), r(1, 10)])))
    return out


def export():
    return dict(constants=dict(mass=F.BALL.mass, radius=F.BALL.radius, cd=F.CD, inertia_k=F.INERTIA_K, r_dry=F.R_DRY, dt=F.DT, g=flight.G, net_x=flight.NET_X),
                code={k: [snippet(f) for f in v] for k, v in F.CODE.items()}, checks=[dict(input=c, output=F.evaluate(c)) for c in cases()])


if __name__ == "__main__":
    page = pathlib.Path(sys.argv[1]); text = page.read_text(encoding="utf-8")
    data = json.dumps(export(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    new, n = re.subn(r'(<script type="application/json" id="py">).*?(</script>)', lambda m: m[1] + data + m[2], text, flags=re.S)
    if n != 1: sys.exit("这个网页里没有放 Python 数据的位置，请用 v2.6 或更新的版本")
    page.write_text(new, encoding="utf-8", newline="\n"); print("已写入", page.name, "：", len(F.CODE), "个公式")
