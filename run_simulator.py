"""Interactive Behavioral Epidemic Scenario Simulator CLI (Phase 6 Deliverable)."""

import argparse
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.simulator import SCENARIO_PRESETS, run_scenario


def build_parser():
    """Constructs the command-line argument parser for scenario simulation."""
    parser = argparse.ArgumentParser(
        description="Interactive Behavioral Epidemic Scenario Simulator CLI"
    )
    parser.add_argument(
        '--preset', type=str, default=None, choices=sorted(SCENARIO_PRESETS.keys()),
        help="Optional Blueprint Phase 6 scenario preset overriding model defaults"
    )
    parser.add_argument('--state', type=str, default='MD', choices=['MD', 'CA'], help="Target state code (MD or CA)")
    parser.add_argument(
        '--model', type=str, default='endogenous',
        choices=['baseline', 'endogenous', 'fatigue', 'fatigue-sirs', 'svir', 'awareness'],
        help="ODE Model type"
    )
    parser.add_argument('--days', type=int, default=300, help="Simulation duration in days")
    parser.add_argument('--beta0', type=float, default=0.35, help="Baseline unmitigated contact transmission rate")
    parser.add_argument('--k', type=float, default=15.0, help="Perceived fear sensitivity parameter")
    parser.add_argument('--eta', type=float, default=0.033, help="Memory fading rate (1/tau)")
    parser.add_argument('--fatigue-mu', type=float, default=0.02, help="Fatigue accumulation rate")
    parser.add_argument('--fatigue-theta', type=float, default=0.01, help="Fatigue dissipation rate")
    parser.add_argument('--fatigue-lam', type=float, default=1.2, help="Fatigue discount exponent")
    parser.add_argument('--vax-disinhibition', type=float, default=0.50, help="Vaccinated fear sensitivity ratio (kV/kS)")
    parser.add_argument('--vax-efficacy', type=float, default=0.75, help="Vaccine transmission efficacy epsilon")
    parser.add_argument('--vax-rate', type=float, default=0.005, help="Daily vaccination rate nu(t)")
    parser.add_argument('--vax-start-day', type=float, default=60.0, help="Start day for vaccination rollout")
    parser.add_argument('--omega', type=float, default=0.003, help="Immunity waning rate for fatigue-sirs model")
    parser.add_argument('--I0', type=float, default=50.0, help="Initial seed infectious population")
    parser.add_argument('--M0', type=float, default=0.0, help="Initial perceived risk M(0)")
    parser.add_argument(
        '--a-ref-scale', type=str, default='blueprint', choices=['blueprint', 'flow'],
        help="Reference admission scaling: 'blueprint' (100/100k) or 'flow' (10/100k)"
    )
    parser.add_argument('--out-fig', type=str, default=None, help="Path to save simulation plot figure (PNG)")
    parser.add_argument('--out-json', type=str, default=None, help="Path to save simulation telemetry JSON")
    return parser


def main():
    """Parses CLI flags, applies optional preset defaults, and executes scenario simulation."""
    parser = build_parser()
    args = parser.parse_args()

    kwargs = {
        'state': args.state,
        'model_type': args.model,
        'days': args.days,
        'beta0': args.beta0,
        'k': args.k,
        'eta': args.eta,
        'fatigue_mu': args.fatigue_mu,
        'fatigue_theta': args.fatigue_theta,
        'fatigue_lam': args.fatigue_lam,
        'vax_disinhibition': args.vax_disinhibition,
        'vax_efficacy': args.vax_efficacy,
        'vax_rate': args.vax_rate,
        'vax_start_day': args.vax_start_day,
        'omega': args.omega,
        'I0': args.I0,
        'M0': args.M0,
        'a_ref_scale': args.a_ref_scale,
        'preset': args.preset,
        'output_figure': args.out_fig,
        'output_json': args.out_json
    }
    if args.preset is not None:
        kwargs.update(SCENARIO_PRESETS[args.preset])

    print(
        f"Running simulation: Model={kwargs['model_type'].upper()}, State={kwargs['state']}, "
        f"Duration={kwargs['days']} days" + (f", Preset={args.preset}" if args.preset else "")
    )
    t, results = run_scenario(**kwargs)
    summary = results['summary']

    print("Simulation completed successfully.")
    print(f"Peak Admissions: {summary['peak_admissions']:.1f} persons/day at Day {summary['peak_day']}")
    print(f"Cumulative Attack Rate: {summary['cumulative_attack_rate_pct']:.2f}%")
    if args.out_fig:
        print(f"Saved plot to: {args.out_fig}")
    if args.out_json:
        print(f"Saved JSON to: {args.out_json}")


if __name__ == '__main__':
    main()
