"""A* 탐색.

f(n) = g(n) + h(n) 이 가장 작은 칸부터 확장한다.
h(n) = 맨해튼 거리 x 지도의 최소 칸 비용 이므로 실제 남은 비용을 넘지 않는다(admissible),
그리고 한 칸 움직일 때 h 가 최대 min_cost 만큼만 변하므로 일관적(consistent)이다.
따라서 다익스트라와 같은 지연 삭제 + closed 집합으로 최적 경로를 보장한다.

f 가 같으면 h 가 작은(도착에 가까운) 칸을 먼저 꺼낸다(동점 처리).
h 를 0 으로 두면 다익스트라와 똑같이 동작한다.

최악 시간 O((V + E) log V), 공간 O(V).
"""

import heapq

from grid import Result, reconstruct

INF = float("inf")


def astar(grid, start, goal, weight=1):
    n = grid.W * grid.H
    W = grid.W
    cost = grid.cost
    hmul = grid.min_cost * weight
    gr, gc = divmod(goal, W)

    def h(i):
        r, c = divmod(i, W)
        return (abs(r - gr) + abs(c - gc)) * hmul

    g = [INF] * n
    parent = [-1] * n
    closed = bytearray(n)
    g[start] = 0
    h0 = h(start)
    heap = [(h0, h0, start)]
    res = Result("A*", pushed=1, max_frontier=1)
    neighbors = grid.neighbors
    push, pop = heapq.heappush, heapq.heappop

    while heap:
        _, _, u = pop(heap)
        if closed[u]:
            continue
        closed[u] = 1
        res.expanded += 1
        if u == goal:
            break
        gu = g[u]
        for v in neighbors(u):
            nd = gu + cost[v]
            if nd < g[v]:
                g[v] = nd
                parent[v] = u
                hv = h(v)
                push(heap, (nd + hv, hv, v))
                res.pushed += 1
        if len(heap) > res.max_frontier:
            res.max_frontier = len(heap)

    res.path = reconstruct(parent, start, goal)
    res.cost = g[goal] if res.path else -1
    return res
