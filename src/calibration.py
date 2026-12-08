"""Model Calibration, Optimization, and Evaluation Pipeline.

Implements two-stage numerical optimization (Differential Evolution + L-BFGS-B polish)
for fitting compartmental behavioral epidemic models to empirical hospitalization flows
and survey adherence metrics, alongside formal statistical scoring (AIC, BIC, MAE, Peak errors).
Supports polymorphic calibration across BaselineSEIR, ExogenousMobilitySEIR, EndogenousSEIRH,
FatigueSEIRHF, FatigueSIRSHF, SVIRRiskCompensation, and FunkAwarenessSEIR.
"""

import numpy as np
import pandas as pd
from scipy.optimize import differential_evolution, minimize
from src.models import EndogenousSEIRH, observation_link


DEFAULT_BOUNDS = [
    (0.20, 0.60),   # beta0: baseline contact transmission rate (day^-1)
    (2.0, 50.0),    # k: dimensionless fear sensitivity
    (0.008, 0.15),  # eta: public memory fading rate (day^-1)
    (0.015, 0.06),  # rho: clinical hospitalization fraction
    (1.0, 50.0)     # I0: initial seed infections
]


def joint_loss(
    theta, model_cls, N, t_eval, obs_adm, obs_mask, stderr_mask,
    A_ref=None, w_M=1.0, mobility_func=None, vax_rate_func=None, y0_override=None
):
    """Joint Maximum Likelihood objective function with Poisson dispersion and survey stderr weighting.

    Loss Formulation:
        L(theta) = sum [ (Adm_sim - Adm_obs) / sigma_Adm ]^2
                 + w_M * sum [ (M_obs_sim - M_obs) / sigma_M ]^2

    where:
        sigma_Adm(t) = max(2.0, sqrt(max(0.0, Adm_obs(t))))  [Poisson dispersion weighting]
        sigma_M(t) = max(1e-4, stderr_mask(t))               [Inverse-variance survey weighting]
        M_obs_sim(t) = g(M(t)) = M_min + (M_max - M_min) * (M / (M + M_50))

    Parameters
    ----------
    theta : tuple or list or np.ndarray
        Parameter vector.
    model_cls : class
        Model class (e.g. EndogenousSEIRH, BaselineSEIR, ExogenousMobilitySEIR).
    N : float
        Total population invariant.
    t_eval : np.ndarray
        Evaluation time grid in days.
    obs_adm : np.ndarray
        Observed daily hospital admissions flow.
    obs_mask : np.ndarray
        Observed survey mask adherence proportions in [0, 1].
    stderr_mask : np.ndarray
        Observed survey standard error estimates.
    A_ref : float, optional
        Reference hospitalization normalization constant. Default: 100 * (N / 1e5).
    w_M : float, default=1.0
        Relative weight assigned to behavioral survey loss.
    mobility_func : callable, optional
        Time-dependent mobility function for ExogenousMobilitySEIR.
    vax_rate_func : callable, optional
        Time-dependent vaccination rate function nu(t) for SVIRRiskCompensation.
    y0_override : sequence, optional
        Optional initial state vector overriding default initial V0/R0/M0 in SVIRRiskCompensation.

    Returns
    -------
    float
        Weighted joint residual sum of squares loss.
    """
    gamma = 0.10
    delta = 0.10
    sigma = 0.20

    cls_name = getattr(model_cls, '__name__', str(model_cls))

    try:
        if cls_name == 'BaselineSEIR':
            if len(theta) == 3:
                beta0, rho, I0 = theta
            elif len(theta) == 5:
                beta0, _, _, rho, I0 = theta
            else:
                beta0, rho, I0 = theta[0], theta[1], theta[2]

            if I0 <= 0 or I0 >= N or beta0 <= 0 or rho <= 0:
                return 1e12

            y0 = [N - I0, 0.0, I0, 0.0]
            model = model_cls(N=N, beta0=beta0, gamma=gamma, sigma=sigma, rho=rho)
            _, _, sim_adm = model.simulate((t_eval[0], t_eval[-1]), y0, t_eval)
            sim_mask = np.full_like(sim_adm, 0.20)

        elif cls_name == 'ExogenousMobilitySEIR':
            if len(theta) == 4:
                beta0, alpha, rho, I0 = theta
            elif len(theta) == 5:
                beta0, alpha, _, rho, I0 = theta
            else:
                beta0, alpha, rho, I0 = theta[0], theta[1], theta[2], theta[3]

            if I0 <= 0 or I0 >= N or beta0 <= 0 or rho <= 0:
                return 1e12

            y0 = [N - I0, 0.0, I0, 0.0]
            model = model_cls(
                N=N, beta0=beta0, gamma=gamma, sigma=sigma, rho=rho,
                alpha=alpha, mobility_func=mobility_func
            )
            _, _, sim_adm = model.simulate((t_eval[0], t_eval[-1]), y0, t_eval)
            sim_mask = np.full_like(sim_adm, 0.20)

        elif cls_name == 'EndogenousSEIRH':
            beta0, k, eta, rho, I0 = theta[:5]
            H0 = (rho * gamma * I0) / delta
            S0 = N - I0 - H0
            if S0 <= 0 or I0 <= 0 or H0 < 0 or beta0 <= 0 or rho <= 0 or k < 0 or eta <= 0:
                return 1e12

            y0 = [S0, 0.0, I0, H0, 0.0, 0.0]
            model = model_cls(
                N=N, beta0=beta0, gamma=gamma, sigma=sigma, rho=rho,
                delta=delta, k=k, eta=eta, A_ref=A_ref
            )
            _, y, sim_adm = model.simulate((t_eval[0], t_eval[-1]), y0, t_eval)
            sim_M = y[5]
            sim_mask = observation_link(sim_M)

        elif cls_name == 'FatigueSEIRHF':
            if len(theta) == 8:
                beta0, k, eta, rho, I0, mu, theta_f, lam = theta
            elif len(theta) == 5:
                beta0, k, eta, rho, I0 = theta
                mu, theta_f, lam = 0.02, 0.01, 1.2
            else:
                raise ValueError(f"FatigueSEIRHF expects 5 or 8 parameters, got {len(theta)}")
            H0 = (rho * gamma * I0) / delta
            S0 = N - I0 - H0
            if (S0 <= 0 or I0 <= 0 or H0 < 0 or beta0 <= 0 or rho <= 0
                    or k < 0 or eta <= 0 or mu < 0 or theta_f < 0 or lam < 0):
                return 1e12

            y0 = [S0, 0.0, I0, H0, 0.0, 0.0, 0.0]
            model = model_cls(
                N=N, beta0=beta0, gamma=gamma, sigma=sigma, rho=rho,
                delta=delta, k=k, eta=eta, mu=mu, theta=theta_f, lam=lam, A_ref=A_ref
            )
            _, y, sim_adm = model.simulate((t_eval[0], t_eval[-1]), y0, t_eval)
            sim_M = y[5]
            sim_mask = observation_link(sim_M)

        elif cls_name == 'FatigueSIRSHF':
            if len(theta) == 9:
                beta0, k, eta, rho, I0, mu, theta_f, lam, omega = theta
            elif len(theta) == 8:
                beta0, k, eta, rho, I0, mu, theta_f, lam = theta
                omega = 0.003
            elif len(theta) == 5:
                beta0, k, eta, rho, I0 = theta
                mu, theta_f, lam, omega = 0.04, 0.02, 2.0, 0.003
            else:
                raise ValueError(f"FatigueSIRSHF expects 5, 8, or 9 parameters, got {len(theta)}")
            H0 = (rho * gamma * I0) / delta
            S0 = N - I0 - H0
            if (S0 <= 0 or I0 <= 0 or H0 < 0 or beta0 <= 0 or rho <= 0
                    or k < 0 or eta <= 0 or mu < 0 or theta_f < 0 or lam < 0 or omega < 0):
                return 1e12

            y0 = [S0, I0, H0, 0.0, 0.0, 0.0]
            model = model_cls(
                N=N, beta0=beta0, gamma=gamma, rho=rho, delta=delta, omega=omega,
                k=k, eta=eta, mu=mu, theta=theta_f, lam=lam, A_ref=A_ref
            )
            _, y, sim_adm = model.simulate((t_eval[0], t_eval[-1]), y0, t_eval)
            sim_M = y[4]
            sim_mask = observation_link(sim_M)

        elif cls_name == 'SVIRRiskCompensation':
            if len(theta) == 7:
                beta0, kS, kV, epsilon, eta, rho, I0 = theta
            elif len(theta) == 5:
                beta0, kS, eta, rho, I0 = theta
                kV, epsilon = 0.5 * kS, 0.75
            else:
                raise ValueError(f"SVIRRiskCompensation expects 5 or 7 parameters, got {len(theta)}")

            if (beta0 <= 0 or kS < 0 or kV < 0 or not (0.0 <= epsilon <= 1.0)
                    or eta <= 0 or rho <= 0 or I0 <= 0):
                return 1e12

            if y0_override is not None and len(y0_override) == 5:
                V0_ov = float(y0_override[1])
                R0_ov = float(y0_override[3])
                M0_ov = float(y0_override[4])
                S0 = N - V0_ov - I0 - R0_ov
                y0 = [S0, V0_ov, I0, R0_ov, M0_ov]
            else:
                S0 = N - I0
                y0 = [S0, 0.0, I0, 0.0, 0.0]

            if S0 <= 0 or y0[1] < 0 or y0[3] < 0 or y0[4] < 0:
                return 1e12

            model = model_cls(
                N=N, beta0=beta0, gamma=gamma, kS=kS, kV=kV, epsilon=epsilon,
                eta=eta, rho=rho, vax_rate_func=vax_rate_func, A_ref=A_ref
            )
            _, y, sim_adm = model.simulate((t_eval[0], t_eval[-1]), y0, t_eval)
            sim_mask = observation_link(y[4])

        elif cls_name == 'FunkAwarenessSEIR':
            beta0 = theta[0]
            rho = theta[1] if len(theta) > 1 else 0.035
            I0 = theta[2] if len(theta) > 2 else 20.0
            if I0 <= 0 or I0 >= N or beta0 <= 0 or rho <= 0:
                return 1e12

            y0 = [N - I0, 0.0, I0, 0.0, 0.0]
            model = model_cls(N=N, beta0=beta0, rho=rho)
            _, y, sim_adm = model.simulate((t_eval[0], t_eval[-1]), y0, t_eval)
            awareness_frac = (y[1] + y[3]) / N
            sim_mask = observation_link(awareness_frac)

        else:
            # General fallback to EndogenousSEIRH signature
            beta0, k, eta, rho, I0 = theta[:5]
            H0 = (rho * gamma * I0) / delta
            S0 = N - I0 - H0
            if S0 <= 0 or I0 <= 0 or H0 < 0:
                return 1e12

            y0 = [S0, 0.0, I0, H0, 0.0, 0.0]
            model = model_cls(
                N=N, beta0=beta0, gamma=gamma, sigma=sigma, rho=rho,
                delta=delta, k=k, eta=eta, A_ref=A_ref
            )
            _, y, sim_adm = model.simulate((t_eval[0], t_eval[-1]), y0, t_eval)
            sim_M = y[5] if len(y) > 5 else 0.0
            sim_mask = observation_link(sim_M)

        # Check for numerical instability or NaNs in simulation output
        if np.any(np.isnan(sim_adm)) or np.any(np.isinf(sim_adm)) or np.any(np.isnan(sim_mask)):
            return 1e12

    except Exception:
        return 1e12

    obs_adm_arr = np.asarray(obs_adm, dtype=float)
    obs_mask_arr = np.asarray(obs_mask, dtype=float)
    stderr_arr = np.asarray(stderr_mask, dtype=float)

    # Poisson dispersion weighting on flow admissions (filter for finite data)
    valid_adm = np.isfinite(obs_adm_arr) & np.isfinite(sim_adm)
    if not np.any(valid_adm):
        return 1e12
    sigma_adm = np.maximum(2.0, np.sqrt(np.maximum(0.0, obs_adm_arr[valid_adm])))
    loss_adm = np.sum(((sim_adm[valid_adm] - obs_adm_arr[valid_adm]) / sigma_adm) ** 2)

    # Inverse-variance weighting on mask adherence (filter for finite data)
    valid_mask = np.isfinite(obs_mask_arr) & np.isfinite(sim_mask)
    if np.any(valid_mask) and w_M > 0:
        sigma_mask = np.maximum(1e-4, stderr_arr[valid_mask])
        loss_mask = np.sum(((sim_mask[valid_mask] - obs_mask_arr[valid_mask]) / sigma_mask) ** 2)
    else:
        loss_mask = 0.0

    total_loss = float(loss_adm + w_M * loss_mask)
    if np.isnan(total_loss) or np.isinf(total_loss):
        return 1e12
    return total_loss


