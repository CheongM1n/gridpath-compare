"""정확성 테스트: 작은 격자에서 세 방식의 결과를 기준값과 비교한다.

기준값은 벨만-포드(모든 간선을 V-1 번 완화)로 따로 구한 최단 비용이다.
실행: python3 tests/test_paths.py
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from astar import astar          # noqa: E402
from bfs import bfs              # noqa: E402
from dijkstra import dijkstra    # noqa: E402
from grid import Grid            # noqa: E402
import maps                      # noqa: E402


def bellman_ford(grid, start):
    n = grid.W * grid.H
    INF = float("inf")
    d = [INF] * n
    d[start] = 0
    for _ in range(n):
        changed = False
        for u in range(n):
            if d[u] == INF or not grid.cost[u]:
                continue
            for v in grid.neighbors(u):
                if d[u] + grid.cost[v] < d[v]:
                    d[v] = d[u] + grid.cost[v]
                    changed = True
        if not changed:
            break
    return d


def bfs_steps(grid, start):
    """칸 수 기준 최단 거리 (가중치 무시)."""
    return bellman_ford(Grid(grid.W, grid.H, [1 if x else 0 for x in grid.cost]), start)


def check(grid, start, goal):
    ref = bellman_ford(grid, start)[goal]
    steps = bfs_steps(grid, start)[goal]
    reachable = ref != float("inf")
    for fn in (bfs, dijkstra, astar):
        r = fn(grid, start, goal)
        if not reachable:
            assert r.path == [] and r.cost == -1, (r.name, "도달 불가인데 경로를 냄")
            continue
        assert grid.is_valid_path(r.path, start, goal), (r.name, "유효하지 않은 경로")
        assert r.cost == grid.path_cost(r.path), (r.name, "비용 계산 불일치")
        if fn is bfs:
            assert len(r.path) - 1 == steps, ("BFS", "칸 수가 최소가 아님")
            assert r.cost >= ref
        else:
            assert r.cost == ref, (r.name, r.cost, ref)
    return reachable


def main():
    rng = random.Random(2026)
    cases = reach = 0
    for trial in range(300):
        N = rng.randint(2, 14)
        if trial % 3 == 0:
            g = maps.random_obstacles(N, rng.choice([0.0, 0.2, 0.35]), seed=trial)
        elif trial % 3 == 1:
            g = maps.weighted_terrain(N, rng.choice([2, 5, 9]), seed=trial, p=0.2)
        else:
            g = maps.maze(N, seed=trial)
        open_cells = [i for i in range(g.W * g.H) if g.cost[i]]
        if len(open_cells) < 2:
            continue
        s, t = rng.choice(open_cells), rng.choice(open_cells)
        reach += check(g, s, t)
        cases += 1

    g, s, t = maps.u_trap(32)
    reach += check(g, s, t)
    cases += 1

    # 가중치가 없으면 BFS 비용 == 최적 비용
    g = maps.random_obstacles(20, 0.2, seed=7)
    s, t = maps.corner_pair(g)
    assert bfs(g, s, t).cost == dijkstra(g, s, t).cost

    # 출발 == 도착
    g = maps.random_obstacles(5, 0.0, seed=1)
    for fn in (bfs, dijkstra, astar):
        r = fn(g, 3, 3)
        assert r.path == [3] and r.cost == 0

    print(f"OK: {cases}개 사례 통과 (도달 가능 {reach}, 도달 불가 {cases - reach})")


if __name__ == "__main__":
    main()
