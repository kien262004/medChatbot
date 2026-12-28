"""Offline unit tests for medChatbot (no external API keys or ML weights required)."""

import unittest

from evaluation.metrics import compute_mean_metrics, mrr, precision_at_k, recall_at_k
from query.core.structure import (
    AnswerQuery,
    EvalAnswer,
    FinalAnswer,
    QueryPlan,
    RouteQuery,
    SplitQuery,
)


class TestEvaluationMetrics(unittest.TestCase):
    def test_recall_precision_mrr(self):
        retrieved = [10, 20, 30, 40, 50]
        relevant = [20, 50, 99]

        self.assertAlmostEqual(recall_at_k(retrieved, relevant), 2 / 3)
        self.assertAlmostEqual(precision_at_k(retrieved, relevant), 2 / 5)
        self.assertAlmostEqual(mrr(retrieved, relevant), 0.5)

    def test_empty_inputs(self):
        self.assertEqual(recall_at_k([1, 2], []), 0.0)
        self.assertEqual(precision_at_k([], [1, 2]), 0.0)
        self.assertEqual(mrr([1, 2], [3]), 0.0)

    def test_compute_mean_metrics(self):
        sample_results = [
            {
                "retrieval": {"recall@k": 1.0, "precision@k": 0.4, "mrr": 1.0},
                "context_relevance": 0.8,
                "faithfulness": 0.9,
                "correctness": 5,
            },
            {
                "retrieval": {"recall@k": 0.5, "precision@k": 0.2, "mrr": 0.5},
                "context_relevance": 0.6,
                "faithfulness": 0.7,
                "correctness": 3,
            },
        ]
        means = compute_mean_metrics(sample_results)
        self.assertEqual(means["recall@k"], 0.75)
        self.assertEqual(means["precision@k"], 0.3)
        self.assertEqual(means["mrr"], 0.75)
        self.assertEqual(means["context_relevance"], 0.7)
        self.assertEqual(means["faithfulness"], 0.8)
        self.assertEqual(means["correctness"], 4.0)


class TestPydanticSchemas(unittest.TestCase):
    def test_core_schemas(self):
        route = RouteQuery(datasource="medical_knowledge", reasoning="drug dosage")
        self.assertEqual(route.datasource, "medical_knowledge")

        ans = AnswerQuery(answer="Uống sau ăn", source="Qdrant")
        self.assertEqual(ans.source, "Qdrant")

        split = SplitQuery(queries=["q1", "q2"], reasoning="two parts")
        self.assertEqual(len(split.queries), 2)

        ev = EvalAnswer(is_satisfactory=True, score=0.9, reasoning="good", should_retry=False)
        self.assertTrue(ev.is_satisfactory)

        final = FinalAnswer(answer="Done", sources=["s1"], confidence=0.85)
        self.assertEqual(final.confidence, 0.85)

        plan = QueryPlan(sql="SELECT * FROM inventory", need_chart=False)
        self.assertFalse(plan.need_chart)


if __name__ == "__main__":
    unittest.main()