def calibrate_model(
    N,
    t_eval,
    obs_adm,
    obs_mask,
    stderr_mask,
    model_cls=EndogenousSEIRH,
    A_ref=None,
    bounds=None,
    popsize=25,
    maxiter=1000,
    recombination=0.8,
    seed=42,
    polish=True,
    w_M=1.0,
    mobility_func=None,
    vax_rate_func=None,
    y0_override=None
):
    """Two-Stage Optimization: Differential Evolution global exploration + L-BFGS-B polishing.

    Stage 1: Global Differential Evolution explores parameter space to escape local minima.
    Stage 2: Local gradient polishing via L-BFGS-B refines candidate to machine precision.
    Polymorphically adapts bounds and parameter naming to the provided model class.

    Parameters
    ----------
    N : float
        Total population.
    t_eval : np.ndarray
        Calendar day indices array.
    obs_adm : np.ndarray
        Observed daily admissions flow.
    obs_mask : np.ndarray
        Observed survey mask adherence.
    stderr_mask : np.ndarray
        Standard error of mask adherence observations.
    model_cls : class, default=EndogenousSEIRH
        Compartmental model class.
    A_ref : float, optional
        Reference admission capacity threshold.
    bounds : list of tuples, optional
        Search bounds for parameter vector.
    popsize : int, default=25
        Differential evolution population size multiplier.
    maxiter : int, default=1000
        Maximum DE generations.
    recombination : float, default=0.8
        Differential evolution recombination constant.
    seed : int, default=42
        Random seed for reproducibility.
    polish : bool, default=True
        Whether to perform Stage 2 L-BFGS-B polish.
    w_M : float, default=1.0
        Survey weight in joint loss.
    mobility_func : callable, optional
        Time-dependent mobility function for ExogenousMobilitySEIR.
    vax_rate_func : callable, optional
        Time-dependent vaccination rollout velocity function for SVIRRiskCompensation.
    y0_override : sequence, optional
        Optional initial state override for SVIRRiskCompensation.

    Returns
    -------
    dict
        Dictionary containing optimal parameter vector 'theta', 'loss', 'de_result', 'opt_result'.
    """
    cls_name = getattr(model_cls, '__name__', str(model_cls))

    if bounds is None:
        if cls_name == 'BaselineSEIR':
            bounds = [
                (0.20, 0.60),   # beta0
                (0.015, 0.06),  # rho
                (1.0, 50.0)     # I0
            ]
            param_names = ['beta0', 'rho', 'I0']
        elif cls_name == 'ExogenousMobilitySEIR':
            bounds = [
                (0.20, 0.60),   # beta0
                (0.5, 2.5),     # alpha
                (0.015, 0.06),  # rho
                (1.0, 50.0)     # I0
            ]
            param_names = ['beta0', 'alpha', 'rho', 'I0']
        elif cls_name in ('FatigueSEIRHF', 'FatigueSIRSHF'):
            bounds = [
                (0.20, 0.60),   # beta0
                (2.0, 50.0),    # k
                (0.008, 0.15),  # eta
                (0.015, 0.06),  # rho
                (1.0, 50.0),    # I0
                (0.005, 0.05),  # mu
                (0.002, 0.02),  # theta
                (0.5, 3.0)      # lam
            ]
            param_names = ['beta0', 'k', 'eta', 'rho', 'I0', 'mu', 'theta', 'lam']
        elif cls_name == 'SVIRRiskCompensation':
            bounds = [
                (0.20, 0.65),    # beta0
                (2.0, 50.0),     # kS
                (0.0, 50.0),     # kV
                (0.30, 0.95),    # epsilon
                (0.008, 0.15),   # eta
                (0.015, 0.06),   # rho
                (1.0, 5000.0)    # I0
            ]
            param_names = ['beta0', 'kS', 'kV', 'epsilon', 'eta', 'rho', 'I0']
        elif cls_name == 'FunkAwarenessSEIR':
            bounds = [
                (0.20, 0.60),   # beta0
                (0.015, 0.06),  # rho
                (1.0, 50.0)     # I0
            ]
            param_names = ['beta0', 'rho', 'I0']
        else:
            bounds = DEFAULT_BOUNDS
            param_names = ['beta0', 'k', 'eta', 'rho', 'I0']
    else:
        if len(bounds) == 3:
            param_names = ['beta0', 'rho', 'I0']
        elif len(bounds) == 4:
            param_names = ['beta0', 'alpha', 'rho', 'I0']
        elif len(bounds) == 5:
            param_names = ['beta0', 'k', 'eta', 'rho', 'I0']
        elif len(bounds) == 7:
            param_names = ['beta0', 'kS', 'kV', 'epsilon', 'eta', 'rho', 'I0']
        elif len(bounds) == 8:
            param_names = ['beta0', 'k', 'eta', 'rho', 'I0', 'mu', 'theta', 'lam']
        elif len(bounds) == 9:
            param_names = ['beta0', 'k', 'eta', 'rho', 'I0', 'mu', 'theta', 'lam', 'omega']
        else:
            param_names = [f'param_{i}' for i in range(len(bounds))]

    args = (
        model_cls, N, t_eval, obs_adm, obs_mask, stderr_mask,
        A_ref, w_M, mobility_func, vax_rate_func, y0_override
    )

    # Stage 1: Global Differential Evolution
    res_de = differential_evolution(
        joint_loss,
        bounds,
        args=args,
        strategy='best1bin',
        maxiter=maxiter,
        popsize=popsize,
        recombination=recombination,
        seed=seed,
        disp=False
    )

    best_theta = res_de.x
    best_loss = res_de.fun
    res_opt = None

    # Stage 2: Local Gradient Polishing (L-BFGS-B)
    if polish:
        res_opt = minimize(
            joint_loss,
            res_de.x,
            args=args,
            method='L-BFGS-B',
            bounds=bounds,
            options={'ftol': 1e-12, 'gtol': 1e-8}
        )
        if res_opt.fun < best_loss:
            best_theta = res_opt.x
            best_loss = res_opt.fun

    params_dict = dict(zip(param_names, [float(v) for v in best_theta]))

    return {
        'theta': best_theta,
        'params': params_dict,
        'loss': float(best_loss),
        'de_result': res_de,
        'opt_result': res_opt
    }


