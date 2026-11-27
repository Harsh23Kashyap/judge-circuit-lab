import unittest
import numpy as np
from src.metrics import balanced, measure, group_differences, reweighted_mixtures
from src.study import choose


class MetricTests(unittest.TestCase):
    def setUp(self):
        self.rows = [{'group': str(i), 'task': task, 'label': i % 2, 'difficulty': 'easy' if i < 40 else 'hard',
                      'generator': 'a' if i % 4 < 2 else 'b'} for i in range(80) for task in ['a', 'b']]
        self.good = [{'prediction': row['label'], 'posterior': row['label'], 'cost': 1, 'path': [0]} for row in self.rows]
        self.bad = [{**out, 'prediction': 1 - out['prediction'], 'cost': 2} for out in self.good]

    def test_missing_reference_class_is_undefined(self):
        self.assertIsNone(balanced([0, 0], [0, 0]))

    def test_abstention_coverage_and_utility_stay_separate(self):
        outputs = [{**out, 'prediction': -1} if i % 2 else out for i, out in enumerate(self.good)]
        result = measure(self.rows, outputs, ['a', 'b'], np.ones((2, 2)))
        self.assertEqual(result['coverage'], .5)
        self.assertEqual(result['retained_accuracy'], 1)
        self.assertEqual(result['correct_retained_fraction'], .5)
        self.assertEqual(result['weighted_loss_with_abstention'], .125)
        self.assertIsNone(result['macro_balanced_accuracy'])

    def test_paired_group_bootstrap_preserves_exact_difference(self):
        result = group_differences(self.rows, self.bad, self.good, ['a', 'b'], samples=30)
        for key in ['macro_balanced_accuracy', 'worst_eligible_difficulty_ba']:
            self.assertEqual(result[key]['lower_95'], 1)
            self.assertEqual(result[key]['upper_95'], 1)
        self.assertEqual(result['mean_cost']['lower_95'], -1)

    def test_development_budget_is_enforced_before_score(self):
        candidates = [{'development_macro_ba': .9, 'development_mean_cost': 2.01, 'development_weighted_loss': .1, 'gamma': 0, 'lambda': 0},
                      {'development_macro_ba': .8, 'development_mean_cost': 1.9, 'development_weighted_loss': .2, 'gamma': 0, 'lambda': .1}]
        self.assertEqual(choose(candidates, 2, False)['development_macro_ba'], .8)

    def test_reweighting_reports_observed_mixture_without_refit(self):
        values = reweighted_mixtures(self.rows, self.good, ['a', 'b'])
        self.assertEqual(len(values), 4)
        self.assertTrue(all(abs(item['mean_cost'] - 1) < 1e-12 and item['macro_balanced_accuracy'] == 1 for item in values))


if __name__ == '__main__':
    unittest.main()
