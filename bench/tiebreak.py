"""보조 실험: A*의 동점 처리가 확장 노드 수에 주는 영향.

src/astar.py 는 힙 키를 (f, h, v) 로 두어 f 가 같으면 h 가 작은 칸을 먼저 꺼낸다.
여기서는 키를 (f, v) 로 바꾼(동점을 칸 번호로 가르는) 판과 비교한다.
실행: python3 bench/tiebreak.py
"""

import heapq
import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import maps                 # noqa: E402
from astar import astar     # noqa: E402


def astar_no_tiebreak(grid, start, goal):
    W = grid.W
    gr, gc = divmod(goal, W)
    cost = grid.cost
    h = lambda i: (abs(i // W - gr) + abs(i % W - gc)) * grid.min_cost   # noqa: E731
    g = [float("inf")] * (W * grid.H)
    closed = bytearray(W * grid.H)
    g[start] = 0
    heap = [(h(start), start)]
    expanded = 0
    while heap:
        _, u = heapq.heappop(heap)
        if closed[u]:
            continue
        closed[u] = 1
        expanded += 1
        if u == goal:
            break
        for v in grid.neighbors(u):
            nd = g[u] + cost[v]
            if nd < g[v]:
                g[v] = nd
                heapq.heappush(heap, (nd + h(v), v))
    return expanded, g[goal]


def main():
    print("장애물  동점처리O  동점처리X  (확장 노드 수 중앙값, N=256, 50쌍 — 실험 2와 같은 지도·쌍)")
    for p in (0.0, 0.2):
        g = maps.random_obstacles(256, p, seed=2000)
        pairs = maps.random_pairs(g, 50, seed=2001)
        a, b = [], []
        for s, t in pairs:
            r = astar(g, s, t)
            e, c = astar_no_tiebreak(g, s, t)
            assert c == r.cost
            a.append(r.expanded)
            b.append(e)
        print(f"{p * 100:5.0f}%  {statistics.median(a):9.1f}  {statistics.median(b):9.1f}")


if __name__ == "__main__":
    main()