def compute_aic(obs, sim, p, corrected=True):
    """Computes Akaike Information Criterion (AIC) or corrected AIC (AICc).

    Formula:
        AIC = 2p + T * ln(RSS / T)
        AICc = AIC + 2p(p + 1) / (T - p - 1)

    Parameters
    ----------
    obs : array-like
        Observed target series.
    sim : array-like
        Simulated model output series.
    p : int
        Number of estimated parameters.
    corrected : bool, default=True
        Whether to return small-sample corrected AICc.

    Returns
    -------
    float
        AIC or AICc score.
    """
    obs_arr = np.asarray(obs, dtype=float)
    sim_arr = np.asarray(sim, dtype=float)
    valid = np.isfinite(obs_arr) & np.isfinite(sim_arr)
    T = int(np.sum(valid))
    if T == 0:
        return 1e12

    rss = np.sum((obs_arr[valid] - sim_arr[valid]) ** 2)
    rss = max(1e-12, float(rss))

    aic_base = 2.0 * p + T * np.log(rss / T)
    if not corrected or (T - p - 1) <= 0:
        return float(aic_base)
    correction = (2.0 * p * (p + 1.0)) / (T - p - 1.0)
    return float(aic_base + correction)


def compute_bic(obs, sim, p):
    """Computes Bayesian Information Criterion (BIC).

    Formula:
        BIC = p * ln(T) + T * ln(RSS / T)

    Parameters
    ----------
    obs : array-like
        Observed target series.
    sim : array-like
        Simulated model output series.
    p : int
        Number of estimated parameters.

    Returns
    -------
    float
        BIC score.
    """
    obs_arr = np.asarray(obs, dtype=float)
    sim_arr = np.asarray(sim, dtype=float)
    valid = np.isfinite(obs_arr) & np.isfinite(sim_arr)
    T = int(np.sum(valid))
    if T == 0:
        return 1e12

    rss = np.sum((obs_arr[valid] - sim_arr[valid]) ** 2)
    rss = max(1e-12, float(rss))
    return float(p * np.log(T) + T * np.log(rss / T))


