"""Paso 5: medir las tres búsquedas con la clave de respuestas."""
import json

from config import ROOT, TOP_K
from search import SearchIndex, load_chunks

EVAL_PATH = ROOT / "eval_set.json"
RESULTS_PATH = ROOT / "results" / "eval_results.json"
METHODS = ["bm25", "dense", "hybrid"]


# ---------- Métricas para una pregunta ----------

def recall_at_k(found: list[str], expected: list[str], k: int = TOP_K) -> float:
    """Qué parte de los chunks correctos está entre los k primeros."""
    return len(set(found[:k]) & set(expected)) / len(expected)


def precision_at_k(found: list[str], expected: list[str], k: int = TOP_K) -> float:
    """Qué parte de los k primeros es correcta. Con 1 chunk correcto, el máximo es 1/k."""
    return len(set(found[:k]) & set(expected)) / k


def reciprocal_rank(found: list[str], expected: list[str], k: int = TOP_K) -> float:
    """1 / posición del primer acierto (1 = primero, 0,5 = segundo...). 0 si no está en el top k."""
    for position, chunk_id in enumerate(found[:k], start=1):
        if chunk_id in expected:
            return 1 / position
    return 0.0


def first_hit(found: list[str], expected: list[str]) -> int | None:
    """Posición del primer acierto en toda la lista, para comparar métodos pregunta a pregunta."""
    return next((i for i, cid in enumerate(found, start=1) if cid in expected), None)


def mean(values: list[float]) -> float:
    return round(sum(values) / len(values), 3) if values else 0.0


# ---------- Evaluación completa ----------

def evaluate(index: SearchIndex, questions: list[dict]) -> dict:
    searches = {"bm25": index.bm25_search, "dense": index.dense_search, "hybrid": index.hybrid_search}
    total = len(index.chunks)
    per_question, leaks, unanswerable = [], 0, []

    for q in questions:
        results = {m: [cid for cid, _ in searches[m](q["question"], q["role"], total)] for m in METHODS}

        # Permisos: ningún método puede devolver un chunk que el rol no ve.
        allowed = {c["chunk_id"] for c in index.chunks if q["role"] in c["allowed_roles"]}
        leaks += sum(cid not in allowed for m in METHODS for cid in results[m])

        top_cosine = round(searches["dense"](q["question"], q["role"], 1)[0][1], 3)
        if not q["expected"]:
            unanswerable.append({"id": q["id"], "kind": q["kind"], "top_cosine": top_cosine})
            continue

        row = {"id": q["id"], "kind": q["kind"], "question": q["question"], "top_cosine": top_cosine}
        for m in METHODS:
            row[m] = {
                "recall": recall_at_k(results[m], q["expected"]),
                "precision": precision_at_k(results[m], q["expected"]),
                "rr": reciprocal_rank(results[m], q["expected"]),
                "first_hit": first_hit(results[m], q["expected"]),
            }
        per_question.append(row)

    def summary(rows):
        return {
            m: {
                f"recall@{TOP_K}": mean([r[m]["recall"] for r in rows]),
                "mrr": mean([r[m]["rr"] for r in rows]),
                f"precision@{TOP_K}": mean([r[m]["precision"] for r in rows]),
            }
            for m in METHODS
        }

    kinds = sorted({r["kind"] for r in per_question})
    return {
        "k": TOP_K,
        "answerable_questions": len(per_question),
        "overall": summary(per_question),
        "by_kind": {kind: summary([r for r in per_question if r["kind"] == kind]) for kind in kinds},
        "permission_leaks": leaks,
        "unanswerable": unanswerable,
        "per_question": per_question,
    }


def print_report(report: dict) -> None:
    k = report["k"]
    print(f"\nResultados sobre {report['answerable_questions']} preguntas con respuesta (k = {k})\n")
    print(f"{'método':<8} {'Recall@' + str(k):>9} {'MRR':>6} {'Prec@' + str(k):>7}")
    for m, s in report["overall"].items():
        print(f"{m:<8} {s[f'recall@{k}']:>9} {s['mrr']:>6} {s[f'precision@{k}']:>7}")

    print("\nMRR por tipo de pregunta")
    print(f"{'tipo':<11} " + " ".join(f"{m:>7}" for m in METHODS))
    for kind, s in report["by_kind"].items():
        print(f"{kind:<11} " + " ".join(f"{s[m]['mrr']:>7}" for m in METHODS))

    print("\nPosición del primer acierto por pregunta (— = no aparece)")
    print(f"{'id':<4} {'tipo':<11} {'bm25':>5} {'dense':>6} {'hybrid':>7}  coseno")
    for r in report["per_question"]:
        cells = [str(r[m]["first_hit"] or "—") for m in METHODS]
        print(f"{r['id']:<4} {r['kind']:<11} {cells[0]:>5} {cells[1]:>6} {cells[2]:>7}  {r['top_cosine']}")

    print(f"\nChunks prohibidos devueltos: {report['permission_leaks']}")
    print("Preguntas sin respuesta (coseno del mejor resultado):")
    for u in report["unanswerable"]:
        print(f"  {u['id']} {u['kind']:<10} {u['top_cosine']}")


if __name__ == "__main__":
    questions = json.loads(EVAL_PATH.read_text(encoding="utf-8"))
    report = evaluate(SearchIndex(load_chunks()), questions)
    RESULTS_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print_report(report)
    print(f"\nGuardado en {RESULTS_PATH.relative_to(ROOT)}")