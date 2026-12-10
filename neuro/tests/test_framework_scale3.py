import unittest

from kontexa.frameworks import (
    AnalysisEvidence, AnalysisFrameworkError, AnalysisStage, plan_analysis,
)


class KontexaFrameworkScaleTests(unittest.TestCase):
    def test_structural_semantic_and_editorial_layers_compose(self):
        stages = (
            AnalysisStage("shield", "structural",
                          provides=("document.protected.v1",)),
            AnalysisStage("signals", "semantic", dependencies=("shield",),
                          requires=("document.protected.v1",),
                          provides=("semantic.signals.v1",)),
            AnalysisStage("editor", "editorial", dependencies=("signals",),
                          requires=("semantic.signals.v1",),
                          provides=("editorial.review.v1",)),
        )
        plan = plan_analysis(stages, ("editor",))
        self.assertEqual(plan.ordered_stages, ("shield", "signals", "editor"))
        self.assertTrue(plan.review_required)
        self.assertFalse(plan.source_mutation)
        self.assertFalse(plan.publication)

    def test_publication_and_source_mutation_are_not_analysis_effects(self):
        with self.assertRaisesRegex(AnalysisFrameworkError, "unsafe"):
            plan_analysis(
                (AnalysisStage("publish", "editorial", effects=("publish",)),),
                ("publish",),
            )

    def test_evidence_is_separate_from_model_judgement(self):
        evidence = AnalysisEvidence()
        evidence.record("shield", True)
        evidence.record("signals", True)
        self.assertTrue(evidence.ready_for_editorial_review)
        evidence.record("editor", False, "human approval pending")
        self.assertFalse(evidence.ready_for_editorial_review)
        self.assertEqual(evidence.stages_run, 3)


if __name__ == "__main__":
    unittest.main()
