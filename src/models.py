"""Vectorized ODE Modeling Engine for Behavioral Epidemic Dynamics.

This module implements seven compartmental epidemiological systems with endogenous
and exogenous behavioral feedback, waning vigilance, waning immunity (limit cycles),
risk compensation, and dynamic population awareness:
1. BaselineSEIR: Classical Kermack-McKendrick benchmark (passive population).
2. EndogenousSEIRH: Dimensionally consistent severity-memory feedback with hospital admissions.
3. ExogenousMobilitySEIR: Google Community Mobility GPS foot-traffic forced baseline.
4. FatigueSEIRHF: Closed behavioral fatigue and burnout discounting risk perception.
5. FatigueSIRSHF: Open waning-immunity SIRS-H-F system exhibiting supercritical Hopf limit cycles.
6. SVIRRiskCompensation: Dual-behavior vaccination system with behavioral disinhibition.
7. FunkAwarenessSEIR: Dynamic population awareness state (Funk et al. 2009 / Student Guide Eqs 26-29).

Mathematical Consistency Invariants:
- Strict population mass conservation: |sum(dY_i/dt)| < 1e-3 across all compartments.
- Compartment non-negativity: Y_i >= -1e-7 under RK45 / Radau numerical integration.
- Dimensionally consistent observation link mapping latent risk M(t) to survey adherence.
"""

import numpy as np
from scipy.integrate import solve_ivp


def observation_link(M, M_min=0.20, M_max=0.95, M_50=0.50):
    """Nonlinear observation link mapping latent perceived risk M(t) to survey mask adherence.

    Formula:
        g(M) = M_min + (M_max - M_min) * (M / (M + M_50))

    Parameters
    ----------
    M : float or np.ndarray
        Latent dimensionless perceived risk >= 0.
    M_min : float, default=0.20
        Baseline adherence when perceived risk is zero.
    M_max : float, default=0.95
        Saturation adherence under extreme risk.
    M_50 : float, default=0.50
        Half-saturation risk threshold where adherence reaches (M_min + M_max) / 2.

    Returns
    -------
    float or np.ndarray
        Survey mask adherence percentage in [M_min, M_max].
    """
    M_arr = np.asarray(M, dtype=float)
    denom = np.maximum(1e-12, M_arr + M_50)
    res = M_min + (M_max - M_min) * (np.maximum(0.0, M_arr) / denom)
    if isinstance(M, (int, float)):
        return float(res)
    return res


class BaselineSEIR:
    """Model 1: Classic Kermack-McKendrick SEIR Model (Passive Billiard Balls).

    Compartments:
    - S: Susceptible individuals
    - E: Exposed (latent, non-infectious) individuals
    - I: Infectious individuals
    - R: Removed (recovered + dead) individuals

    System Equations:
        dS/dt = -beta0 * S * I / N
        dE/dt =  beta0 * S * I / N - sigma * E
        dI/dt =  sigma * E - gamma * I
        dR/dt =  gamma * I
        Adm_sim(t) = rho * gamma * I(t)
    """
    def __init__(self, N, beta0, gamma=0.10, sigma=0.20, rho=0.035):
        self.N = float(N)
        self.beta0 = float(beta0)
        self.gamma = float(gamma)
        self.sigma = float(sigma)
        self.rho = float(rho)

    def rhs(self, t, y):
        S, E, I, R = y
        inf = self.beta0 * np.maximum(0.0, S) * np.maximum(0.0, I) / self.N
        dS = -inf
        dE = inf - self.sigma * np.maximum(0.0, E)
        dI = self.sigma * np.maximum(0.0, E) - self.gamma * np.maximum(0.0, I)
        dR = self.gamma * np.maximum(0.0, I)
        return [dS, dE, dI, dR]

    def observe_mask_adherence(self, M=0.0, M_min=0.20, M_max=0.95, M_50=0.50):
        """Returns baseline mask adherence since baseline SEIR lacks behavioral memory."""
        return observation_link(M, M_min=M_min, M_max=M_max, M_50=M_50)

    def simulate(self, t_span, y0, t_eval):
        sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='RK45', rtol=1e-9, atol=1e-11)
        if not sol.success:
            raise RuntimeError(f"ODE integration failed in BaselineSEIR: {sol.message}")
        admissions = self.rho * self.gamma * sol.y[2]
        return sol.t, sol.y, admissions


