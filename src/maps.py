"""실험용 격자 지도 생성기. 모든 생성기는 seed 를 받아 같은 지도를 다시 만든다.

- random_obstacles : 칸마다 확률 p 로 장애물
- weighted_terrain : 장애물 비율 p, 통과 칸의 비용은 1..k 균등 무작위
- maze             : 재귀 백트래킹(반복문 구현)으로 만든 완전 미로 (통로 폭 1)
- u_trap           : 출발점 앞을 가로막는 커다란 U자 벽 (휴리스틱을 속이는 지도)
"""

import random
from collections import deque

from grid import Grid


def random_obstacles(N, p, seed):
    rng = random.Random(seed)
    cost = [0 if rng.random() < p else 1 for _ in range(N * N)]
    return Grid(N, N, cost)


def weighted_terrain(N, k, seed, p=0.0):
    rng = random.Random(seed)
    cost = [0 if (p and rng.random() < p) else rng.randint(1, k) for _ in range(N * N)]
    return Grid(N, N, cost)


def maze(N, seed):
    """N 은 홀수로 맞춘다. 짝수 좌표(행, 열 모두)가 방, 그 사이가 벽."""
    if N % 2 == 0:
        N += 1
    rng = random.Random(seed)
    cost = [0] * (N * N)
    start = (0, 0)
    cost[0] = 1
    stack = [start]
    while stack:
        r, c = stack[-1]
        nbrs = [(r + dr, c + dc, r + dr // 2, c + dc // 2)
                for dr, dc in ((2, 0), (-2, 0), (0, 2), (0, -2))
                if 0 <= r + dr < N and 0 <= c + dc < N and cost[(r + dr) * N + c + dc] == 0]
        if not nbrs:
            stack.pop()
            continue
        nr, nc, wr, wc = rng.choice(nbrs)
        cost[wr * N + wc] = 1
        cost[nr * N + nc] = 1
        stack.append((nr, nc))
    return Grid(N, N, cost)


def u_trap(N):
    """왼쪽 가운데에서 출발해 오른쪽 가운데로 가는 지도.
    출발점을 오른쪽이 막힌 U자(⊃ 모양) 벽이 감싸 직진하면 막다른 곳에 갇힌다.
    반환: (grid, start, goal)
    """
    cost = [1] * (N * N)
    mid = N // 2
    left, right = N // 8, N // 2          # U 의 가로 범위
    top, bot = N // 4, 3 * N // 4         # U 의 세로 범위
    for r in range(top, bot + 1):
        cost[r * N + right] = 0           # 오른쪽 세로 벽 (도착 방향을 막음)
    for c in range(left, right + 1):
        cost[top * N + c] = 0             # 위 가로 벽
        cost[bot * N + c] = 0             # 아래 가로 벽
    g = Grid(N, N, cost)
    start = g.idx(mid, (left + right) // 2)   # U 안쪽
    goal = g.idx(mid, N - 1 - N // 16)
    return g, start, goal


def reachable_set(grid, start):
    seen = bytearray(grid.W * grid.H)
    seen[start] = 1
    q = deque([start])
    while q:
        u = q.popleft()
        for v in grid.neighbors(u):
            if not seen[v]:
                seen[v] = 1
                q.append(v)
    return seen


def random_pairs(grid, count, seed, min_dist=None):
    """같은 연결 요소 안에서 (출발, 도착) 쌍을 고른다.
    가장 큰 연결 요소에서 뽑아 도달 불가능한 쌍이 없게 한다."""
    rng = random.Random(seed)
    n = grid.W * grid.H
    comp = [-1] * n
    best, best_size = -1, 0
    cid = 0
    for s in range(n):
        if grid.cost[s] and comp[s] == -1:
            size = 0
            comp[s] = cid
            q = deque([s])
            while q:
                u = q.popleft()
                size += 1
                for v in grid.neighbors(u):
                    if comp[v] == -1:
                        comp[v] = cid
                        q.append(v)
            if size > best_size:
                best, best_size = cid, size
            cid += 1
    cells = [i for i in range(n) if comp[i] == best]
    if min_dist is None:
        min_dist = grid.W // 4
    pairs = []
    while len(pairs) < count:
        a, b = rng.choice(cells), rng.choice(cells)
        (ar, ac), (br, bc) = grid.rc(a), grid.rc(b)
        if abs(ar - br) + abs(ac - bc) >= min_dist:
            pairs.append((a, b))
    return pairs


def corner_pair(grid):
    """좌상단과 우하단에 가장 가까운 통과 가능 칸 (같은 연결 요소 보장)."""
    N = grid.W
    s = next(i for i in range(N * N) if grid.cost[i])
    reach = reachable_set(grid, s)
    g = next(i for i in range(N * N - 1, -1, -1) if reach[i])
    return s, g