def compute_mae(obs, sim):
    """Computes Mean Absolute Error (MAE).

    Formula:
        MAE = (1 / T) * sum |sim_t - obs_t|

    Parameters
    ----------
    obs : array-like
        Observed target series.
    sim : array-like
        Simulated model output series.

    Returns
    -------
    float
        Mean absolute error.
    """
    obs_arr = np.asarray(obs, dtype=float)
    sim_arr = np.asarray(sim, dtype=float)
    if len(obs_arr) == 0 or len(sim_arr) == 0:
        return 0.0
    valid = np.isfinite(obs_arr) & np.isfinite(sim_arr)
    if not np.any(valid):
        return 0.0
    return float(np.mean(np.abs(sim_arr[valid] - obs_arr[valid])))


def compute_peak_timing_error(t_eval, obs, sim):
    """Computes peak timing absolute error in calendar days.

    Handles numeric time grids, DatetimeIndex, and string date arrays seamlessly.

    Formula:
        Delta t_peak = | t_peak,sim - t_peak,obs |

    Parameters
    ----------
    t_eval : array-like
        Time indices (e.g. days from outbreak start, dates, or Timestamps).
    obs : array-like
        Observed series.
    sim : array-like
        Simulated series.

    Returns
    -------
    float
        Absolute difference in peak timing in calendar days.
    """
    obs_arr = np.asarray(obs, dtype=float)
    sim_arr = np.asarray(sim, dtype=float)
    if len(obs_arr) == 0 or len(sim_arr) == 0:
        return 0.0

    idx_obs = int(np.argmax(obs_arr))
    idx_sim = int(np.argmax(sim_arr))

    # Check if t_eval is datetime-like or contains string dates
    if isinstance(t_eval, pd.DatetimeIndex) or (
        isinstance(t_eval, pd.Series) and pd.api.types.is_datetime64_any_dtype(t_eval)
    ):
        d_obs = t_eval[idx_obs]
        d_sim = t_eval[idx_sim]
        diff = abs(d_sim - d_obs)
        return float(diff.days if hasattr(diff, 'days') else diff / np.timedelta64(1, 'D'))
    elif (
        isinstance(t_eval, (list, tuple, np.ndarray, pd.Series))
        and len(t_eval) > 0
        and isinstance(
            t_eval.iloc[0] if isinstance(t_eval, pd.Series) else t_eval[0],
            (str, pd.Timestamp)
        )
    ):
        parsed = pd.to_datetime(t_eval)
        d_obs = parsed[idx_obs]
        d_sim = parsed[idx_sim]
        diff = abs(d_sim - d_obs)
        return float(diff.days if hasattr(diff, 'days') else diff / np.timedelta64(1, 'D'))
    else:
        t_arr = np.asarray(t_eval, dtype=float)
        return float(np.abs(t_arr[idx_sim] - t_arr[idx_obs]))