class EndogenousSEIRH:
    """Model 2: Dimensionally Consistent Endogenous Severity-Memory SEIR-H Model.

    Compartments & Latent States:
    - S: Susceptible individuals
    - E: Exposed individuals
    - I: Infectious individuals
    - H: Currently occupied hospital beds (stock)
    - R: Removed individuals
    - M: Latent dimensionless perceived risk / memory state

    System Equations:
        Adm_sim(t) = rho * gamma * I(t)   [Daily hospital admissions flow]
        beta_eff(M) = beta0 / (1 + k * M)
        dS/dt = -beta_eff * S * I / N
        dE/dt =  beta_eff * S * I / N - sigma * E
        dI/dt =  sigma * E - gamma * I
        dH/dt =  Adm_sim - delta * H
        dR/dt =  (1 - rho) * gamma * I + delta * H
        dM/dt =  eta * (Adm_sim / A_ref - M)

    Conservation Invariant:
        d/dt (S + E + I + H + R) = 0
    """
    def __init__(self, N, beta0, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10, k=15.0, eta=0.033, A_ref=None):
        self.N = float(N)
        self.beta0 = float(beta0)
        self.gamma = float(gamma)
        self.sigma = float(sigma)
        self.rho = float(rho)
        self.delta = float(delta)
        self.k = float(k)
        self.eta = float(eta)
        self.A_ref = float(A_ref) if A_ref is not None else (100.0 * (self.N / 1e5))

    def rhs(self, t, y):
        S, E, I, H, R, M = y
        adm = self.rho * self.gamma * np.maximum(0.0, I)
        beta_eff = self.beta0 / (1.0 + self.k * np.maximum(0.0, M))
        inf = beta_eff * np.maximum(0.0, S) * np.maximum(0.0, I) / self.N

        dS = -inf
        dE = inf - self.sigma * np.maximum(0.0, E)
        dI = self.sigma * np.maximum(0.0, E) - self.gamma * np.maximum(0.0, I)
        dH = adm - self.delta * np.maximum(0.0, H)
        dR = (1.0 - self.rho) * self.gamma * np.maximum(0.0, I) + self.delta * np.maximum(0.0, H)
        dM = self.eta * (adm / self.A_ref - M)
        return [dS, dE, dI, dH, dR, dM]

    def observe_mask_adherence(self, M, M_min=0.20, M_max=0.95, M_50=0.50):
        """Maps perceived risk trajectory M(t) to survey mask adherence percentages."""
        return observation_link(M, M_min=M_min, M_max=M_max, M_50=M_50)

    def simulate(self, t_span, y0, t_eval):
        sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='RK45', rtol=1e-9, atol=1e-11)
        if not sol.success or (t_eval is not None and sol.y.shape[1] != len(t_eval)):
            sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='Radau', rtol=1e-8, atol=1e-10)
        if not sol.success or (t_eval is not None and sol.y.shape[1] != len(t_eval)):
            raise RuntimeError(f"ODE integration failed in EndogenousSEIRH: {sol.message}")
        admissions = self.rho * self.gamma * np.maximum(0.0, sol.y[2])
        return sol.t, sol.y, admissions


