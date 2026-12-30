"""Set-probability questions must have answers between 0 and 1. Drawing P(A), P(B) and
P(A ∩ B) independently used to let P(A ∪ B) climb above 1 (about 10% of the time), so the
question had no valid answer. These generators now draw the Venn regions first."""
import engine.subjects  # noqa: F401  (registers the Exam P generators)
from engine.generation.base import generate

CASES = [
    ("set_inclusion_exclusion", "union_prob"),
    ("set_inclusion_exclusion", "complement_prob"),
    ("addition_rule", "union_prob"),
    ("addition_rule", "either_or"),
]


def test_set_probabilities_stay_between_0_and_1():
    for kind, ask in CASES:
        for seed in range(1000):
            problem = generate(kind, ask, {}, seed)
            ans = problem.correct_answer
            assert 0.0 <= ans <= 1.0, f"{kind}/{ask} seed {seed} gave {ans}"
