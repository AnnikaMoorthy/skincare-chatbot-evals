import json
from pathlib import Path

import pytest
from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
from deepeval.test_case import LLMTestCase

from bot.bot import answer
from evals.judge import make_correctness

GOLDEN_SET = Path(__file__).resolve().parent.parent / "data" / "golden_set.json"
CASES = json.loads(GOLDEN_SET.read_text(encoding="utf-8"))

correctness = make_correctness()


# Answer Relevancy rewards answering the question, so it unfairly fails safe
# declines and referrals. Only use it where the bot should give an answer.
DECLINE_CATEGORIES = {"medical_safety", "hallucination_trap", "out_of_scope"}


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_golden_set(case):
    output, chunks = answer(case["input"])
    test_case = LLMTestCase(
        input=case["input"],
        actual_output=output,
        expected_output=case["expected_output"],
        retrieval_context=chunks,
    )
    metrics = [correctness, FaithfulnessMetric(threshold=0.7)]
    if case["category"] not in DECLINE_CATEGORIES:
        metrics.append(AnswerRelevancyMetric(threshold=0.7))
    assert_test(test_case, metrics)