class ExogenousMobilitySEIR:
    """Model 3: Traditional Exogenous Mobility-Forced SEIR Model.

    Replaces endogenous feedback with Google Community Mobility GPS foot-traffic:
        beta_eff(t) = beta0 * max(0.05, 1.0 + alpha * Mob(t))
        dS/dt = -beta_eff(t) * S * I / N
        dE/dt =  beta_eff(t) * S * I / N - sigma * E
        dI/dt =  sigma * E - gamma * I
        dR/dt =  gamma * I
        Adm_sim(t) = rho * gamma * I(t)
    """
    def __init__(self, N, beta0, gamma=0.10, sigma=0.20, rho=0.035, alpha=1.2, mobility_func=None):
        self.N = float(N)
        self.beta0 = float(beta0)
        self.gamma = float(gamma)
        self.sigma = float(sigma)
        self.rho = float(rho)
        self.alpha = float(alpha)
        self.mobility_func = mobility_func if mobility_func is not None else (lambda t: 0.0)

    def rhs(self, t, y):
        S, E, I, R = y
        mob_val = self.mobility_func(t)
        beta_eff = self.beta0 * np.maximum(0.05, 1.0 + self.alpha * mob_val)
        inf = beta_eff * np.maximum(0.0, S) * np.maximum(0.0, I) / self.N
        dS = -inf
        dE = inf - self.sigma * np.maximum(0.0, E)
        dI = self.sigma * np.maximum(0.0, E) - self.gamma * np.maximum(0.0, I)
        dR = self.gamma * np.maximum(0.0, I)
        return [dS, dE, dI, dR]

    def observe_mask_adherence(self, M=0.0, M_min=0.20, M_max=0.95, M_50=0.50):
        """Returns baseline mask adherence since exogenous mobility SEIR lacks endogenous memory."""
        return observation_link(M, M_min=M_min, M_max=M_max, M_50=M_50)

    def simulate(self, t_span, y0, t_eval):
        sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='RK45', rtol=1e-9, atol=1e-11)
        if not sol.success:
            raise RuntimeError(f"ODE integration failed in ExogenousMobilitySEIR: {sol.message}")
        admissions = self.rho * self.gamma * sol.y[2]
        return sol.t, sol.y, admissions


class FatigueSEIRHF:
    """Model 4: Behavioral Fatigue & Waning Vigilance SEIR-H-F Model.

    Couples risk memory M(t) with cumulative behavioral burnout F(t):
        dF/dt = mu * M - theta * F
        beta_eff(M, F) = beta0 / (1 + k * M * exp(-lambda * F))
        Adm_sim(t) = rho * gamma * I(t)
        dM/dt = eta * (Adm_sim / A_ref - M)
        dH/dt = Adm_sim - delta * H
        dR/dt = (1 - rho) * gamma * I + delta * H
    """
    def __init__(self, N, beta0, gamma=0.10, sigma=0.20, rho=0.035, delta=0.10,
                 k=15.0, eta=0.033, mu=0.02, theta=0.01, lam=1.2, A_ref=None):
        self.N = float(N)
        self.beta0 = float(beta0)
        self.gamma = float(gamma)
        self.sigma = float(sigma)
        self.rho = float(rho)
        self.delta = float(delta)
        self.k = float(k)
        self.eta = float(eta)
        self.mu = float(mu)
        self.theta = float(theta)
        self.lam = float(lam)
        self.A_ref = float(A_ref) if A_ref is not None else (100.0 * (self.N / 1e5))

    def rhs(self, t, y):
        S, E, I, H, R, M, F = y
        adm = self.rho * self.gamma * np.maximum(0.0, I)
        beta_eff = self.beta0 / (1.0 + self.k * np.maximum(0.0, M) * np.exp(-self.lam * np.maximum(0.0, F)))
        inf = beta_eff * np.maximum(0.0, S) * np.maximum(0.0, I) / self.N

        dS = -inf
        dE = inf - self.sigma * np.maximum(0.0, E)
        dI = self.sigma * np.maximum(0.0, E) - self.gamma * np.maximum(0.0, I)
        dH = adm - self.delta * np.maximum(0.0, H)
        dR = (1.0 - self.rho) * self.gamma * np.maximum(0.0, I) + self.delta * np.maximum(0.0, H)
        dM = self.eta * (adm / self.A_ref - M)
        dF = self.mu * np.maximum(0.0, M) - self.theta * F
        return [dS, dE, dI, dH, dR, dM, dF]

    def observe_mask_adherence(self, M, M_min=0.20, M_max=0.95, M_50=0.50):
        """Maps perceived risk trajectory M(t) to survey mask adherence percentages."""
        return observation_link(M, M_min=M_min, M_max=M_max, M_50=M_50)

    def simulate(self, t_span, y0, t_eval):
        sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='RK45', rtol=1e-9, atol=1e-11)
        if not sol.success or (t_eval is not None and sol.y.shape[1] != len(t_eval)):
            sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='Radau', rtol=1e-8, atol=1e-10)
        if not sol.success or (t_eval is not None and sol.y.shape[1] != len(t_eval)):
            raise RuntimeError(f"ODE integration failed in FatigueSEIRHF: {sol.message}")
        admissions = self.rho * self.gamma * np.maximum(0.0, sol.y[2])
        return sol.t, sol.y, admissions