def compute_peak_amplitude_error(obs, sim):
    """Computes peak amplitude percentage relative error.

    Formula:
        Delta A_peak = | Adm_peak,sim - Adm_peak,obs | / Adm_peak,obs * 100%

    Parameters
    ----------
    obs : array-like
        Observed series.
    sim : array-like
        Simulated series.

    Returns
    -------
    float
        Percentage error in peak amplitude (%).
    """
    obs_arr = np.asarray(obs, dtype=float)
    sim_arr = np.asarray(sim, dtype=float)
    if len(obs_arr) == 0 or len(sim_arr) == 0:
        return 0.0

    valid_obs = obs_arr[np.isfinite(obs_arr)]
    valid_sim = sim_arr[np.isfinite(sim_arr)]
    if len(valid_obs) == 0 or len(valid_sim) == 0:
        return 0.0

    peak_obs = float(np.max(valid_obs))
    peak_sim = float(np.max(valid_sim))

    if peak_obs <= 0:
        return 0.0
    return float(np.abs(peak_sim - peak_obs) / peak_obs * 100.0)


def evaluate_model_performance(t_eval, obs_adm, sim_adm, p):
    """Aggregates all evaluation metrics into a standardized summary dictionary.

    Metrics:
    - aic: Small-sample corrected Akaike Information Criterion
    - bic: Bayesian Information Criterion
    - mae: Mean Absolute Error
    - peak_timing_error: Peak timing discrepancy in days
    - peak_amplitude_error_pct: Peak amplitude discrepancy in %
    - rss: Residual Sum of Squares

    Parameters
    ----------
    t_eval : array-like
        Time grid.
    obs_adm : array-like
        Observed admissions.
    sim_adm : array-like
        Simulated admissions.
    p : int
        Number of estimated parameters.

    Returns
    -------
    dict
        Statistical performance metrics.
    """
    obs_arr = np.asarray(obs_adm, dtype=float)
    sim_arr = np.asarray(sim_adm, dtype=float)
    valid = np.isfinite(obs_arr) & np.isfinite(sim_arr)
    rss = float(np.sum((obs_arr[valid] - sim_arr[valid]) ** 2)) if np.any(valid) else 0.0

    return {
        'aic': compute_aic(obs_arr, sim_arr, p=p, corrected=True),
        'bic': compute_bic(obs_arr, sim_arr, p=p),
        'mae': compute_mae(obs_arr, sim_arr),
        'peak_timing_error_days': compute_peak_timing_error(t_eval, obs_arr, sim_arr),
        'peak_amplitude_error_pct': compute_peak_amplitude_error(obs_arr, sim_arr),
        'rss': rss,
        'num_observations': int(np.sum(valid)),
        'num_parameters': p
    }


