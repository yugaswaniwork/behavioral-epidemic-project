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
    ExogenousMobilitySEIR,
    FatigueSEIRHF,
    SVIRRiskCompensation
)


def run_scenario(state='MD', model_type='endogenous', days=300,
                 beta0=0.35, k=15.0, eta=0.033, fatigue_mu=0.02,
                 fatigue_theta=0.01, fatigue_lam=1.2,
                 vax_disinhibition=0.50, vax_efficacy=0.75,
                 output_figure=None):
    """Executes a simulation scenario and returns trajectory arrays."""
    # State populations
    pop_map = {'MD': 6177224.0, 'CA': 39538223.0}
    N = pop_map.get(state.upper(), 6177224.0)
    
    t_span = (0.0, float(days))
    t_eval = np.linspace(0.0, float(days), int(days) + 1)
    
    # Baseline parameters
    gamma = 0.10
    sigma = 0.20
    rho = 0.035
    delta = 0.10
    I0 = 50.0
    
    if model_type == 'baseline':
        model = BaselineSEIR(N=N, beta0=beta0, gamma=gamma, sigma=sigma, rho=rho)
        y0 = [N - I0, 0.0, I0, 0.0]
        t, y, adm = model.simulate(t_span, y0, t_eval)
        comp_dict = {'S': y[0], 'E': y[1], 'I': y[2], 'R': y[3], 'Adm': adm}
        
    elif model_type == 'endogenous':
        model = EndogenousSEIRH(N=N, beta0=beta0, gamma=gamma, sigma=sigma,
                                rho=rho, delta=delta, k=k, eta=eta)
        H0 = (rho * gamma * I0) / delta
        y0 = [N - I0 - H0, 0.0, I0, H0, 0.0, 0.0]
        t, y, adm = model.simulate(t_span, y0, t_eval)
        comp_dict = {'S': y[0], 'E': y[1], 'I': y[2], 'H': y[3], 'R': y[4], 'M': y[5], 'Adm': adm}
        
    elif model_type == 'fatigue':
        model = FatigueSEIRHF(N=N, beta0=beta0, gamma=gamma, sigma=sigma,
                              rho=rho, delta=delta, k=k, eta=eta,
                              mu=fatigue_mu, theta=fatigue_theta, lam=fatigue_lam)
        H0 = (rho * gamma * I0) / delta
        y0 = [N - I0 - H0, 0.0, I0, H0, 0.0, 0.0, 0.0]
        t, y, adm = model.simulate(t_span, y0, t_eval)
        comp_dict = {'S': y[0], 'E': y[1], 'I': y[2], 'H': y[3], 'R': y[4], 'M': y[5], 'F': y[6], 'Adm': adm}
        
    elif model_type == 'svir':
        kV = k * float(vax_disinhibition)
        # Empirical phased rollout starting day 60
        vax_rate = lambda t: 0.005 if t >= 60.0 else 0.0
        model = SVIRRiskCompensation(N=N, beta0=beta0, gamma=gamma, kS=k, kV=kV,
                                     epsilon=vax_efficacy, eta=eta, rho=rho, vax_rate_func=vax_rate)
        y0 = [N - I0, 0.0, I0, 0.0, 0.0]
        t, y, adm = model.simulate(t_span, y0, t_eval)
        comp_dict = {'S': y[0], 'V': y[1], 'I': y[2], 'R': y[3], 'M': y[4], 'Adm': adm}
    else:
        raise ValueError(f"Unknown model_type: {model_type}")

    if output_figure:
        os.makedirs(os.path.dirname(os.path.abspath(output_figure)), exist_ok=True)
        fig, ax = plt.subplots(figsize=(8, 4), dpi=300)
        ax.plot(t, adm, color='#0284C7', lw=2.0, label='Simulated Daily Hospital Admissions')
        ax.set_title(f"Scenario Simulation: {model_type.upper()} ({state})", fontsize=11, fontweight='bold', color='#0F2942')
        ax.set_xlabel("Time (Days)", fontsize=9)
        ax.set_ylabel("Daily Admissions", fontsize=9)
        ax.grid(True, ls='--', alpha=0.5)
        ax.legend(frameon=True)
        fig.tight_layout()
        fig.savefig(output_figure)
        plt.close(fig)

    return t, comp_dict