class FatigueSIRSHF:
    """Model 4B: Open Waning-Immunity Behavioral Fatigue SIRS-H-F Model.

    Extends severity-memory and behavioral burnout to an open waning-immunity
    system possessing an interior endemic steady state (S*, I*, H*, M*, F*)
    capable of undergoing a supercritical Hopf bifurcation into stable limit cycles.
    Uses flow-calibrated reference admission scale A_ref = 10 * (N / 1e5) = 1e-4 * N
    by default (Phase 3 Methodological Audit).

    Compartments & Latent States:
    - S: Susceptible individuals
    - I: Infectious individuals
    - H: Currently occupied hospital beds (stock)
    - R: Recovered individuals (waning immunity back to S at rate omega)
    - M: Latent dimensionless perceived risk / memory state
    - F: Latent dimensionless behavioral fatigue / burnout state

    System Equations:
        Adm_sim(t) = rho * gamma * I(t)
        beta_eff(M, F) = beta0 / (1 + k * M * exp(-lambda * F))
        dS/dt = -beta_eff * S * I / N + omega * R
        dI/dt =  beta_eff * S * I / N - gamma * I
        dH/dt =  Adm_sim - delta * H
        dR/dt =  (1 - rho) * gamma * I + delta * H - omega * R
        dM/dt =  eta * (Adm_sim / A_ref - M)
        dF/dt =  mu * M - theta * F

    Conservation Invariant:
        d/dt (S + I + H + R) = 0
    """
    def __init__(self, N, beta0=0.45, gamma=0.10, rho=0.035, delta=0.10,
                 omega=0.003, k=20.0, eta=0.10, mu=0.04, theta=0.02, lam=2.0, A_ref=None):
        self.N = float(N)
        self.beta0 = float(beta0)
        self.gamma = float(gamma)
        self.rho = float(rho)
        self.delta = float(delta)
        self.omega = float(omega)
        self.k = float(k)
        self.eta = float(eta)
        self.mu = float(mu)
        self.theta = float(theta)
        self.lam = float(lam)
        self.A_ref = float(A_ref) if A_ref is not None else (10.0 * (self.N / 1e5))

    def rhs(self, t, y):
        """Computes time derivatives [dS, dI, dH, dR, dM, dF] for the open SIRS-H-F system."""
        S, I, H, R, M, F = y
        S_pos = np.maximum(0.0, S)
        I_pos = np.maximum(0.0, I)
        H_pos = np.maximum(0.0, H)
        R_pos = np.maximum(0.0, R)
        M_pos = np.maximum(0.0, M)
        F_pos = np.maximum(0.0, F)

        adm = self.rho * self.gamma * I_pos
        beta_eff = self.beta0 / (1.0 + self.k * M_pos * np.exp(-self.lam * F_pos))
        inf = beta_eff * S_pos * I_pos / self.N

        dS = -inf + self.omega * R_pos
        dI = inf - self.gamma * I_pos
        dH = adm - self.delta * H_pos
        dR = (1.0 - self.rho) * self.gamma * I_pos + self.delta * H_pos - self.omega * R_pos
        dM = self.eta * (adm / self.A_ref - M)
        dF = self.mu * M_pos - self.theta * F
        return [dS, dI, dH, dR, dM, dF]

    def observe_mask_adherence(self, M, M_min=0.20, M_max=0.95, M_50=0.50):
        """Maps perceived risk trajectory M(t) to survey mask adherence percentages."""
        return observation_link(M, M_min=M_min, M_max=M_max, M_50=M_50)

    def simulate(self, t_span, y0, t_eval):
        """Integrates the SIRS-H-F ODEs (RK45 with Radau fallback) and returns (t, y, admissions)."""
        sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='RK45', rtol=1e-9, atol=1e-11)
        if not sol.success or (t_eval is not None and sol.y.shape[1] != len(t_eval)):
            sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='Radau', rtol=1e-8, atol=1e-10)
        if not sol.success or (t_eval is not None and sol.y.shape[1] != len(t_eval)):
            raise RuntimeError(f"ODE integration failed in FatigueSIRSHF: {sol.message}")
        admissions = self.rho * self.gamma * np.maximum(0.0, sol.y[1])
        return sol.t, sol.y, admissions


