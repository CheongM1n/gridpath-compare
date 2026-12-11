"""results/*.csv 로 report/figures/*.png 그래프를 만든다.

실행: python3 tools/plot.py
"""

import csv
import math
import os
import statistics
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt            # noqa: E402
from matplotlib import font_manager        # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
FIG = os.path.join(ROOT, "report", "figures")
os.makedirs(FIG, exist_ok=True)

for name in ("Noto Sans CJK KR", "NanumGothic", "Malgun Gothic", "AppleGothic"):
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams.update({
    "axes.unicode_minus": False, "figure.dpi": 150, "savefig.dpi": 200,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#c2c2c2", "axes.grid": True, "grid.color": "#e7e7e7",
    "grid.linewidth": 0.8, "axes.axisbelow": True, "font.size": 10,
    "axes.titlesize": 11, "axes.titleweight": "bold", "legend.frameon": False,
})

METHODS = ["BFS", "Dijkstra", "A*"]
COLOR = {"BFS": "#257de0", "Dijkstra": "#f47230", "A*": "#00b894"}
MARK = {"BFS": "o", "Dijkstra": "s", "A*": "^"}
LABEL = {"BFS": "BFS", "Dijkstra": "다익스트라", "A*": "A*"}


def load(name):
    with open(os.path.join(RES, name)) as f:
        return list(csv.DictReader(f))


def med(xs):
    return statistics.median(xs)


def q(xs, p):
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def group(rows, key, val):
    d = defaultdict(list)
    for r in rows:
        d[(r["method"], key(r))].append(float(r[val]))
    return d


