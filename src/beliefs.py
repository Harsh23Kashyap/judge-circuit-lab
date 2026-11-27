"""Task-conditioned joint beliefs fitted only to the training groups."""
from dataclasses import dataclass
import numpy as np


@dataclass
class StateSpace:
    judges: int

    def __post_init__(self):
        self.powers = 3 ** np.arange(self.judges, dtype=np.int64)
        self.count = 3 ** self.judges
        self.root = self.count - 1
        self.digits = (np.arange(self.count)[:, None] // self.powers) % 3
        self.depth = (self.digits != 2).sum(axis=1)
        patterns = (np.arange(2 ** self.judges)[:, None] >> np.arange(self.judges)) & 1
        self.compatible = np.all((self.digits[:, None, :] == 2) | (self.digits[:, None, :] == patterns[None, :, :]), axis=2).astype(float)
        self.children = np.full((self.count, self.judges, 2), -1, dtype=np.int64)
        for judge in range(self.judges):
            states = np.flatnonzero(self.digits[:, judge] == 2)
            for answer in [0, 1]:
                self.children[states, judge, answer] = states + (answer - 2) * self.powers[judge]


def pattern_codes(answers):
    answers = np.asarray(answers, dtype=np.int64)
    return answers @ (2 ** np.arange(answers.shape[1], dtype=np.int64))


def group_counts(rows, tasks, judges):
    groups = sorted({row['group'] for row in rows})
    group_index = {group: i for i, group in enumerate(groups)}
    task_index = {task: i for i, task in enumerate(tasks)}
    counts = np.zeros((len(groups), len(tasks), 2, 2 ** judges), dtype=float)
    patterns = pattern_codes([row['answers'] for row in rows])
    for row, pattern in zip(rows, patterns):
        counts[group_index[row['group']], task_index[row['task']], row['label'], pattern] += 1
    return groups, counts


def smoothed(counts, alpha):
    values = np.asarray(counts, dtype=float) + alpha
    return values / values.sum(axis=(-2, -1), keepdims=True)


def choose_alpha(training_counts, development_rows, tasks, alphas=(.25, .5, 1, 2)):
    counts = training_counts.sum(axis=0)
    patterns = pattern_codes([row['answers'] for row in development_rows])
    task = np.array([tasks.index(row['task']) for row in development_rows])
    label = np.array([row['label'] for row in development_rows])
    candidates = []
    for alpha in alphas:
        joint = smoothed(counts, alpha)
        loss = float(-np.log(joint[task, label, patterns]).mean())
        candidates.append({'alpha': alpha, 'development_joint_nll': loss})
    return min(candidates, key=lambda item: (item['development_joint_nll'], item['alpha']))['alpha'], candidates


def bootstrap_joints(grouped_counts, alpha, samples=32, seed=1729):
    rng = np.random.default_rng(seed)
    groups = len(grouped_counts)
    resamples = rng.multinomial(groups, np.full(groups, 1 / groups), size=samples)
    counts = (resamples @ grouped_counts.reshape(groups, -1)).reshape(samples, *grouped_counts.shape[1:])
    return smoothed(counts, alpha)


def class_weights(training_counts):
    counts = training_counts.sum(axis=(0, 3))
    if np.any(counts == 0):
        raise ValueError('Both reference classes must occur in each training criterion')
    return counts.sum(axis=1, keepdims=True) / (2 * counts)


def state_beliefs(joints, space):
    """Return label posteriors and next-answer probabilities for every observed state."""
    joints = np.asarray(joints, dtype=float)
    if joints.ndim == 3:
        joints = joints[None]
    label_mass = np.einsum('btya,sa->btsy', joints, space.compatible)
    total = label_mass.sum(axis=-1)
    post = label_mass[..., 1] / total
    next_one = np.full((*total.shape, space.judges), .5)
    for judge in range(space.judges):
        states = np.flatnonzero(space.digits[:, judge] == 2)
        children = space.children[states, judge, 1]
        next_one[:, :, states, judge] = total[:, :, children] / total[:, :, states]
    return post, next_one


def ambiguity_joints(nominal, bootstrap, gamma):
    if not 0 <= gamma <= 1:
        raise ValueError('Ambiguity strength must be in [0, 1]')
    if gamma == 0:
        return nominal[None]
    blended = (1 - gamma) * nominal[None] + gamma * bootstrap
    return np.concatenate([nominal[None], blended], axis=0)
