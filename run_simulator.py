import argparse
import sys
import os

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.simulator import run_scenario


def main():
    parser = argparse.ArgumentParser(
        description="Interactive Behavioral Epidemic Scenario Simulator CLI"
    )
    parser.add_argument('--state', type=str, default='MD', choices=['MD', 'CA'], help="Target state code (MD or CA)")
    parser.add_argument('--model', type=str, default='endogenous', choices=['baseline', 'endogenous', 'fatigue', 'svir'], help="ODE Model type")
    parser.add_argument('--days', type=int, default=300, help="Simulation duration in days")
    parser.add_argument('--beta0', type=float, default=0.35, help="Baseline unmitigated contact transmission rate")
    parser.add_argument('--k', type=float, default=15.0, help="Perceived fear sensitivity parameter")
    parser.add_argument('--eta', type=float, default=0.033, help="Memory fading rate (1/tau)")
    parser.add_argument('--fatigue-mu', type=float, default=0.02, help="Fatigue accumulation rate")
    parser.add_argument('--fatigue-theta', type=float, default=0.01, help="Fatigue dissipation rate")
    parser.add_argument('--fatigue-lam', type=float, default=1.2, help="Fatigue discount exponent")
    parser.add_argument('--vax-disinhibition', type=float, default=0.50, help="Vaccinated fear sensitivity ratio (kV/kS)")
    parser.add_argument('--vax-efficacy', type=float, default=0.75, help="Vaccine transmission efficacy epsilon")
    parser.add_argument('--out-fig', type=str, default=None, help="Path to save simulation plot figure")

    args = parser.parse_args()

    print(f"Running simulation: Model={args.model.upper()}, State={args.state}, Duration={args.days} days")
    t, results = run_scenario(
        state=args.state,
        model_type=args.model,
        days=args.days,
        beta0=args.beta0,
        k=args.k,
        eta=args.eta,
        fatigue_mu=args.fatigue_mu,
        fatigue_theta=args.fatigue_theta,
        fatigue_lam=args.fatigue_lam,
        vax_disinhibition=args.vax_disinhibition,
        vax_efficacy=args.vax_efficacy,
        output_figure=args.out_fig
    )

    peak_adm = float(results['Adm'].max())
    peak_day = int(t[results['Adm'].argmax()])
    print(f"Simulation completed successfully.")
    print(f"Peak Admissions: {peak_adm:.1f} persons/day at Day {peak_day}")
    if args.out_fig:
        print(f"Saved plot to: {args.out_fig}")


if __name__ == '__main__':
    main()