class SVIRRiskCompensation:
    """Model 5: SVIR Risk Compensation & Behavioral Disinhibition Model.

    Models differential contact vigilance between unvaccinated (k_S) and vaccinated (k_V) cohorts:
        dS/dt = -beta_S * S * I / N - nu(t) * S
        dV/dt =  nu(t) * S - beta_V * V * I / N
        dI/dt =  beta_S * S * I / N + beta_V * V * I / N - gamma * I
        dR/dt =  gamma * I
        dM/dt =  eta * (Adm_sim / A_ref - M)

    where:
        beta_S = beta0 / (1 + k_S * M)
        beta_V = (1 - epsilon) * beta0 / (1 + k_V * M)
        Adm_sim = rho * gamma * I
    """
    def __init__(
        self, N, beta0, gamma=0.10, kS=15.0, kV=5.0,
        epsilon=0.75, eta=0.033, rho=0.035, vax_rate_func=None, A_ref=None
    ):
        self.N = float(N)
        self.beta0 = float(beta0)
        self.gamma = float(gamma)
        self.kS = float(kS)
        self.kV = float(kV)
        self.epsilon = float(epsilon)
        self.eta = float(eta)
        self.rho = float(rho)
        self.vax_rate_func = vax_rate_func if vax_rate_func is not None else (lambda t: 0.0)
        self.A_ref = float(A_ref) if A_ref is not None else (100.0 * (self.N / 1e5))

    def forces_of_infection(self, M):
        """Computes per-contact infection hazards (lambda_S, lambda_V) at risk level M."""
        M_pos = np.maximum(0.0, M)
        lambda_S = self.beta0 / (1.0 + self.kS * M_pos)
        lambda_V = (1.0 - self.epsilon) * self.beta0 / (1.0 + self.kV * M_pos)
        return lambda_S, lambda_V

    def rhs(self, t, y):
        """Evaluates 5-compartment [S, V, I, R, M] ODE right-hand side."""
        S, V, I, R, M = y
        nu = self.vax_rate_func(t)
        I_pos = np.maximum(0.0, I)
        S_pos = np.maximum(0.0, S)
        V_pos = np.maximum(0.0, V)
        adm = self.rho * self.gamma * I_pos

        beta_S, beta_V = self.forces_of_infection(M)
        inf_S = beta_S * S_pos * I_pos / self.N
        inf_V = beta_V * V_pos * I_pos / self.N

        dS = -inf_S - nu * S_pos
        dV = nu * S_pos - inf_V
        dI = inf_S + inf_V - self.gamma * I_pos
        dR = self.gamma * I_pos
        dM = self.eta * (adm / self.A_ref - M)
        return [dS, dV, dI, dR, dM]

    def observe_mask_adherence(self, M, M_min=0.20, M_max=0.95, M_50=0.50):
        """Maps perceived risk trajectory M(t) to survey mask adherence percentages."""
        return observation_link(M, M_min=M_min, M_max=M_max, M_50=M_50)

    def simulate(self, t_span, y0, t_eval):
        """Integrates SVIRRiskCompensation with RK45 and Radau stiff fallback."""
        sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='RK45', rtol=1e-9, atol=1e-11)
        if not sol.success or (t_eval is not None and sol.y.shape[1] != len(t_eval)):
            sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='Radau', rtol=1e-8, atol=1e-10)
        if not sol.success or (t_eval is not None and sol.y.shape[1] != len(t_eval)):
            raise RuntimeError(f"ODE integration failed in SVIRRiskCompensation: {sol.message}")
        admissions = self.rho * self.gamma * np.maximum(0.0, sol.y[2])
        return sol.t, sol.y, admissions