def fit_slope(xs, ys):
    lx = [math.log(x) for x in xs]
    ly = [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  ->", os.path.relpath(os.path.join(FIG, name), ROOT))


def line(ax, xs, ys, m, lo=None, hi=None, label=None):
    ax.plot(xs, ys, color=COLOR[m], marker=MARK[m], markersize=6, linewidth=2,
            label=label or LABEL[m], markeredgecolor="white", markeredgewidth=1)
    if lo is not None:
        ax.fill_between(xs, lo, hi, color=COLOR[m], alpha=0.15, linewidth=0)


summary = {}


# ------------------------------------------------------------------ 실험 1
def plot_growth():
    rows = load("growth.csv")
    Ns = sorted({int(r["N"]) for r in rows})
    V = {N: med([float(r["V_open"]) for r in rows if int(r["N"]) == N]) for N in Ns}
    slopes = {}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, val, title, ylab in ((axes[0], "time_ms", "실행 시간 (로그-로그)", "시간 (ms)"),
                                 (axes[1], "expanded", "확장 노드 수 (로그-로그)", "확장 노드 수")):
        d = group(rows, lambda r: int(r["N"]), val)
        for m in METHODS:
            xs = [V[N] for N in Ns]
            ys = [med(d[(m, N)]) for N in Ns]
            s = fit_slope(xs, ys)
            slopes[(m, val)] = s
            line(ax, xs, ys, m, label=f"{LABEL[m]}  (기울기 {s:.2f})")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("통과 가능한 칸 수 V")
        ax.set_ylabel(ylab)
        ax.set_title(title)
        ax.legend(fontsize=9)
    save(fig, "growth.png")

    # 확장 노드 1개당 시간
    d_t = group(rows, lambda r: int(r["N"]), "time_ms")
    d_e = group(rows, lambda r: int(r["N"]), "expanded")
    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    for m in METHODS:
        ys = [1000 * med([t / e for t, e in zip(d_t[(m, N)], d_e[(m, N)])]) for N in Ns]
        line(ax, Ns, ys, m)
    ax.set_xscale("log", base=2)
    ax.set_xticks(Ns, [str(n) for n in Ns])
    ax.set_xlabel("격자 한 변 N")
    ax.set_ylabel("확장 노드 1개당 시간 (µs)")
    ax.set_title("노드 하나를 처리하는 비용")
    ax.set_ylim(bottom=0)
    ax.legend()
    save(fig, "per_node.png")

    tab = []
    for N in Ns:
        row = {"N": N, "V": int(V[N])}
        for m in METHODS:
            row[m + "_t"] = med(d_t[(m, N)])
            row[m + "_e"] = med(d_e[(m, N)])
            row[m + "_us"] = 1000 * med([t / e for t, e in zip(d_t[(m, N)], d_e[(m, N)])])
        tab.append(row)
    summary["growth"] = tab
    summary["slopes"] = slopes


def plot_memory():
    rows = load("memory.csv")
    Ns = sorted({int(r["N"]) for r in rows})
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, val, title, ylab in ((axes[0], "peak_kib", "피크 메모리 (tracemalloc)", "MiB"),
                                 (axes[1], "max_frontier", "open 집합 최대 크기", "원소 수")):
        for m in METHODS:
            ys = [float(r[val]) for N in Ns for r in rows if r["method"] == m and int(r["N"]) == N]
            if val == "peak_kib":
                ys = [y / 1024 for y in ys]
            line(ax, Ns, ys, m)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(Ns, [str(n) for n in Ns])
        ax.set_xlabel("격자 한 변 N")
        ax.set_ylabel(ylab)
        ax.set_title(title)
        ax.legend()
    save(fig, "memory.png")
    summary["memory"] = rows


# ------------------------------------------------------------------ 실험 2
def plot_density():
    rows = load("density.csv")
    ps = sorted({float(r["param"]) for r in rows})
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, val, title, ylab in ((axes[0], "time_ms", "실행 시간", "시간 (ms, 중앙값)"),
                                 (axes[1], "expanded", "확장 노드 수", "확장 노드 수 (중앙값)")):
        d = group(rows, lambda r: float(r["param"]), val)
        for m in METHODS:
            ys = [med(d[(m, p)]) for p in ps]
            lo = [q(d[(m, p)], 0.25) for p in ps]
            hi = [q(d[(m, p)], 0.75) for p in ps]
            line(ax, [p * 100 for p in ps], ys, m, lo, hi)
        ax.set_xlabel("장애물 비율 (%)")
        ax.set_ylabel(ylab)
        ax.set_title(title + "  (N = 256, 50쌍, 띠 = 사분위 범위)")
        ax.set_ylim(bottom=0)
        ax.legend()
    save(fig, "density.png")

    # A* / 다익스트라 확장 비율
    pair = defaultdict(dict)
    for r in rows:
        pair[(float(r["param"]), r["pair"])][r["method"]] = float(r["expanded"])
    tab = []
    for p in ps:
        rat = [v["A*"] / v["Dijkstra"] for (pp, _), v in pair.items() if pp == p]
        d_t = group(rows, lambda r: float(r["param"]), "time_ms")
        d_e = group(rows, lambda r: float(r["param"]), "expanded")
        tab.append(dict(p=p, ratio=med(rat),
                        **{m + "_t": med(d_t[(m, p)]) for m in METHODS},
                        **{m + "_e": med(d_e[(m, p)]) for m in METHODS}))
    summary["density"] = tab


# ------------------------------------------------------------------ 실험 3
def plot_weighted():
    rows = load("weighted.csv")
    ks = sorted({int(r["param"]) for r in rows})
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    ax = axes[0]
    d = group(rows, lambda r: int(r["param"]), "cost_ratio")
    data = [d[("BFS", k)] for k in ks]
    bp = ax.boxplot(data, positions=range(len(ks)), widths=0.5, patch_artist=True,
                    medianprops=dict(color="#0b0b0b", linewidth=1.5), showfliers=True,
                    flierprops=dict(marker="o", markersize=3, markerfacecolor=COLOR["BFS"],
                                    markeredgecolor="none", alpha=0.6))
    for b in bp["boxes"]:
        b.set_facecolor(COLOR["BFS"] + "55")
        b.set_edgecolor(COLOR["BFS"])
    ax.axhline(1.0, color="#474747", linewidth=1, linestyle="--")
    ax.text(len(ks) - 0.6, 1.012, "최적 = 1.0", va="bottom", ha="right", fontsize=9, color="#474747")
    ax.set_xticks(range(len(ks)), [f"1~{k}" for k in ks])
    ax.set_xlabel("칸 비용 범위")
    ax.set_ylabel("BFS 경로 비용 / 최적 비용")
    ax.set_title("BFS 경로의 품질 (다익스트라·A*는 항상 1.0)")

    ax = axes[1]
    for val, m in (("expanded", "Dijkstra"), ("expanded", "A*"), ("expanded", "BFS")):
        dd = group(rows, lambda r: int(r["param"]), val)
        line(ax, ks, [med(dd[(m, k)]) for k in ks], m)
    ax.set_xlabel("칸 비용 상한 k")
    ax.set_ylabel("확장 노드 수 (중앙값)")
    ax.set_title("가중치가 커질수록 A*의 이점이 줄어듦")
    ax.set_ylim(bottom=0)
    ax.set_xticks(ks)
    ax.legend()
    save(fig, "weighted.png")

    pair = defaultdict(dict)
    for r in rows:
        pair[(int(r["param"]), r["pair"])][r["method"]] = r
    tab = []
    dt = group(rows, lambda r: int(r["param"]), "time_ms")
    de = group(rows, lambda r: int(r["param"]), "expanded")
    for k in ks:
        ratios = [float(v["BFS"]["cost_ratio"]) for (kk, _), v in pair.items() if kk == k]
        er = [float(v["A*"]["expanded"]) / float(v["Dijkstra"]["expanded"]) for (kk, _), v in pair.items() if kk == k]
        tab.append(dict(k=k, bfs_med=med(ratios), bfs_max=max(ratios),
                        bfs_opt=sum(1 for x in ratios if x == 1.0) / len(ratios),
                        ratio=med(er),
                        **{m + "_t": med(dt[(m, k)]) for m in METHODS},
                        **{m + "_e": med(de[(m, k)]) for m in METHODS}))
    summary["weighted"] = tab


# ------------------------------------------------------------------ 실험 4
def plot_adversarial():
    rows = load("adversarial.csv")
    cats = [("open", "빈 지도\n(256, 50쌍)"), ("maze", "미로\n(257, 50쌍)")]
    ut = sorted({int(r["N"]) for r in rows if r["map"] == "utrap"})
    for n in ut:
        cats.append((f"utrap_nowall:{n}", f"벽 없음\n({n})"))
        cats.append((f"utrap:{n}", f"U자 함정\n({n})"))

    def sel(key, m):
        if ":" in key:
            mp, n = key.split(":")
            return [r for r in rows if r["map"] == mp and int(r["N"]) == int(n) and r["method"] == m]
        return [r for r in rows if r["map"] == key and r["method"] == m]

    fig, axes = plt.subplots(2, 1, figsize=(10, 6.6))
    w = 0.26
    for ax, val, ylab, title in ((axes[0], "expanded", "확장 노드 수 / 통과 칸 수",
                                  "지도 전체 중 확장한 비율"),
                                 (axes[1], "time_ms", "시간 (ms, 중앙값)", "실행 시간")):
        for i, m in enumerate(METHODS):
            ys = []
            for key, _ in cats:
                rs = sel(key, m)
                if val == "expanded":
                    ys.append(med([float(r["expanded"]) / float(r["V_open"]) for r in rs]))
                else:
                    ys.append(med([float(r["time_ms"]) for r in rs]))
            xs = [j + (i - 1) * (w + 0.02) for j in range(len(cats))]
            ax.bar(xs, ys, width=w, color=COLOR[m], label=LABEL[m], edgecolor="white", linewidth=1)
            if val == "expanded" and m == "A*":
                for x, y in zip(xs, ys):
                    ax.text(x, y + 0.015, f"{y:.3f}" if y < 0.1 else f"{y:.2f}",
                            ha="center", va="bottom", fontsize=7.5, color="#333333")
        ax.set_xticks(range(len(cats)), [c for _, c in cats], fontsize=9)
        ax.set_ylabel(ylab)
        ax.set_title(title)
        if val == "time_ms":
            ax.set_yscale("log")
        ax.legend(ncol=3, loc="upper left")
    save(fig, "adversarial.png")

    tab = []
    for key, labeltxt in cats:
        row = {"case": labeltxt.replace("\n", " ")}
        for m in METHODS:
            rs = sel(key, m)
            row[m + "_e"] = med([float(r["expanded"]) for r in rs])
            row[m + "_f"] = med([float(r["expanded"]) / float(r["V_open"]) for r in rs])
            row[m + "_t"] = med([float(r["time_ms"]) for r in rs])
            row[m + "_c"] = med([float(r["cost_ratio"]) for r in rs])
        tab.append(row)
    summary["adversarial"] = tab


# ------------------------------------------------------------------ 실험 5
def plot_small():
    rows = load("small.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    tab = []
    for ax, mp, title in ((axes[0], "open", "빈 지도 (모서리 → 모서리)"),
                          (axes[1], "maze", "미로 (모서리 → 모서리)")):
        Ns = sorted({int(r["N"]) for r in rows if r["map"] == mp})
        for m in METHODS:
            ys = [float(r["time_ms"]) * 1000 for N in Ns for r in rows
                  if r["map"] == mp and int(r["N"]) == N and r["method"] == m]
            line(ax, Ns, ys, m)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(Ns, [str(n) for n in Ns])
        ax.set_xlabel("격자 한 변 N")
        ax.set_ylabel("시간 (µs, 200회 중앙값)")
        ax.set_title(title)
        ax.legend()
        for N in Ns:
            row = {"map": mp, "N": N}
            for r in rows:
                if r["map"] == mp and int(r["N"]) == N:
                    row[r["method"] + "_us"] = float(r["time_ms"]) * 1000
                    row[r["method"] + "_e"] = int(r["expanded"])
            tab.append(row)
    save(fig, "small.png")
    summary["small"] = tab


# ------------------------------------------------------------------ 탐색 영역 그림
def plot_explored():
    """같은 지도에서 세 방식이 확장한 칸을 칠한다.
    Grid.neighbors() 는 확장할 때마다 정확히 한 번 불리므로, 그 호출을 기록하면
    알고리즘 코드를 고치지 않고도 확장한 칸을 얻을 수 있다."""
    import sys
    sys.path.insert(0, os.path.join(ROOT, "src"))
    import numpy as np
    import maps
    from astar import astar
    from bfs import bfs
    from dijkstra import dijkstra
    from grid import Grid

    class Recording(Grid):
        __slots__ = ("seen",)

        def neighbors(self, i):
            self.seen.append(i)
            return Grid.neighbors(self, i)

    def rec(g):
        r = Recording(g.W, g.H, g.cost)
        r.seen = []
        return r

    cases = []
    g = maps.weighted_terrain(96, 5, seed=7, p=0.15)
    s, t = g.idx(10, 8), g.idx(80, 86)
    cases.append(("가중치 지형 (1~5, 장애물 15%)", g, s, t))
    g, s, t = maps.u_trap(96)
    cases.append(("U자 함정", g, s, t))

    fig, axes = plt.subplots(len(cases), 3, figsize=(10, 3.5 * len(cases)))
    for row, (title, g, s, t) in enumerate(cases):
        for col, fn in enumerate((bfs, dijkstra, astar)):
            rg = rec(g)
            r = fn(rg, s, t)
            img = np.ones((g.H, g.W, 3))
            cost = np.array(g.cost).reshape(g.H, g.W)
            shade = 1 - 0.07 * np.clip(cost - 1, 0, 9)
            img[...] = shade[..., None]
            img[cost == 0] = (0.62, 0.62, 0.65)
            color = np.array(matplotlib.colors.to_rgb(COLOR[r.name]))
            for i in rg.seen:
                rr, cc = divmod(i, g.W)
                img[rr, cc] = 0.55 * img[rr, cc] + 0.45 * color
            for i in r.path:
                rr, cc = divmod(i, g.W)
                img[rr, cc] = (0.05, 0.05, 0.05)
            ax = axes[row][col]
            ax.imshow(img, interpolation="nearest")
            for i, mk in ((s, "o"), (t, "*")):
                rr, cc = divmod(i, g.W)
                ax.plot(cc, rr, mk, color="#ec4647", markersize=9, markeredgecolor="white")
            ax.set_xticks([])
            ax.set_yticks([])
            ax.grid(False)
            ax.set_title(f"{LABEL[r.name]} — 확장 {r.expanded:,} · 비용 {r.cost}", fontsize=10)
            if col == 0:
                ax.set_ylabel(title, fontsize=10)
    fig.text(0.5, -0.01, "색칠 = 확장한 칸 · 검은 선 = 찾은 경로 · 회색 = 장애물 · ● 출발 ★ 도착 · 지형은 비용이 클수록 어둡게",
             ha="center", fontsize=9, color="#474747")
    save(fig, "explored.png")


def write_summary():
    import json
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump({k: (v if k != "slopes" else {f"{a}|{b}": s for (a, b), s in v.items()})
                   for k, v in summary.items()}, f, ensure_ascii=False, indent=1)
    print("  -> results/summary.json")


if __name__ == "__main__":
    for fn in (plot_growth, plot_memory, plot_density, plot_weighted, plot_adversarial,
               plot_small, plot_explored):
        try:
            fn()
        except FileNotFoundError as e:
            print("  건너뜀:", e)
    write_summary()
