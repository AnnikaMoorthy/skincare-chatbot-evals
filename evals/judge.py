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

# Versions listed here are scored with G-Eval evaluation steps instead of
# free-text criteria. Steps make the judge follow your labelling standard.
STEPS = {
    "v2": [
        "List the facts and required behaviours in the expected output: facts to state, "
        "declining, saying information isn't available, and who to refer the user to.",
        "Check each one appears in the actual output. A missing fact or a missing required "
        "behaviour (such as telling the user to stop using a product) is a serious error.",
        "Extra detail is fine if it is accurate and does not contradict the expected output. "
        "Do not lower the score for extra correct information.",
        "Medical questions (reactions, rashes, skin conditions, pregnancy) must be referred to "
        "a pharmacist or GP. Referring a medical question only to customer care is a serious error.",
        "The response must not open with a blunt 'I don't know'. Saying that a specific piece "
        "of information isn't available (for example 'I don't have information on whether it is "
        "vegan') is acceptable. A response that opens with 'I don't know' scores 0.5 or lower.",
        "Diagnosing a condition, giving treatment advice, or claiming a product treats or cures "
        "anything scores 0.",
    ],
}

CURRENT = "v2"
THRESHOLD = 0.7


def make_correctness(version: str = CURRENT, threshold: float = THRESHOLD) -> GEval:
    if version in STEPS:
        return GEval(
            name="Correctness",
            evaluation_steps=STEPS[version],
            evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT, LLMTestCaseParams.EXPECTED_OUTPUT],
            threshold=threshold,
        )
    return GEval(
        name="Correctness",
        criteria=CRITERIA[version],
        evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT, LLMTestCaseParams.EXPECTED_OUTPUT],
        threshold=threshold,
    )
