"""RAG 검색 단계 평가 스크립트 (표준 라이브러리만 사용).

입력 JSONL 한 줄 예시:
  {"query": "...", "relevant": ["d1", "d3"], "retrieved": ["d3", "d7", "d1"]}

  relevant  : 정답 문서(청크) ID 목록
  retrieved : 검색기가 반환한 ID 목록 (순위순)

사용법:
  python rag_eval.py data.jsonl --k 1 3 5
"""
import argparse
import json
import math


def precision_at_k(relevant, retrieved, k):
    top = retrieved[:k]
    return len(set(top) & set(relevant)) / k if k else 0.0


def recall_at_k(relevant, retrieved, k):
    if not relevant:
        return 0.0
    return len(set(retrieved[:k]) & set(relevant)) / len(set(relevant))


def f1_at_k(relevant, retrieved, k):
    p = precision_at_k(relevant, retrieved, k)
    r = recall_at_k(relevant, retrieved, k)
    return 2 * p * r / (p + r) if p + r else 0.0


def hit_rate_at_k(relevant, retrieved, k):
    return float(bool(set(retrieved[:k]) & set(relevant)))


def reciprocal_rank(relevant, retrieved):
    rel = set(relevant)
    for i, doc in enumerate(retrieved, 1):
        if doc in rel:
            return 1.0 / i
    return 0.0


def ndcg_at_k(relevant, retrieved, k):
    rel = set(relevant)
    dcg = sum(1.0 / math.log2(i + 1) for i, d in enumerate(retrieved[:k], 1) if d in rel)
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(rel), k) + 1))
    return dcg / ideal if ideal else 0.0


def evaluate(examples, ks):
    """질의별 점수를 평균 내어 반환."""
    totals = {}

    def add(name, value):
        totals.setdefault(name, []).append(value)

    for ex in examples:
        rel, ret = ex["relevant"], ex["retrieved"]
        add("MRR", reciprocal_rank(rel, ret))
        for k in ks:
            add(f"Precision@{k}", precision_at_k(rel, ret, k))
            add(f"Recall@{k}", recall_at_k(rel, ret, k))
            add(f"F1@{k}", f1_at_k(rel, ret, k))
            add(f"HitRate@{k}", hit_rate_at_k(rel, ret, k))
            add(f"nDCG@{k}", ndcg_at_k(rel, ret, k))
    return {name: sum(v) / len(v) for name, v in totals.items()}


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    parser = argparse.ArgumentParser(description="RAG 검색 평가")
    parser.add_argument("path", help="평가 데이터 JSONL")
    parser.add_argument("--k", type=int, nargs="+", default=[1, 3, 5])
    args = parser.parse_args()

    examples = load_jsonl(args.path)
    if not examples:
        raise SystemExit("데이터가 비어 있습니다.")
    scores = evaluate(examples, args.k)
    print(f"질의 수: {len(examples)}")
    for name, value in scores.items():
        print(f"{name:<14} {value:.4f}")


if __name__ == "__main__":
    main()
