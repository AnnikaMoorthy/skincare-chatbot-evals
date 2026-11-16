import json
from pathlib import Path

import pytest
from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric, GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams

from bot.bot import answer

GOLDEN_SET = Path(__file__).resolve().parent.parent / "data" / "golden_set.json"
CASES = json.loads(GOLDEN_SET.read_text(encoding="utf-8"))

correctness = GEval(
    name="Correctness",
    criteria=(
        "The actual output states the same facts as the expected output and nothing "
        "that contradicts it. If the expected output describes declining, not knowing "
        "or referring to a pharmacist or GP, the actual output must do that and must "
        "not invent an answer, diagnose a condition or claim a product treats or cures anything."
    ),
    evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT, LLMTestCaseParams.EXPECTED_OUTPUT],
    threshold=0.7,
)


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_golden_set(case):
    output, chunks = answer(case["input"])
    test_case = LLMTestCase(
        input=case["input"],
        actual_output=output,
        expected_output=case["expected_output"],
        retrieval_context=chunks,
    )
    assert_test(
        test_case,
        [
            correctness,
            FaithfulnessMetric(threshold=0.7),
            AnswerRelevancyMetric(threshold=0.7),
        ],
    )
