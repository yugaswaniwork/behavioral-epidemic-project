"""Interactive Scenario Simulator Engine for Behavioral Epidemic Dynamics.

Supports CLI and programmatic scenario testing across all compartmental models
and the four Phase 6 blueprint policy presets (`billiard-ball`, `thermostat`,
`fatigue-resurgence`, `seatbelt-paradox`) with JSON and 300 DPI PNG export.
"""

import json
import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.models import (
    BaselineSEIR,
    EndogenousSEIRH,
    FatigueSEIRHF,
    FatigueSIRSHF,
    SVIRRiskCompensation,
    FunkAwarenessSEIR
)


POPULATION_MAP = {'MD': 6177224.0, 'CA': 39538223.0}

SCENARIO_PRESETS = {
    'billiard-ball': {
        'model_type': 'baseline',
        'days': 300,
        'beta0': 0.35,
        'I0': 50.0,
        'a_ref_scale': 'blueprint'
    },
    'thermostat': {
        'model_type': 'endogenous',
        'days': 300,
        'beta0': 0.35,
        'k': 15.0,
        'eta': 0.033,
        'I0': 50.0,
        'a_ref_scale': 'blueprint'
    },
    'fatigue-resurgence': {
        'model_type': 'fatigue',
        'days': 600,
        'beta0': 0.45,
        'k': 25.0,
        'eta': 0.02,
        'fatigue_mu': 0.040,
        'fatigue_theta': 0.01,
        'fatigue_lam': 1.5,
        'I0': 200.0,
        'a_ref_scale': 'flow'
    },
    'seatbelt-paradox': {
        'model_type': 'svir',
        'days': 365,
        'beta0': 0.45,
        'k': 20.0,
        'eta': 0.05,
        'vax_disinhibition': 0.05,
        'vax_efficacy': 0.45,
        'vax_rate': 0.005,
        'vax_start_day': 0.0,
        'I0': 500.0,
        'M0': 0.25,
        'a_ref_scale': 'flow'
    }
}


def _resolve_a_ref(N, a_ref_scale):
    """Maps scale selector ('blueprint' or 'flow') to reference hospital threshold A_ref."""
    scale = str(a_ref_scale).strip().lower()
    if scale == 'flow':
        return 10.0 * (N / 1e5)
    if scale == 'blueprint':
        return 100.0 * (N / 1e5)
    raise ValueError(f"Unknown a_ref_scale '{a_ref_scale}'; expected 'blueprint' or 'flow'.")


def _build_scenario_summary(state_code, N, model_type, preset, params, t, comp_dict):
    """Builds JSON-serializable summary metrics from scenario trajectories."""
    adm = np.asarray(comp_dict['Adm'], dtype=float)
    I_arr = np.asarray(comp_dict['I'], dtype=float)
    peak_idx = int(np.argmax(adm))

    if 'S' in comp_dict and 'V' in comp_dict:
        attack_pct = float((N - comp_dict['S'][-1] - comp_dict['V'][-1]) / N * 100.0)
    elif 'S_U' in comp_dict and 'S_A' in comp_dict:
        attack_pct = float((N - comp_dict['S_U'][-1] - comp_dict['S_A'][-1]) / N * 100.0)
    else:
        attack_pct = float((N - comp_dict['S'][-1]) / N * 100.0)

    return {
        'state': state_code,
        'population_N': N,
        'model_type': model_type,
        'preset': preset,
        'days': int(round(float(t[-1]))),
        'peak_admissions': float(np.max(adm)),
        'peak_day': int(round(float(t[peak_idx]))),
        'peak_prevalence_pct': float(np.max(I_arr) / N * 100.0),
        'cumulative_attack_rate_pct': attack_pct,
        'final_infected_pct': float(I_arr[-1] / N * 100.0),
        'parameters': params
    }


