# 격자 지도 위 최단 경로 탐색 비교 — BFS · 다익스트라 · A*

2026-2 고급알고리즘 개인프로젝트 · 2026193206 채청민

장애물과 지형 비용이 있는 2차원 격자에서 출발 칸부터 도착 칸까지의 최단 경로를
세 방식으로 찾고, **실행 시간 · 확장 노드 수 · 메모리 · 경로 품질**을 같은 조건에서 비교한다.

- 보고서: [`report/REPORT.md`](report/REPORT.md) (제출본은 `report/REPORT.pdf`)
- 결과 원자료: [`results/`](results/) (CSV, 측정 환경)
- 그래프: [`report/figures/`](report/figures/)
- 다른 환경(macOS, Apple Silicon)에서 다시 잰 결과: [`results/macos-arm64/`](results/macos-arm64/)

## 준비물

Python 3.10 이상. 알고리즘과 측정 코드는 **표준 라이브러리만** 쓴다.
그래프를 다시 그릴 때만 `matplotlib`, `numpy` 가 필요하다.

```sh
pip install -r requirements.txt
```

## 돌려 보기

```sh
make test     # 정확성 테스트 (벨만-포드 기준값과 비교, 약 300개 사례)
make quick    # 작은 설정으로 실험 전체를 빠르게 확인 (수 초)
make bench    # 보고서에 쓴 전체 실험 (약 6분) -> results/*.csv
make plot     # 그래프 -> report/figures/*.png, 요약 -> results/summary.json
make all      # test + bench + plot
python3 bench/tiebreak.py   # 보조 실험: A* 동점 처리 효과
python3 tools/compare_env.py results results/macos-arm64   # 두 환경 결과 대조
```

`make` 가 없으면 같은 명령을 직접 친다.

```sh
python3 tests/test_paths.py
python3 bench/run.py            # --quick, --only growth density ... 도 가능
python3 tools/plot.py
```

한 쌍만 직접 돌려 보려면:

```sh
cd src
python3 -c "
import maps; from bfs import bfs; from dijkstra import dijkstra; from astar import astar
g = maps.weighted_terrain(128, 5, seed=1, p=0.1)
s, t = maps.corner_pair(g)
for f in (bfs, dijkstra, astar):
    r = f(g, s, t); print(r.name, r.cost, r.expanded, r.max_frontier)
"
```

## 파일 구성

```
src/
  grid.py        격자 표현, 공통 neighbors(), 결과 구조체 Result
  bfs.py         너비 우선 탐색 (collections.deque)
  dijkstra.py    다익스트라 (heapq, 지연 삭제, 조기 종료)
  astar.py       A* (맨해튼 거리 x 최소 칸 비용, f 동점은 h 작은 쪽 우선)
  maps.py        지도 생성기 (무작위 장애물, 가중치 지형, 미로, U자 함정)와 쌍 선택
tests/
  test_paths.py  정확성 테스트
bench/
  run.py         측정 하네스 (실험 1~5)
tools/
  plot.py        그래프와 요약 표
  compare_env.py 두 측정 환경의 결과 대조
results/         측정 결과 CSV, environment.txt
report/          보고서 (REPORT.md, REPORT.pdf), figures/
```

## 입력 데이터

실험에 쓴 지도는 모두 `src/maps.py` 가 **고정된 시드**로 만든다.
`bench/run.py` 를 다시 돌리면 같은 지도와 같은 (출발, 도착) 쌍이 다시 만들어지므로
별도의 데이터 파일은 두지 않는다. 시간 값은 기계마다 다르지만 확장 노드 수, 경로 비용,
open 집합 크기는 어느 기계에서든 똑같이 나온다.

| 실험 | 지도 | 크기 | 쌍 | 반복 |
| --- | --- | --- | --- | --- |
| 1 크기 증가 | 무작위 장애물 20% | N = 64 ~ 1024 | 모서리 → 모서리, 지도 5개 | 5회 |
| 1-b 메모리 | 위와 같음 | N = 64 ~ 1024 | 지도 1개 | 1회 (tracemalloc) |
| 2 장애물 비율 | 무작위 장애물 0 ~ 40% | N = 256 | 무작위 50쌍 | 5회 |
| 3 지형 가중치 | 칸 비용 1..k, 장애물 10% | N = 256 | 무작위 50쌍 | 5회 |
| 4 치우친 입력 | 빈 지도, 미로, U자 함정 | 256 / 257 / 128 ~ 512 | 50쌍 또는 고정 1쌍 | 5회 |
| 5 작은 입력 | 빈 지도, 미로 | N = 8 ~ 128 | 모서리 → 모서리 | 200회 |

## 출처

세 알고리즘은 교과서적인 형태를 직접 구현했다. 외부 코드는 가져오지 않았다.
참고 자료와 AI 사용 내역은 보고서 8장에 적었다.
