"""측정 하네스: 다섯 실험을 돌려 results/*.csv 를 만든다.

실행: python3 bench/run.py            (전체, 약 6분)
      python3 bench/run.py --quick    (크기·반복을 줄인 빠른 확인용)

공정성
- 세 방식 모두 같은 Grid 객체, 같은 neighbors() 함수, 같은 (출발, 도착) 쌍을 쓴다.
- 시간은 time.perf_counter 로 탐색 함수 호출만 잰다. 지도 생성·쌍 선택은 재지 않는다.
- 잴 때는 gc 를 끄고, 같은 조합을 REPS 번 돌려 중앙값을 쓴다.
- 세 방식을 도는 순서를 반복마다 돌려(rotate) 순서에 따른 캐시 효과를 섞는다.
- 메모리는 tracemalloc 의 피크로 따로 한 번 잰다 (tracemalloc 이 시간을 느리게 하므로 분리).
"""

import argparse
import csv
import gc
import os
import platform
import statistics
import sys
import time
import tracemalloc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from astar import astar          # noqa: E402
from bfs import bfs              # noqa: E402
from dijkstra import dijkstra    # noqa: E402
import maps                      # noqa: E402

METHODS = [("BFS", bfs), ("Dijkstra", dijkstra), ("A*", astar)]
OUT = os.path.join(ROOT, "results")

FIELDS = ["exp", "map", "N", "param", "seed", "pair", "method",
          "time_ms", "expanded", "pushed", "max_frontier",
          "cost", "opt_cost", "cost_ratio", "path_len", "V_open"]


def time_call(fn, grid, s, t):
    gc.collect()
    gc.disable()
    t0 = time.perf_counter()
    r = fn(grid, s, t)
    dt = time.perf_counter() - t0
    gc.enable()
    return r, dt * 1000.0


def measure_pair(grid, s, t, reps):
    """세 방식을 reps 번씩 돌려 (이름 -> (결과, 중앙값 ms)) 를 돌려준다."""
    times = {name: [] for name, _ in METHODS}
    last = {}
    for k in range(reps):
        order = METHODS[k % 3:] + METHODS[:k % 3]
        for name, fn in order:
            r, ms = time_call(fn, grid, s, t)
            times[name].append(ms)
            last[name] = r
    return {name: (last[name], statistics.median(times[name])) for name, _ in METHODS}


def rows_for(exp, mapname, N, param, seed, pair_id, grid, s, t, reps):
    out = []
    res = measure_pair(grid, s, t, reps)
    opt = res["Dijkstra"][0].cost
    V = sum(1 for x in grid.cost if x)
    for name, _ in METHODS:
        r, ms = res[name]
        out.append(dict(exp=exp, map=mapname, N=N, param=param, seed=seed, pair=pair_id,
                        method=name, time_ms=round(ms, 4), expanded=r.expanded,
                        pushed=r.pushed, max_frontier=r.max_frontier, cost=r.cost,
                        opt_cost=opt, cost_ratio=round(r.cost / opt, 5) if opt > 0 else 1.0,
                        path_len=len(r.path), V_open=V))
    return out


def write(name, rows, fields=FIELDS):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"  -> {os.path.relpath(path, ROOT)} ({len(rows)}행)")


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ---------------------------------------------------------------- 실험 1
def exp_growth(cfg):
    """크기를 키우며: 무작위 장애물 20%, 좌상단 -> 우하단, 지도 시드 여러 개."""
    log("실험 1: 크기 증가")
    rows = []
    for N in cfg["sizes"]:
        for seed in range(cfg["growth_seeds"]):
            g = maps.random_obstacles(N, 0.2, seed=1000 + seed)
            s, t = maps.corner_pair(g)
            rows += rows_for("growth", "random20", N, 0.2, seed, 0, g, s, t, cfg["reps"])
        log(f"  N={N} 완료")
    write("growth.csv", rows)


def exp_memory(cfg):
    """tracemalloc 피크 메모리 (실험 1과 같은 지도, 시드 0, 1회)."""
    log("실험 1-b: 피크 메모리")
    rows = []
    for N in cfg["sizes"]:
        g = maps.random_obstacles(N, 0.2, seed=1000)
        s, t = maps.corner_pair(g)
        for name, fn in METHODS:
            gc.collect()
            tracemalloc.start()
            r = fn(g, s, t)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            rows.append(dict(N=N, method=name, peak_kib=round(peak / 1024, 1),
                             max_frontier=r.max_frontier, expanded=r.expanded))
    write("memory.csv", rows, ["N", "method", "peak_kib", "max_frontier", "expanded"])


