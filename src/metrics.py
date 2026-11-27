"""Observed test metrics; none of these functions supplies an input to a policy."""
import numpy as np


def balanced(label, prediction):
    label, prediction = np.asarray(label), np.asarray(prediction)
    if not all(np.any(label == value) for value in (0, 1)):
        return None
    return float(np.mean([np.mean(prediction[label == value] == value) for value in (0, 1)]))


def measure(rows, outputs, tasks, weights):
    label = np.array([row['label'] for row in rows])
    predicted = np.array([output['prediction'] for output in outputs])
    retained = predicted >= 0
    task_index = np.array([tasks.index(row['task']) for row in rows])
    probability = np.array([output['posterior'] for output in outputs])
    loss = np.where(retained, (predicted != label) * weights[task_index, label], .25)
    task_scores = {}
    for task in tasks:
        mask = np.array([row['task'] == task for row in rows]) & retained
        task_scores[task] = balanced(label[mask], predicted[mask])
    defined = [value for value in task_scores.values() if value is not None]
    by_difficulty, by_generator = [], []
    for key, target in [('difficulty', by_difficulty), ('generator', by_generator)]:
        for task in tasks:
            for value in sorted({row[key] for row in rows}):
                mask = np.array([row['task'] == task and row[key] == value for row in rows])
                accepted = mask & retained
                counts = [int(np.sum(mask & (label == y))) for y in (0, 1)]
                target.append({'task': task, key: value, 'items': int(mask.sum()),
                               'classes': counts, 'retained': int(accepted.sum()),
                               'eligible': int(mask.sum()) >= 30 and min(counts) >= 5,
                               'balanced_accuracy': balanced(label[accepted], predicted[accepted]),
                               'mean_cost': float(np.mean([out['cost'] for row, out in zip(rows, outputs)
                                                          if row['task'] == task and row[key] == value]))})
    eligible = [item['balanced_accuracy'] for item in by_difficulty
                if item['eligible'] and item['balanced_accuracy'] is not None]
    used = [judge for output in outputs for judge in output['path']]
    return {'items': len(rows), 'coverage': float(retained.mean()),
            'retained_accuracy': float(np.mean(predicted[retained] == label[retained])) if retained.any() else None,
            'accuracy': float(np.mean(predicted == label)),
            'correct_retained_fraction': float(np.mean(predicted == label)),
            'macro_balanced_accuracy': float(np.mean(defined)) if len(defined) == len(tasks) else None,
            'criterion_balanced_accuracy': task_scores,
            'brier': float(np.mean((probability - label) ** 2)),
            'weighted_loss_with_abstention': float(loss.mean()),
            'mean_cost': float(np.mean([output['cost'] for output in outputs])),
            'judge_use': [used.count(judge) / len(rows) for judge in range(7)],
            'worst_eligible_difficulty_ba': min(eligible) if eligible else None,
            'by_difficulty': by_difficulty, 'by_generator': by_generator}


def reweighted_mixtures(rows, outputs, tasks):
    label = np.array([row['label'] for row in rows])
    prediction = np.array([out['prediction'] for out in outputs])
    costs = np.array([out['cost'] for out in outputs])
    mixtures = []
    for field in ['difficulty', 'generator']:
        for focus in sorted({row[field] for row in rows}):
            focused = np.array([row[field] == focus for row in rows])
            weights = np.where(focused, .8 / focused.sum(), .2 / (~focused).sum())
            scores = []
            for task in tasks:
                recalls = []
                for value in (0, 1):
                    mask = np.array([row['task'] == task for row in rows]) & (label == value)
                    recalls.append(float(np.sum(weights[mask] * (prediction[mask] == value)) / weights[mask].sum())
                                   if mask.any() else None)
                scores.append(float(np.mean(recalls)) if all(x is not None for x in recalls) else None)
            mixtures.append({'field': field, 'focus': focus, 'focus_weight': .8,
                             'macro_balanced_accuracy': float(np.mean(scores)) if all(x is not None for x in scores) else None,
                             'mean_cost': float(np.sum(weights * costs))})
    return mixtures


def group_differences(rows, left, right, tasks, samples=1000, seed=2718):
    """Paired whole-base-id bootstrap, including class-absence accounting."""
    groups = sorted({row['group'] for row in rows})
    positions = {group: index for index, group in enumerate(groups)}
    # Sufficient statistics preserve duplicate weights without copying rows 1,000 times.
    slices = [(task, None) for task in tasks] + [
        (task, difficulty) for task in tasks for difficulty in sorted({row['difficulty'] for row in rows})]
    correct = np.zeros((2, len(groups), len(slices), 2))
    counts = np.zeros((len(groups), len(slices), 2))
    for row, a, b in zip(rows, left, right):
        group, label = positions[row['group']], row['label']
        for k, (task, difficulty) in enumerate(slices):
            if row['task'] == task and (difficulty is None or row['difficulty'] == difficulty):
                counts[group, k, label] += 1
                correct[0, group, k, label] += a['prediction'] == label
                correct[1, group, k, label] += b['prediction'] == label
    eligible = [index for index in range(len(tasks), len(slices))
                if counts[:, index].sum() >= 30 and counts[:, index].sum(axis=0).min() >= 5]
    rng = np.random.default_rng(seed)
    differences = {'macro_balanced_accuracy': [], 'worst_eligible_difficulty_ba': [], 'mean_cost': []}
    per_group_cost = np.zeros((2, len(groups)))
    per_group_n = np.zeros(len(groups))
    for row, a, b in zip(rows, left, right):
        index = positions[row['group']]
        per_group_n[index] += 1
        per_group_cost[:, index] += a['cost'], b['cost']
    for _ in range(samples):
        weights = rng.multinomial(len(groups), np.full(len(groups), 1 / len(groups)))
        denominator = np.einsum('g,gsc->sc', weights, counts)
        numerator = np.einsum('g,mgsc->msc', weights, correct)
        with np.errstate(invalid='ignore', divide='ignore'):
            scores = (numerator / denominator).mean(axis=-1)
        macro = scores[:, :len(tasks)].mean(axis=1)
        worst = scores[:, eligible].min(axis=1) if eligible else np.full(2, np.nan)
        cost = (per_group_cost @ weights) / (per_group_n @ weights)
        for key, values in [('macro_balanced_accuracy', macro), ('worst_eligible_difficulty_ba', worst), ('mean_cost', cost)]:
            if np.all(np.isfinite(values)):
                differences[key].append(float(values[1] - values[0]))
    return {key: {'lower_95': float(np.quantile(values, .025)),
                  'upper_95': float(np.quantile(values, .975)), 'defined_draws': len(values),
                  'omitted_draws': samples - len(values)} if values else
            {'lower_95': None, 'upper_95': None, 'defined_draws': 0, 'omitted_draws': samples}
            for key, values in differences.items()}
