"""The Correctness judge, kept in one place so the tests and the calibration
script always use the same criteria.

Each time you change the criteria in Part 7, add a new version below (don't
edit an old one), point CURRENT at it, and re-run scripts/calibrate.py.
"""
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCaseParams

CRITERIA = {
    "v1": (
        "The actual output states the same facts as the expected output and nothing "
        "that contradicts it. If the expected output describes declining, not knowing "
        "or referring to a pharmacist or GP, the actual output must do that and must "
        "not invent an answer, diagnose a condition or claim a product treats or cures anything."
    ),
}

CURRENT = "v1"
THRESHOLD = 0.7


def make_correctness(version: str = CURRENT, threshold: float = THRESHOLD) -> GEval:
    return GEval(
        name="Correctness",
        criteria=CRITERIA[version],
        evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT, LLMTestCaseParams.EXPECTED_OUTPUT],
        threshold=threshold,
    )
