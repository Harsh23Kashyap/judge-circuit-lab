import itertools
import sys
import unittest
from functools import lru_cache
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from beliefs import StateSpace, ambiguity_joints, state_beliefs
from dp import ABSTAIN, STOP, replay, solve


def recursive_reference(joints, weights, penalty, costs, observed, order=None, reject=None):
    """Direct conditional sums and recursive search, without vectorized state tables."""
    judges = len(observed)
    patterns = list(itertools.product([0, 1], repeat=judges))
    models = []
    for joint in joints:
        models.append({(label, pattern): float(joint[label, sum(bit << j for j, bit in enumerate(pattern))])
                       for label in [0, 1] for pattern in patterns})

    @lru_cache(None)
    def visit(state):
        distributions = []
        for model in models:
            compatible = {key: p for key, p in model.items() if all(a is None or a == bit for a, bit in zip(state, key[1]))}
            mass = sum(compatible.values())
            distributions.append({key: p / mass for key, p in compatible.items()})
        risks = [max(sum(p * weights[label] for (label, _), p in distribution.items() if label != prediction)
                     for distribution in distributions) for prediction in [0, 1]]
        prediction = 1 if risks[1] < risks[0] - 1e-12 else 0
        best, action = risks[prediction], STOP
        if reject is not None and reject < best - 1e-12:
            best, action = reject, ABSTAIN
        unasked = [j for j, answer in enumerate(state) if answer is None]
        if order is not None:
            unasked = [next((j for j in order if state[j] is None), -1)]
            unasked = [j for j in unasked if j >= 0]
        for judge in unasked:
            children = []
            for answer in [0, 1]:
                child = list(state)
                child[judge] = answer
                children.append(visit(tuple(child))[0])
            worst = max(sum(p * children[pattern[judge]] for (_, pattern), p in distribution.items())
                        for distribution in distributions)
            value = worst + penalty * costs[judge]
            if value < best - 1e-12:
                best, action = value, judge
        return best, action, prediction

    return visit(tuple(observed))


class BellmanTests(unittest.TestCase):
    def test_vectorized_matches_independent_recursive_search(self):
        rng = np.random.default_rng(39)
        for judges in [1, 2, 3]:
            space = StateSpace(judges)
            joints = rng.dirichlet(np.ones(2 ** (judges + 1)), size=4).reshape(4, 1, 2, 2 ** judges)
            post, next_one = state_beliefs(joints, space)
            weights = np.array([[.8, 1.3]])
            costs = np.linspace(.7, 1.3, judges)
            for order in [None, list(range(judges - 1, -1, -1))]:
                for reject in [None, .25]:
                    for penalty in [0, .03, .3]:
                        policy = solve(space, post, next_one, weights, [penalty], costs, order, reject)
                        for code, digits in enumerate(space.digits):
                            observed = [None if digit == 2 else int(digit) for digit in digits]
                            value, action, prediction = recursive_reference(joints[:, 0], weights[0], penalty, costs, observed, order, reject)
                            self.assertAlmostEqual(policy['values'][0, 0, code], value, places=10)
                            self.assertEqual(int(policy['actions'][0, 0, code]), action)
                            self.assertEqual(int(policy['prediction'][0, code]), prediction)

    def test_constant_no_query_limit_and_stopping_ties(self):
        space = StateSpace(2)
        joint = np.full((1, 2, 4), 1 / 8)
        post, next_one = state_beliefs(joint, space)
        policy = solve(space, post, next_one, np.ones((1, 2)), [0, np.inf], np.ones(2))
        self.assertTrue(np.all(policy['actions'][:, :, space.root] == STOP))
        self.assertTrue(np.all(policy['prediction'][:, space.root] == 0))

    def test_nominal_is_inside_the_ambiguity_set(self):
        rng = np.random.default_rng(1)
        nominal = rng.dirichlet(np.ones(8)).reshape(1, 2, 4)
        bootstrap = rng.dirichlet(np.ones(8), size=3).reshape(3, 1, 2, 4)
        for gamma in [.25, .5, 1]:
            ambiguous = ambiguity_joints(nominal, bootstrap, gamma)
            self.assertTrue(np.array_equal(ambiguous[0], nominal))
            self.assertTrue(np.allclose(ambiguous.sum(axis=(-2, -1)), 1))

    def test_replay_does_not_observe_an_unrequested_judge(self):
        space = StateSpace(2)
        joint = np.full((1, 2, 4), 1e-9)
        for truth in [0, 1]:
            for second in [0, 1]:
                joint[0, truth, truth + 2 * second] += .25
        joint /= joint.sum(axis=(-2, -1), keepdims=True)
        post, next_one = state_beliefs(joint, space)
        policy = solve(space, post, next_one, np.ones((1, 2)), [.01], np.ones(2))
        answers = []
        for hidden in [0, 1]:
            seen = []
            def reveal(judge):
                seen.append(judge)
                return [0, hidden][judge]
            result = replay(policy, 0, 0, reveal, space)
            self.assertEqual(seen, [0])
            answers.append(result)
        self.assertEqual(answers[0], answers[1])

    def test_invalid_cost_and_verdict_fail_closed(self):
        space = StateSpace(1)
        post, nu = state_beliefs(np.ones((1, 2, 2)) / 4, space)
        with self.assertRaises(ValueError):
            solve(space, post, nu, np.ones((1, 2)), [.01], [0])
        policy = solve(space, post, nu, np.ones((1, 2)), [.01], [1])
        policy['actions'][0, 0, space.root] = 0
        with self.assertRaises(ValueError):
            replay(policy, 0, 0, lambda judge: 2, space)

    def test_duplicate_judge_is_not_counted_as_independent_evidence(self):
        space = StateSpace(2)
        joint = np.full((1, 2, 4), 1e-9)
        joint[0, 0, 0] += .45
        joint[0, 1, 0] += .05
        joint[0, 0, 3] += .05
        joint[0, 1, 3] += .45
        joint /= joint.sum()
        post, next_one = state_beliefs(joint, space)
        policy = solve(space, post, next_one, np.ones((1, 2)), [.01], np.ones(2))
        for answer in [0, 1]:
            output = replay(policy, 0, 0, lambda judge: answer, space)
            self.assertEqual(output['path'], [0])
            self.assertEqual(output['prediction'], answer)
            self.assertAlmostEqual(output['posterior'], .9 if answer else .1, places=7)


if __name__ == '__main__':
    unittest.main()
