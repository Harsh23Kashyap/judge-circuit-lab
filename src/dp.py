"""Finite Bellman query/stop recurrence and a rectangular bootstrap ambiguity variant."""
import numpy as np


STOP = -1
ABSTAIN = -2


def solve(space, post, next_one, weights, lambdas, costs, order=None, abstain_loss=None):
    post, next_one = np.asarray(post), np.asarray(next_one)
    lambdas, costs = np.asarray(lambdas), np.asarray(costs)
    models, tasks, states = post.shape
    if states != space.count or costs.shape != (space.judges,):
        raise ValueError('Belief/cost shape does not match the state space')
    if np.any(costs <= 0) or not np.all(np.isfinite(costs)):
        raise ValueError('Query costs must be finite and positive')
    errors_zero = post * weights[None, :, None, 1]
    errors_one = (1 - post) * weights[None, :, None, 0]
    risk_zero, risk_one = errors_zero.max(axis=0), errors_one.max(axis=0)
    prediction = (risk_one < risk_zero - 1e-12).astype(np.int8)
    stop_risk = np.minimum(risk_zero, risk_one)
    values = np.empty((tasks, len(lambdas), states))
    actions = np.full(values.shape, STOP, dtype=np.int8)
    for depth in range(space.judges, -1, -1):
        layer = np.flatnonzero(space.depth == depth)
        best = np.repeat(stop_risk[:, None, layer], len(lambdas), axis=1)
        chosen = np.full(best.shape, STOP, dtype=np.int8)
        if abstain_loss is not None:
            reject = abstain_loss < best - 1e-12
            best[reject] = abstain_loss
            chosen[reject] = ABSTAIN
        for judge in range(space.judges):
            available = space.digits[layer, judge] == 2
            if order is not None:
                earlier = order[:list(order).index(judge)]
                available &= np.all(space.digits[layer][:, earlier] != 2, axis=1)
            local = np.flatnonzero(available)
            if not len(local):
                continue
            source = layer[local]
            child_zero = space.children[source, judge, 0]
            child_one = space.children[source, judge, 1]
            probability = next_one[:, :, source, judge]
            continuation = ((1 - probability[:, :, None, :]) * values[None, :, :, child_zero]
                            + probability[:, :, None, :] * values[None, :, :, child_one]).max(axis=0)
            candidate = continuation + lambdas[None, :, None] * costs[judge]
            better = candidate < best[:, :, local] - 1e-12
            best[:, :, local] = np.where(better, candidate, best[:, :, local])
            chosen[:, :, local] = np.where(better, judge, chosen[:, :, local])
        values[:, :, layer] = best
        actions[:, :, layer] = chosen
    return {'actions': actions, 'prediction': prediction, 'values': values, 'posterior': post[0],
            'lambdas': lambdas, 'costs': costs, 'abstain_loss': abstain_loss}


def replay(policy, task, point, reveal, space):
    """The policy sees a judge's value only after requesting it; reference labels are absent."""
    state, path, cost = space.root, [], 0.0
    for _ in range(space.judges + 1):
        action = int(policy['actions'][task, point, state])
        if action < 0:
            return {'prediction': -1 if action == ABSTAIN else int(policy['prediction'][task, state]),
                    'cost': cost, 'path': path, 'state': int(state),
                    'posterior': float(policy['posterior'][task, state])}
        if action in path:
            raise ValueError('Policy attempted to query a judge twice')
        answer = reveal(action)
        if answer not in (0, 1):
            raise ValueError('A revealed answer must be binary')
        path.append(action)
        cost += float(policy['costs'][action])
        state += (answer - 2) * space.powers[action]
    raise ValueError('Policy failed to terminate')