def partition_train_test(df, train_end='2020-09-30', test_end='2021-04-30', state_code='MD'):
    """Chronological train/test partitioner for epidemic panel data.

    Parameters
    ----------
    df : pd.DataFrame
        Master epidemic behavior panel DataFrame.
    train_end : str, default='2020-09-30'
        End date of in-sample training window (March 1, 2020 - Sept 30, 2020).
    test_end : str, default='2021-04-30'
        End date of out-of-sample holdout test window (Oct 1, 2020 - April 30, 2021).
    state_code : str, default='MD'
        Target state code ('MD' or 'CA').

    Returns
    -------
    tuple of (pd.DataFrame, pd.DataFrame)
        (train_df, test_df)
    """
    sc_clean = state_code.strip().upper()
    sub = df[df['state_code'].astype(str).str.strip().str.upper() == sc_clean].copy()
    if len(sub) == 0:
        available = df['state_code'].unique().tolist() if 'state_code' in df.columns else []
        raise ValueError(f"State code '{state_code}' not found in DataFrame. Available states: {available}")

    sub['date'] = pd.to_datetime(sub['date'])
    sub = sub.sort_values('date').reset_index(drop=True)

    train_end_dt = pd.to_datetime(train_end)
    test_end_dt = pd.to_datetime(test_end)

    train_df = sub[sub['date'] <= train_end_dt].copy().reset_index(drop=True)
    test_df = sub[(sub['date'] > train_end_dt) & (sub['date'] <= test_end_dt)].copy().reset_index(drop=True)

    return train_df, test_df
