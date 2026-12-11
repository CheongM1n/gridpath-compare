"""너비 우선 탐색 (BFS).

큐(FIFO)로 출발 칸에서 가까운 칸부터 한 겹씩 넓혀 간다.
칸의 비용을 보지 않으므로 '칸 수'가 가장 적은 경로를 찾는다.
가중치가 모두 같으면 최적, 다르면 최적이 아닐 수 있다.

시간 O(V + E), 공간 O(V).
"""

from collections import deque

from grid import Result, reconstruct


def bfs(grid, start, goal):
    n = grid.W * grid.H
    parent = [-1] * n
    seen = bytearray(n)
    seen[start] = 1
    q = deque([start])
    res = Result("BFS", pushed=1, max_frontier=1)
    neighbors = grid.neighbors

    while q:
        u = q.popleft()
        res.expanded += 1
        if u == goal:
            break
        for v in neighbors(u):
            if not seen[v]:
                seen[v] = 1
                parent[v] = u
                q.append(v)
                res.pushed += 1
        if len(q) > res.max_frontier:
            res.max_frontier = len(q)

    res.path = reconstruct(parent, start, goal)
    res.cost = grid.path_cost(res.path) if res.path else -1
    return res