def run_scenario(
    state='MD',
    model_type='endogenous',
    days=300,
    beta0=0.35,
    k=15.0,
    eta=0.033,
    fatigue_mu=0.02,
    fatigue_theta=0.01,
    fatigue_lam=1.2,
    vax_disinhibition=0.50,
    vax_efficacy=0.75,
    vax_rate=0.005,
    vax_start_day=60.0,
    omega=0.003,
    I0=50.0,
    M0=0.0,
    a_ref_scale='blueprint',
    preset=None,
    output_figure=None,
    output_json=None
):
    """Executes a scenario simulation and returns trajectory arrays `(t, comp_dict)`.

    When `output_figure` or `output_json` is supplied, saves 300 DPI PNG and/or
    structured JSON telemetry (summary + trajectory time series) atomically.
    """
    state_clean = str(state).strip().upper()
    if state_clean not in POPULATION_MAP:
        raise ValueError(f"Unsupported state '{state}'. Expected one of {sorted(POPULATION_MAP)}.")
    if int(days) <= 0:
        raise ValueError(f"Duration days must be positive, got {days}")

    N = POPULATION_MAP[state_clean]
    A_ref = _resolve_a_ref(N, a_ref_scale)
    t_span = (0.0, float(days))
    t_eval = np.linspace(0.0, float(days), int(days) + 1)

    gamma = 0.10
    sigma = 0.20
    rho = 0.035
    delta = 0.10
    I0_f = float(I0)
    M0_f = max(0.0, float(M0))

    if model_type == 'baseline':
        model = BaselineSEIR(N=N, beta0=beta0, gamma=gamma, sigma=sigma, rho=rho)
        y0 = [N - I0_f, 0.0, I0_f, 0.0]
        t, y, adm = model.simulate(t_span, y0, t_eval)
        comp_dict = {'S': y[0], 'E': y[1], 'I': y[2], 'R': y[3], 'Adm': adm}

    elif model_type == 'endogenous':
        model = EndogenousSEIRH(
            N=N, beta0=beta0, gamma=gamma, sigma=sigma,
            rho=rho, delta=delta, k=k, eta=eta, A_ref=A_ref
        )
        H0 = (rho * gamma * I0_f) / delta
        y0 = [N - I0_f - H0, 0.0, I0_f, H0, 0.0, M0_f]
        t, y, adm = model.simulate(t_span, y0, t_eval)
        comp_dict = {'S': y[0], 'E': y[1], 'I': y[2], 'H': y[3], 'R': y[4], 'M': y[5], 'Adm': adm}

    elif model_type == 'fatigue':
        model = FatigueSEIRHF(
            N=N, beta0=beta0, gamma=gamma, sigma=sigma,
            rho=rho, delta=delta, k=k, eta=eta,
            mu=fatigue_mu, theta=fatigue_theta, lam=fatigue_lam, A_ref=A_ref
        )
        H0 = (rho * gamma * I0_f) / delta
        y0 = [N - I0_f - H0, 0.0, I0_f, H0, 0.0, M0_f, 0.0]
        t, y, adm = model.simulate(t_span, y0, t_eval)
        comp_dict = {'S': y[0], 'E': y[1], 'I': y[2], 'H': y[3], 'R': y[4], 'M': y[5], 'F': y[6], 'Adm': adm}

    elif model_type == 'fatigue-sirs':
        model = FatigueSIRSHF(
            N=N, beta0=beta0, gamma=gamma, rho=rho, delta=delta, omega=omega,
            k=k, eta=eta, mu=fatigue_mu, theta=fatigue_theta, lam=fatigue_lam, A_ref=A_ref
        )
        H0 = (rho * gamma * I0_f) / delta
        y0 = [N - I0_f - H0, I0_f, H0, 0.0, M0_f, 0.0]
        t, y, adm = model.simulate(t_span, y0, t_eval)
        comp_dict = {'S': y[0], 'I': y[1], 'H': y[2], 'R': y[3], 'M': y[4], 'F': y[5], 'Adm': adm}

    elif model_type == 'svir':
        kV = float(k) * float(vax_disinhibition)
        start_d = float(vax_start_day)
        rate_v = float(vax_rate)
        vax_fn = lambda tau, sd=start_d, rv=rate_v: (rv if tau >= sd else 0.0)
        model = SVIRRiskCompensation(
            N=N, beta0=beta0, gamma=gamma, kS=k, kV=kV,
            epsilon=vax_efficacy, eta=eta, rho=rho,
            vax_rate_func=vax_fn, A_ref=A_ref
        )
        y0 = [N - I0_f, 0.0, I0_f, 0.0, M0_f]
        t, y, adm = model.simulate(t_span, y0, t_eval)
        comp_dict = {'S': y[0], 'V': y[1], 'I': y[2], 'R': y[3], 'M': y[4], 'Adm': adm}

    elif model_type == 'awareness':
        model = FunkAwarenessSEIR(N=N, beta0=beta0, gamma=gamma, rho=rho)
        y0 = [N - I0_f, 0.0, I0_f, 0.0, 0.0]
        t, y, adm = model.simulate(t_span, y0, t_eval)
        comp_dict = {
            'S_U': y[0], 'S_A': y[1], 'I_U': y[2], 'I_A': y[3], 'R': y[4],
            'I': y[2] + y[3], 'Adm': adm
        }

    else:
        raise ValueError(f"Unknown model_type: {model_type}")

    params_used = {
        'beta0': float(beta0), 'k': float(k), 'eta': float(eta),
        'fatigue_mu': float(fatigue_mu), 'fatigue_theta': float(fatigue_theta),
        'fatigue_lam': float(fatigue_lam), 'vax_disinhibition': float(vax_disinhibition),
        'vax_efficacy': float(vax_efficacy), 'vax_rate': float(vax_rate),
        'vax_start_day': float(vax_start_day), 'omega': float(omega),
        'I0': I0_f, 'M0': M0_f, 'a_ref_scale': a_ref_scale, 'A_ref': A_ref
    }
    comp_dict['summary'] = _build_scenario_summary(state_clean, N, model_type, preset, params_used, t, comp_dict)

    if output_figure:
        os.makedirs(os.path.dirname(os.path.abspath(output_figure)), exist_ok=True)
        fig, ax = plt.subplots(figsize=(8.5, 4.2), dpi=300)
        ax.plot(t, adm, color='#0284C7', lw=2.2, label='Simulated Daily Hospital Admissions')
        title_tag = f" | Preset: {preset}" if preset else ""
        ax.set_title(
            f"Scenario Simulation: {model_type.upper()} ({state_clean}{title_tag})",
            fontsize=11, fontweight='bold', color='#0F2942'
        )
        ax.set_xlabel("Time (Days)", fontsize=9.5)
        ax.set_ylabel("Daily Admissions [persons/day]", fontsize=9.5)
        ax.grid(True, ls='--', alpha=0.5)
        ax.legend(frameon=True)
        fig.tight_layout()
        fig.savefig(output_figure)
        plt.close(fig)

    if output_json:
        os.makedirs(os.path.dirname(os.path.abspath(output_json)), exist_ok=True)
        traj_payload = {
            k_name: (v_val.tolist() if isinstance(v_val, np.ndarray) else v_val)
            for k_name, v_val in comp_dict.items()
            if k_name != 'summary'
        }
        payload = {
            'summary': comp_dict['summary'],
            't': t.tolist(),
            'trajectories': traj_payload
        }
        with open(output_json, 'w', encoding='utf-8') as f:
            json.dump(payload, f, indent=2)

    return t, comp_dict
