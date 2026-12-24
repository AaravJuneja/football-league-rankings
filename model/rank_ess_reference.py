"""Calibrate finite-sample failure of the registered rank-subset ESS rule."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path

import jax
import numpy as np
from numpyro.diagnostics import effective_sample_size
from scipy.stats import beta

jax.config.update('jax_enable_x64', True)


REFERENCE_SEED = 2026122403
REFERENCE_REPLICATES = 100_000
REFERENCE_BATCH_SIZE = 512
CHAIN_COUNT = 4
DRAW_COUNT = 250
QUANTITY_COUNT = 6
REGISTERED_ESS_THRESHOLD = 900
MINIMUM_CALIBRATED_THRESHOLD = 400
FALSE_FAILURE_RISK_BUDGET = 0.005
CONFIDENCE = 0.95


def binomial_upper_bound(failures, trials):
    if failures >= trials:
        return 1.0
    return float(beta.ppf(CONFIDENCE, failures + 1, trials - failures))


def reference_check(replicates=REFERENCE_REPLICATES, batch_size=REFERENCE_BATCH_SIZE):
    """Run the exact raw-scale ESS rule on independent normal reference arrays."""
    if replicates < 1 or batch_size < 1:
        raise ValueError('replicates and batch_size must be positive')
    if jax.default_backend() != 'cpu':
        raise RuntimeError('Run the reference check with JAX_PLATFORM_NAME=cpu')

    rng = np.random.default_rng(REFERENCE_SEED)
    minimum_ess = np.empty(replicates, dtype=float)
    for start in range(0, replicates, batch_size):
        count = min(batch_size, replicates - start)
        independent = rng.standard_normal((count, CHAIN_COUNT, DRAW_COUNT, QUANTITY_COUNT))
        chain_draw_quantity = independent.transpose(1, 2, 0, 3).reshape(
            CHAIN_COUNT,
            DRAW_COUNT,
            count * QUANTITY_COUNT,
        )
        estimates = np.asarray(effective_sample_size(chain_draw_quantity), dtype=float).reshape(
            count,
            QUANTITY_COUNT,
        )
        finite_estimates = np.where(np.isfinite(estimates), estimates, -np.inf)
        minimum_ess[start:start + count] = np.min(finite_estimates, axis=1)

    def failure_count(threshold):
        return int(np.count_nonzero(minimum_ess < threshold))

    registered_failures = failure_count(REGISTERED_ESS_THRESHOLD)
    registered_upper = binomial_upper_bound(registered_failures, replicates)
    calibrated = None
    for threshold in range(MINIMUM_CALIBRATED_THRESHOLD, REGISTERED_ESS_THRESHOLD + 1):
        failures = failure_count(threshold)
        upper = binomial_upper_bound(failures, replicates)
        if upper <= FALSE_FAILURE_RISK_BUDGET:
            calibrated = {
                'threshold': threshold,
                'failures': failures,
                'estimated_false_failure_rate': failures / replicates,
                'one_sided_95_percent_upper_bound': upper,
            }

    return {
        'reference': 'six independent standard-normal quantities per 4-chain by 250-draw array',
        'seed': REFERENCE_SEED,
        'replicates': replicates,
        'batch_size': batch_size,
        'ess_rule': 'NumPyro raw-scale effective_sample_size; a replicate fails if any quantity is nonfinite or below the threshold',
        'registered_threshold': REGISTERED_ESS_THRESHOLD,
        'registered_failures': registered_failures,
        'registered_estimated_false_failure_rate': registered_failures / replicates,
        'registered_one_sided_95_percent_upper_bound': registered_upper,
        'false_failure_risk_budget': FALSE_FAILURE_RISK_BUDGET,
        'calibrated_threshold': calibrated,
        'backend': jax.default_backend(),
        'numpyro_version': version('numpyro'),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Write the result to a new JSON file')
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error(f'output already exists: {args.output}')
    report = json.dumps(reference_check(), indent=2, allow_nan=False) + '\n'
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding='utf-8')
    print(report, end='')


if __name__ == '__main__':
    main()
