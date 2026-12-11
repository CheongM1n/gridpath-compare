"""두 측정 환경의 결과를 대조한다.

기계와 무관해야 하는 값(확장 노드 수, 넣은 횟수, open 최대 크기, 경로 비용, 경로 길이)이
행마다 같은지 확인하고, 실행 시간의 비율(B / A)을 실험·방식별 중앙값으로 보인다.

실행: python3 tools/compare_env.py results results/macos-arm64
"""

import csv
import os
import statistics
import sys

DET = ["expanded", "pushed", "max_frontier", "cost", "opt_cost", "path_len", "V_open"]
KEY = ["exp", "map", "N", "param", "seed", "pair", "method"]


def load(d, name):
    with open(os.path.join(d, name)) as f:
        return {tuple(r[k] for k in KEY): r for r in csv.DictReader(f)}


def main(a_dir, b_dir):
    rows = mismatch = 0
    ratio = {}
    for name in ("growth", "density", "weighted", "adversarial", "small"):
        a, b = load(a_dir, name + ".csv"), load(b_dir, name + ".csv")
        if a.keys() != b.keys():
            print(f"{name}: 행 구성이 다름")
            mismatch += 1
            continue
        for k in a:
            rows += 1
            if any(a[k][c] != b[k][c] for c in DET):
                mismatch += 1
            ratio.setdefault((name, k[-1]), []).append(float(b[k]["time_ms"]) / float(a[k]["time_ms"]))
    print(f"대조한 행 {rows}개, 결정적 값이 다른 행 {mismatch}개")
    print("실행 시간 비율 (B / A, 중앙값)")
    for (name, m), v in sorted(ratio.items()):
        print(f"  {name:12s} {m:9s} {statistics.median(v):.2f}")
    return mismatch


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "results"
    b = sys.argv[2] if len(sys.argv) > 2 else "results/macos-arm64"
    sys.exit(1 if main(a, b) else 0)