# ---------------------------------------------------------------- 실험 2
def exp_density(cfg):
    """장애물 비율: N=256, 가중치 없음, 무작위 쌍."""
    log("실험 2: 장애물 비율")
    rows = []
    N = cfg["N_mid"]
    for p in (0.0, 0.1, 0.2, 0.3, 0.35, 0.4):
        g = maps.random_obstacles(N, p, seed=2000)
        for j, (s, t) in enumerate(maps.random_pairs(g, cfg["pairs"], seed=2001)):
            rows += rows_for("density", "random", N, p, 2000, j, g, s, t, cfg["reps"])
        log(f"  p={p} 완료")
    write("density.csv", rows)


# ---------------------------------------------------------------- 실험 3
def exp_weighted(cfg):
    """지형 가중치: 칸 비용 1..k, 장애물 10%, N=256."""
    log("실험 3: 지형 가중치")
    rows = []
    N = cfg["N_mid"]
    for k in (1, 2, 3, 5, 9):
        g = maps.weighted_terrain(N, k, seed=3000, p=0.1)
        for j, (s, t) in enumerate(maps.random_pairs(g, cfg["pairs"], seed=3001)):
            rows += rows_for("weighted", "terrain", N, k, 3000, j, g, s, t, cfg["reps"])
        log(f"  k={k} 완료")
    write("weighted.csv", rows)


# ---------------------------------------------------------------- 실험 4
def exp_adversarial(cfg):
    """휴리스틱을 속이는 지도: 미로, U자 함정. 비교용으로 빈 지도도 같이 잰다."""
    log("실험 4: 치우친 입력 (미로 · U자 · 빈 지도)")
    rows = []
    N = cfg["N_mid"]
    g = maps.maze(N + 1, seed=4000)          # 257 x 257
    for j, (s, t) in enumerate(maps.random_pairs(g, cfg["pairs"], seed=4001)):
        rows += rows_for("adversarial", "maze", g.W, 0, 4000, j, g, s, t, cfg["reps"])
    g = maps.random_obstacles(N, 0.0, seed=4002)
    for j, (s, t) in enumerate(maps.random_pairs(g, cfg["pairs"], seed=4003)):
        rows += rows_for("adversarial", "open", N, 0, 4002, j, g, s, t, cfg["reps"])
    for n in cfg["utrap_sizes"]:
        g, s, t = maps.u_trap(n)
        rows += rows_for("adversarial", "utrap", n, 0, 0, 0, g, s, t, cfg["reps"])
        # 같은 출발·도착을 벽 없는 지도에서: U자가 있을 때와 없을 때 비교
        g0 = maps.random_obstacles(n, 0.0, seed=0)
        rows += rows_for("adversarial", "utrap_nowall", n, 0, 0, 0, g0, s, t, cfg["reps"])
    log("  완료")
    write("adversarial.csv", rows)


# ---------------------------------------------------------------- 실험 5
def exp_small(cfg):
    """작은 입력: 빈 지도와 미로에서 N 을 작게, 반복을 많이 해서 상수 비용을 본다."""
    log("실험 5: 작은 입력")
    rows = []
    for mapname in ("open", "maze"):
        for N in (8, 16, 32, 64, 128):
            g = maps.random_obstacles(N, 0.0, seed=5000) if mapname == "open" else maps.maze(N + 1, seed=5000)
            s, t = maps.corner_pair(g)
            rows += rows_for("small", mapname, g.W, 0, 5000, 0, g, s, t, cfg["small_reps"])
    log("  완료")
    write("small.csv", rows)


def env_info():
    info = {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or "unknown",
    }
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    info["cpu"] = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    info["cpu_count"] = os.cpu_count()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "environment.txt"), "w") as f:
        for k, v in info.items():
            f.write(f"{k}: {v}\n")
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="작은 설정으로 빠르게 확인")
    ap.add_argument("--only", nargs="*", help="growth memory density weighted adversarial small")
    a = ap.parse_args()
    if a.quick:
        cfg = dict(sizes=[32, 64, 128], growth_seeds=2, reps=2, N_mid=64, pairs=5,
                   utrap_sizes=[64, 128], small_reps=20)
    else:
        cfg = dict(sizes=[64, 128, 256, 512, 1024], growth_seeds=5, reps=5, N_mid=256,
                   pairs=50, utrap_sizes=[128, 256, 512], small_reps=200)
    print("환경:", env_info())
    jobs = dict(growth=exp_growth, memory=exp_memory, density=exp_density,
                weighted=exp_weighted, adversarial=exp_adversarial, small=exp_small)
    for name in (a.only or jobs):
        jobs[name](cfg)


if __name__ == "__main__":
    main()
