"""Check centered hyperparameter gradients on synthetic S0 development worlds."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import numpy as np

from model.simulate import SCENARIOS, build_network, simulate_truth
from model.strength import centered_gradient, conditional_fit, fit_hyperparameters


DEVELOPMENT_SEED = 2026122231
DEVELOPMENT_WORLDS = (0, 17, 28, 61, 1, 2, 3, 4)
REFERENCE_STEPS = (0.0125, 0.00625)
MAX_GRADIENT_DISAGREEMENT = 0.05
NETWORK = None


def json_number(value):
    value = float(value)
    return value if np.isfinite(value) else None


def cold_gradient(network, outcomes, point, step):
    def objective(coordinates):
        fit = conditional_fit(network, outcomes, coordinates, start=None)
        return -fit.log_evidence + (coordinates @ coordinates) / 2

    return centered_gradient(objective, point, step)


def check_world(index):
    sequences = np.random.SeedSequence([DEVELOPMENT_SEED, SCENARIOS['S0'], index, 0]).spawn(3)
    world_rng = np.random.default_rng(sequences[0])
    _, _, outcomes = simulate_truth(NETWORK, 'S0', world_rng)
    try:
        optimum, _, starting_gradient, _ = fit_hyperparameters(NETWORK, outcomes)
        if starting_gradient is None:
            raise RuntimeError('The outer optimizer did not evaluate the starting gradient')
        points = (
            ('start', np.zeros_like(optimum.x), starting_gradient),
            ('mode', optimum.x, optimum.jac),
        )
        diagnostics = {}
        passed = True
        for label, point, production_gradient in points:
            half_step, fine_step = [cold_gradient(NETWORK, outcomes, point, step)
                                    for step in REFERENCE_STEPS]
            production_difference = float(np.linalg.norm(production_gradient - half_step, ord=np.inf))
            reference_difference = float(np.linalg.norm(half_step - fine_step, ord=np.inf))
            fine_norm = float(np.linalg.norm(fine_step, ord=np.inf))
            finite = (np.all(np.isfinite(production_gradient)) and np.all(np.isfinite(half_step))
                      and np.all(np.isfinite(fine_step)) and np.isfinite(production_difference)
                      and np.isfinite(reference_difference) and np.isfinite(fine_norm))
            point_passed = (finite and production_difference <= MAX_GRADIENT_DISAGREEMENT
                            and reference_difference <= MAX_GRADIENT_DISAGREEMENT
                            and (label != 'mode' or fine_norm <= 0.5))
            diagnostics[label] = {
                'production_vs_half_step_inf_norm': json_number(production_difference),
                'half_vs_fine_step_inf_norm': json_number(reference_difference),
                'fine_step_inf_norm': json_number(fine_norm),
                'passed': bool(point_passed),
            }
            passed = passed and point_passed
        return {'world': index, 'passed': bool(passed), 'checks': diagnostics}
    except (RuntimeError, ValueError, np.linalg.LinAlgError) as error:
        return {'world': index, 'passed': False, 'error': str(error)}


def initialize():
    global NETWORK
    NETWORK = build_network()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    with ProcessPoolExecutor(max_workers=args.workers, initializer=initialize) as pool:
        worlds = list(pool.map(check_world, DEVELOPMENT_WORLDS))
    passed = len(worlds) == len(DEVELOPMENT_WORLDS) and all(world['passed'] for world in worlds)
    report = json.dumps({
        'seed': DEVELOPMENT_SEED,
        'worlds': len(worlds),
        'passed': passed,
        'checks': worlds,
    }, indent=2, allow_nan=False) + '\n'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        stream.write(report)
    print(report, end='')
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
