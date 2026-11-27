"""Fit on training, select on development, then replay the frozen test requests."""
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.beliefs import StateSpace, group_counts, smoothed, choose_alpha, bootstrap_joints, class_weights, state_beliefs, ambiguity_joints
from src.dp import solve, replay
from src.metrics import balanced, measure, group_differences, reweighted_mixtures

TASKS = ['tool_selection', 'query_coverage']
BUDGETS = [0, .5, 1, 2, 3, 5, 7]
LAMBDAS = np.r_[0, np.geomspace(1e-4, 1, 31), np.inf]
GAMMAS = [.25, .5, 1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay_rows(policy, rows, point, space):
    outputs = []
    for row in rows:
        # The policy only receives task and this callback; labels remain outside replay().
        output = replay(policy, TASKS.index(row['task']), point,
                        lambda judge: row['answers'][judge], space)
        outputs.append(output)
    return outputs


def development_scores(rows, outputs, weights):
    task_scores = [balanced([row['label'] for row in rows if row['task'] == task],
                            [out['prediction'] for row, out in zip(rows, outputs) if row['task'] == task])
                   for task in TASKS]
    cost = float(np.mean([out['cost'] for out in outputs]))
    loss = float(np.mean([.25 if out['prediction'] < 0 else
                          weights[TASKS.index(row['task']), row['label']] * (out['prediction'] != row['label'])
                          for row, out in zip(rows, outputs)]))
    return float(np.mean(task_scores)), cost, loss


def choose(candidates, budget, selective):
    feasible = [item for item in candidates if item['development_mean_cost'] <= budget + 1e-12]
    if not feasible:
        raise ValueError('No zero-cost candidate was available')
    return min(feasible, key=lambda item: (
        item['development_weighted_loss'] if selective else -item['development_macro_ba'],
        item['development_mean_cost'], item['gamma'], -item['lambda']))


def simple_outputs(rows, indices, training_joint, weights, threshold=0):
    outputs = []
    for row in rows:
        task = TASKS.index(row['task'])
        if indices:
            votes = [row['answers'][judge] for judge in indices]
            probability = sum(votes) / len(votes)
            prediction = int(probability > .5)
            confidence = max(probability, 1 - probability)
        else:
            probability = float(training_joint[task, 1].sum())
            prediction = int(weights[task, 0] * (1 - probability) < weights[task, 1] * probability - 1e-12)
            confidence = max(probability, 1 - probability)
        outputs.append({'prediction': prediction if confidence >= threshold else -1,
                        'posterior': probability, 'cost': len(indices), 'path': list(indices), 'state': None})
    return outputs


def run():
    started = time.perf_counter()
    frozen = (ROOT / 'protocol-freeze.sha256').read_text()
    for filename in ['derived/frozen-ids.json', 'derived/paired-rows.json']:
        if f'{digest(ROOT / filename)}  {filename}' not in frozen:
            raise ValueError('Acquired IDs and paired rows must be hash-frozen before fitting')
    data = json.loads((ROOT / 'derived/paired-rows.json').read_text())
    rows = data['rows']
    splits = {name: [row for row in rows if row['split'] == name] for name in ['train', 'development', 'test']}
    for left in splits:
        for right in splits:
            if left < right and {r['group'] for r in splits[left]} & {r['group'] for r in splits[right]}:
                raise ValueError('A base group crosses splits')
    train, development, test = (splits[name] for name in ['train', 'development', 'test'])
    _, grouped = group_counts(train, TASKS, 7)
    alpha, alpha_scores = choose_alpha(grouped, development, TASKS)
    nominal = smoothed(grouped.sum(axis=0), alpha)
    weights = class_weights(grouped)
    bootstrap = bootstrap_joints(grouped, alpha)
    space = StateSpace(7)
    training_ranks = []
    for judge in range(7):
        score = np.mean([balanced([row['label'] for row in train if row['task'] == task],
                                 [row['answers'][judge] for row in train if row['task'] == task]) for task in TASKS])
        training_ranks.append({'judge': judge, 'training_macro_ba': float(score)})
    order = [item['judge'] for item in sorted(training_ranks, key=lambda item: (-item['training_macro_ba'], item['judge']))]
    policies, candidates = {}, {}
    for selective in [False, True]:
        suffix = '_selective' if selective else ''
        for method in ['nominal', 'fixed_order', 'conservative']:
            key = method + suffix
            candidates[key] = []
            for gamma in GAMMAS if method == 'conservative' else [0]:
                post, next_one = state_beliefs(ambiguity_joints(nominal, bootstrap, gamma), space)
                policy = solve(space, post, next_one, weights, LAMBDAS, np.ones(7),
                               order=order if method == 'fixed_order' else None,
                               abstain_loss=.25 if selective else None)
                policies[key, gamma] = policy
                for point, value in enumerate(LAMBDAS):
                    outputs = replay_rows(policy, development, point, space)
                    ba, cost, loss = development_scores(development, outputs, weights)
                    candidates[key].append({'point': point, 'lambda': float(value), 'gamma': gamma,
                                            'development_macro_ba': ba, 'development_mean_cost': cost,
                                            'development_weighted_loss': loss})
            print(f'{key}: development candidates recorded', flush=True)
    # Freeze every selected policy before any heldout scoring or path replay.
    selected = {key: [{**choose(values, budget, key.endswith('_selective')), 'budget': budget}
                     for budget in BUDGETS] for key, values in candidates.items()}
    result_dir = ROOT / 'results'
    result_dir.mkdir(exist_ok=True)
    selection = {'alpha': alpha, 'alpha_candidates': alpha_scores, 'training_class_weights': weights.tolist(),
                 'judge_order_training_only': order, 'training_judge_scores': training_ranks,
                 'selected': selected, 'candidates': candidates,
                 'data_sha256': digest(ROOT / 'derived/paired-rows.json'),
                 'frozen_ids_sha256': digest(ROOT / 'derived/frozen-ids.json'),
                 'selection_used_test_outcomes': False}
    # Infinity has a lossless human-readable representation in the selection artifact.
    selection_text = json.dumps(selection, indent=2).replace('Infinity', '"infinity"') + '\n'
    (result_dir / 'development-selection.json').write_text(selection_text)
    (result_dir / 'selection-freeze.sha256').write_text(digest(result_dir / 'development-selection.json') + '  development-selection.json\n')
    (result_dir / 'nominal-state-beliefs.json').write_text(json.dumps(
        {'criteria': TASKS, 'label1_probability_by_ternary_state': policies['nominal', 0]['posterior'].tolist()},
        separators=(',', ':')) + '\n')
    curve, prediction_book = [], {}
    for key, choices in selected.items():
        for choice in choices:
            outputs = replay_rows(policies[key, choice['gamma']], test, choice['point'], space)
            name = f'{key}@{choice["budget"]}'
            prediction_book[name] = outputs
            curve.append({'method': key, **choice, 'lambda': 'infinity' if np.isinf(choice['lambda']) else choice['lambda'],
                          'metrics': measure(test, outputs, TASKS, weights)})
    references = [('prior', []), ('best_judge', [order[0]]), ('majority', list(range(7)))] + [
        (f'judge_{judge}', [judge]) for judge in range(7)]
    for name, indices in references:
        outputs = simple_outputs(test, indices, nominal, weights)
        prediction_book[name] = outputs
        curve.append({'method': name, 'budget': None, 'metrics': measure(test, outputs, TASKS, weights)})
        thresholds = []
        for threshold in [0, .6, .7, .8, .9, 1]:
            dev_output = simple_outputs(development, indices, nominal, weights, threshold)
            ba, cost, loss = development_scores(development, dev_output, weights)
            thresholds.append((loss, -threshold, threshold))
        threshold = min(thresholds)[2]
        output = simple_outputs(test, indices, nominal, weights, threshold)
        prediction_book[name + '_selective'] = output
        curve.append({'method': name + '_selective', 'budget': None, 'development_selected_threshold': threshold,
                      'metrics': measure(test, output, TASKS, weights)})
    primary = {method: next(item for item in curve if item['method'] == method and item['budget'] == 2)
               for method in ['nominal', 'conservative']}
    worst = [primary[method]['metrics']['worst_eligible_difficulty_ba'] for method in ['nominal', 'conservative']]
    delta_worst = worst[1] - worst[0] if all(value is not None for value in worst) else None
    delta_macro = primary['conservative']['metrics']['macro_balanced_accuracy'] - primary['nominal']['metrics']['macro_balanced_accuracy']
    pass_conditions = {'worst_slice_gain_at_least_1pp': delta_worst is not None and delta_worst >= .01 - 1e-12,
                       'macro_loss_at_most_1pp': delta_macro >= -.01 - 1e-12,
                       'test_mean_cost_at_most_2_1': primary['conservative']['metrics']['mean_cost'] <= 2.1 + 1e-12}
    intervals = group_differences(test, prediction_book['nominal@2'], prediction_book['conservative@2'], TASKS)
    stresses = []
    for choice in selected['nominal']:
        outputs = prediction_book[f'nominal@{choice["budget"]}']
        for judge in range(7):
            for multiplier in [1.5, 2]:
                realized = float(np.mean([out['cost'] + (multiplier - 1) * (judge in out['path']) for out in outputs]))
                stresses.append({'budget': choice['budget'], 'judge': judge, 'cost_multiplier': multiplier,
                                 'realized_mean_cost': realized, 'budget_exceeded': realized > choice['budget'] + 1e-12})
    # Standardized error correlations are descriptive and never fed back to selection.
    errors = np.array([[int(answer != row['label']) for answer in row['answers']] for row in test])
    with np.errstate(invalid='ignore', divide='ignore'):
        correlations = np.corrcoef(errors.T)
    correlation_values = [[float(value) if np.isfinite(value) else None for value in row] for row in correlations]
    rows_book = [{key: value for key, value in row.items() if key != 'split'} for row in test]
    (result_dir / 'test-predictions.json').write_text(json.dumps({'rows': rows_book, 'predictions': prediction_book}, separators=(',', ':')) + '\n')
    summary = {'scope': 'Two-criterion empirical circuit application on saved AgentJudgeBench outputs; no neural belief training or live judge calls.',
               'metric_notes': {'circuit_brier': 'Brier evaluates the nominal label posterior along the path chosen by each circuit, including the conservative circuit. It is not a calibrated conservative probability or interval.',
                                'reference_brier': 'Single-judge binary outputs and majority vote shares are descriptive confidence scores, not calibrated probabilities.',
                                'cost': 'One recorded judge verdict per criterion; not a physical multi-criterion model call or dollar price.'},
               'judges': data['judges'], 'criteria': TASKS,
               'splits': {name: {'base_ids': len({r['group'] for r in subset}), 'items': len(subset)} for name, subset in splits.items()},
               'alpha': alpha, 'primary_budget': 2, 'primary_delta': {'macro_ba': delta_macro, 'worst_difficulty_ba': delta_worst},
               'success_conditions': pass_conditions, 'extension_met_all_success_conditions': all(pass_conditions.values()),
               'paired_group_bootstrap_95': intervals, 'curves': curve, 'cost_stress': stresses,
               'mixture_stress': {method: reweighted_mixtures(test, prediction_book[method + '@2'], TASKS)
                                  for method in ['nominal', 'conservative']},
               'test_judge_error_correlation': correlation_values,
               'runtime_seconds': time.perf_counter() - started, 'selection_sha256': digest(result_dir / 'development-selection.json'),
               'predictions_sha256': digest(result_dir / 'test-predictions.json')}
    (result_dir / 'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False) + '\n')
    print(json.dumps({key: summary[key] for key in ['splits', 'primary_delta', 'success_conditions', 'runtime_seconds']}, indent=2), flush=True)


if __name__ == '__main__':
    run()
