"""격자 지도 표현과 공통 도구.

칸은 평탄한 인덱스 i = r * W + c 로 다룬다.
cost[i] == 0 이면 장애물(통과 불가), cost[i] >= 1 이면 그 칸에 들어갈 때 드는 비용이다.
세 알고리즘은 모두 이 모듈의 neighbors() 를 똑같이 불러 쓰므로,
이웃 생성 비용은 세 방식에 동일하게 들어간다.
"""

from dataclasses import dataclass, field


class Grid:
    __slots__ = ("W", "H", "cost", "min_cost")

    def __init__(self, W, H, cost):
        assert len(cost) == W * H
        self.W = W
        self.H = H
        self.cost = cost
        passable = [x for x in cost if x > 0]
        self.min_cost = min(passable) if passable else 1

    def neighbors(self, i):
        """상하좌우 4방향 이웃 중 통과 가능한 칸의 인덱스 목록."""
        W, cost = self.W, self.cost
        r, c = divmod(i, W)
        out = []
        if r > 0 and cost[i - W]:
            out.append(i - W)
        if r < self.H - 1 and cost[i + W]:
            out.append(i + W)
        if c > 0 and cost[i - 1]:
            out.append(i - 1)
        if c < W - 1 and cost[i + 1]:
            out.append(i + 1)
        return out

    def rc(self, i):
        return divmod(i, self.W)

    def idx(self, r, c):
        return r * self.W + c

    def path_cost(self, path):
        """경로의 총비용: 출발 칸을 뺀 모든 칸의 진입 비용 합."""
        return sum(self.cost[i] for i in path[1:])

    def is_valid_path(self, path, start, goal):
        if not path or path[0] != start or path[-1] != goal:
            return False
        for a, b in zip(path, path[1:]):
            if b not in self.neighbors(a):
                return False
        return True


@dataclass
class Result:
    """한 번의 탐색 결과와 측정 카운터."""
    name: str
    path: list = field(default_factory=list)   # 출발~도착 칸 인덱스, 못 찾으면 []
    cost: int = -1                              # 경로 총비용, 못 찾으면 -1
    expanded: int = 0                           # 큐/힙에서 꺼내 처리한 칸 수
    pushed: int = 0                             # 큐/힙에 넣은 횟수
    max_frontier: int = 0                       # open 집합(큐/힙)의 최대 길이


def reconstruct(parent, start, goal):
    if goal != start and parent[goal] == -1:
        return []
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    path.reverse()
    return path