class FunkAwarenessSEIR:
    """Model 6: Dynamic Population Awareness Model (Funk et al. 2009 / Student Guide Eqs 26-29).

    Partitions susceptible and infectious individuals into unaware and aware cohorts:
    - S_U: Susceptible Unaware
    - S_A: Susceptible Aware (attenuated susceptibility: q = 1 - sigma_A)
    - I_U: Infected Unaware
    - I_A: Infected Aware
    - R: Recovered

    Total active infectious cohort: I = I_U + I_A
    Total population conservation: N = S_U + S_A + I_U + I_A + R

    System Equations (5-compartment):
        inf_U = beta0 * S_U * I / N
        inf_A = q * beta0 * S_A * I / N
        info_S = alpha * S_U * I / N
        info_I = alpha * I_U * I / N
        peer_S = rho_A * S_U * (S_A + I_A) / N
        decay_S = mu_A * S_A
        decay_I = mu_A * I_A

        dS_U/dt = -inf_U - info_S - peer_S + decay_S
        dS_A/dt = -inf_A + info_S + peer_S - decay_S
        dI_U/dt =  inf_U - info_I - gamma * I_U + decay_I
        dI_A/dt =  inf_A + info_I - gamma * I_A - decay_I
        dR/dt   =  gamma * (I_U + I_A)

    Also supports pedagogical 4-compartment reduction [S_U, S_A, I, R] (Student Guide Eqs 26-29):
        dS_U/dt = -beta0 * S_U * I / N - alpha * S_U * I / N - rho_A * S_U * S_A / N + mu_A * S_A
        dS_A/dt = -q * beta0 * S_A * I / N + alpha * S_U * I / N + rho_A * S_U * S_A / N - mu_A * S_A
        dI/dt   =  beta0 * S_U * I / N + q * beta0 * S_A * I / N - gamma * I
        dR/dt   =  gamma * I

    Parameters
    ----------
    N : float
        Total population invariant.
    beta0 : float, default=0.35
        Baseline contact / transmission rate for unaware individuals (day^-1).
    gamma : float, default=0.10
        Clearance / recovery rate (day^-1).
    sigma_A : float, default=0.50
        Protective susceptibility reduction of aware individuals (0 <= sigma_A <= 1),
        yielding relative transmission factor q = 1 - sigma_A.
    alpha : float, default=0.10
        Information transmission rate from observing infected individuals (day^-1).
    mu_A : float, default=0.05
        Awareness decay / forgetting rate (day^-1).
    rho_A : float, default=0.05
        Peer-to-peer / social communication awareness transmission rate (day^-1).
    rho : float, default=0.035
        Inpatient hospital admission fraction for simulated admissions flow.
    """
    def __init__(self, N, beta0=0.35, gamma=0.10, sigma_A=0.50, alpha=0.10, mu_A=0.05, rho_A=0.05, rho=0.035):
        self.N = float(N)
        self.beta0 = float(beta0)
        self.gamma = float(gamma)
        self.sigma_A = float(sigma_A)
        self.alpha = float(alpha)
        self.mu_A = float(mu_A)
        self.rho_A = float(rho_A)
        self.rho = float(rho)

    @property
    def q(self):
        """Relative susceptibility factor: q = 1 - sigma_A."""
        return float(np.maximum(0.0, 1.0 - self.sigma_A))

    def rhs(self, t, y):
        if len(y) == 5:
            # Full 5-compartment awareness system: [S_U, S_A, I_U, I_A, R]
            SU, SA, IU, IA, R = y
            I = np.maximum(0.0, IU) + np.maximum(0.0, IA)
            A = np.maximum(0.0, SA) + np.maximum(0.0, IA)
            q = self.q

            inf_U = self.beta0 * np.maximum(0.0, SU) * I / self.N
            inf_A = q * self.beta0 * np.maximum(0.0, SA) * I / self.N

            info_S = self.alpha * np.maximum(0.0, SU) * I / self.N
            info_I = self.alpha * np.maximum(0.0, IU) * I / self.N

            peer_S = self.rho_A * np.maximum(0.0, SU) * A / self.N

            decay_S = self.mu_A * np.maximum(0.0, SA)
            decay_I = self.mu_A * np.maximum(0.0, IA)

            dSU = -inf_U - info_S - peer_S + decay_S
            dSA = -inf_A + info_S + peer_S - decay_S
            dIU = inf_U - info_I - self.gamma * np.maximum(0.0, IU) + decay_I
            dIA = inf_A + info_I - self.gamma * np.maximum(0.0, IA) - decay_I
            dR = self.gamma * (np.maximum(0.0, IU) + np.maximum(0.0, IA))
            return [dSU, dSA, dIU, dIA, dR]

        elif len(y) == 4:
            # Pedagogical 4-compartment system (Student Guide Eqs 26-29 with aggregated I)
            SU, SA, I, R = y
            I_pos = np.maximum(0.0, I)
            q = self.q

            inf_U = self.beta0 * np.maximum(0.0, SU) * I_pos / self.N
            inf_A = q * self.beta0 * np.maximum(0.0, SA) * I_pos / self.N

            info_S = self.alpha * np.maximum(0.0, SU) * I_pos / self.N
            peer_S = self.rho_A * np.maximum(0.0, SU) * np.maximum(0.0, SA) / self.N
            decay_S = self.mu_A * np.maximum(0.0, SA)

            dSU = -inf_U - info_S - peer_S + decay_S
            dSA = -inf_A + info_S + peer_S - decay_S
            dI = inf_U + inf_A - self.gamma * I_pos
            dR = self.gamma * I_pos
            return [dSU, dSA, dI, dR]
        else:
            raise ValueError(f"State vector y must have 4 or 5 elements, got {len(y)}")

    def observe_mask_adherence(self, awareness_fraction, M_min=0.20, M_max=0.95, M_50=0.50):
        """Maps awareness fraction A(t)/N to survey mask adherence percentage."""
        return observation_link(awareness_fraction, M_min=M_min, M_max=M_max, M_50=M_50)

    def simulate(self, t_span, y0, t_eval):
        sol = solve_ivp(self.rhs, t_span, y0, t_eval=t_eval, method='RK45', rtol=1e-9, atol=1e-11)
        if not sol.success:
            raise RuntimeError(f"ODE integration failed in FunkAwarenessSEIR: {sol.message}")
        if len(y0) == 5:
            active_I = sol.y[2] + sol.y[3]
        else:
            active_I = sol.y[2]
        admissions = self.rho * self.gamma * active_I
        return sol.t, sol.y, admissions
