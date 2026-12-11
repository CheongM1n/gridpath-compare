"""다익스트라 (Dijkstra).

누적 비용 g(n) 이 가장 작은 칸을 이진 힙(heapq)에서 꺼내 확장하고,
이웃의 비용을 완화(relax)한다. 음이 아닌 가중치에서 최적 경로를 보장한다.

힙에서 원소를 지우는 대신 '오래된 항목은 꺼낼 때 버리는' 지연 삭제(lazy deletion)를 쓴다.
도착 칸을 꺼내는 순간 멈춘다(조기 종료).

시간 O((V + E) log V), 공간 O(V).
"""

import heapq

from grid import Result, reconstruct

INF = float("inf")


def dijkstra(grid, start, goal):
    n = grid.W * grid.H
    cost = grid.cost
    g = [INF] * n
    parent = [-1] * n
    closed = bytearray(n)
    g[start] = 0
    heap = [(0, start)]
    res = Result("Dijkstra", pushed=1, max_frontier=1)
    neighbors = grid.neighbors
    push, pop = heapq.heappush, heapq.heappop

    while heap:
        d, u = pop(heap)
        if closed[u]:          # 지연 삭제: 이미 확정된 칸의 낡은 항목
            continue
        closed[u] = 1
        res.expanded += 1
        if u == goal:
            break
        for v in neighbors(u):
            nd = d + cost[v]
            if nd < g[v]:
                g[v] = nd
                parent[v] = u
                push(heap, (nd, v))
                res.pushed += 1
        if len(heap) > res.max_frontier:
            res.max_frontier = len(heap)

    res.path = reconstruct(parent, start, goal)
    res.cost = g[goal] if res.path else -1
    return res
