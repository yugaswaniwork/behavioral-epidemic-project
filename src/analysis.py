"""Nonlinear Dynamics, Bifurcation Sweeps, Wave Detection & Threshold Analysis Engine.

Implements dynamical systems analysis for behavioral epidemic models (Phases 4 and 5):
1. Automated epidemic wave peak & trough detection (`detect_epidemic_waves`, `detect_epidemic_troughs`).
2. Dynamical regime classification (`classify_epidemic_regime`: monotonic decay, single wave,
   damped multi-wave transient bursts, endemic equilibrium, limit cycles).
3. Closed SEIR-H-F transient rebound verification (`check_transient_rebound_condition`).
4. Open SIRS-H-F endemic steady-state solver, exact 5D Jacobian linearization,
   5x5 Routh-Hurwitz stability determinants (Delta_1..Delta_4), and supercritical Hopf
   bifurcation threshold solver (`find_exact_hopf_thresholds` alongside blueprint
   closed-form estimate `analytical_hopf_threshold`).
5. Multi-dimensional 2D & 3D parameter sweep engines (`run_fatigue_2d_sweep`, `run_fatigue_3d_sweep`).
6. Vaccine risk compensation & critical safety threshold E*(M) (`analytical_vaccine_safety_threshold`,
   `find_numerical_safety_threshold`, `run_svir_risk_compensation_sweep`, `run_svir_rollout_velocity_sweep`).
"""

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.signal import find_peaks

from src.models import FatigueSEIRHF, FatigueSIRSHF, SVIRRiskCompensation


def detect_epidemic_waves(admissions_series, min_distance=30, prominence_ratio=0.15):
    """Identifies multi-wave peaks and crest timing using scipy.signal.find_peaks.

    Parameters
    ----------
    admissions_series : array-like
        Simulated or observed daily admissions (or infectious prevalence) time series.
    min_distance : int, default=30
        Minimum horizontal separation in steps/days between consecutive wave crests.
    prominence_ratio : float, default=0.15
        Minimum peak prominence as a fraction of the global series maximum.

    Returns
    -------
    tuple of (np.ndarray, dict)
        (peak_indices, peak_properties)
    """
    arr = np.asarray(admissions_series, dtype=float)
    if arr.size < 3 or not np.any(np.isfinite(arr)):
        return np.array([], dtype=int), {}

    arr_clean = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    max_val = float(np.max(arr_clean))
    if max_val <= 0.0:
        return np.array([], dtype=int), {}

    prominence_thresh = max(1e-12, float(prominence_ratio) * max_val)
    peaks, props = find_peaks(
        arr_clean,
        distance=max(1, int(min_distance)),
        prominence=prominence_thresh
    )
    return peaks, props


def detect_epidemic_troughs(admissions_series, peaks=None, min_distance=30):
    """Identifies inter-wave local troughs between consecutive epidemic crests.

    Parameters
    ----------
    admissions_series : array-like
        Admissions or infection trajectory array.
    peaks : array-like, optional
        Pre-computed peak indices. If None, computed via `detect_epidemic_waves`.
    min_distance : int, default=30
        Minimum separation passed to wave detection when `peaks` is None.

    Returns
    -------
    np.ndarray
        Integer indices of inter-wave troughs.
    """
    arr = np.asarray(admissions_series, dtype=float)
    if arr.size < 3:
        return np.array([], dtype=int)

    if peaks is None:
        peaks, _ = detect_epidemic_waves(arr, min_distance=min_distance, prominence_ratio=0.05)
    peaks = np.asarray(peaks, dtype=int)
    if len(peaks) < 2:
        return np.array([], dtype=int)

    troughs = []
    for i in range(len(peaks) - 1):
        p1, p2 = int(peaks[i]), int(peaks[i + 1])
        if p2 > p1 + 1:
            sub = arr[p1:p2 + 1]
            troughs.append(p1 + int(np.argmin(sub)))
    return np.asarray(troughs, dtype=int)


def _step_distance_for_grid(t_arr, min_distance):
    """Converts a day-scale peak distance into sample steps for uniform or adaptive time grids."""
    base_dist = max(1, int(min_distance))
    if t_arr is None or len(t_arr) < 2:
        return base_dist
    t_span = float(t_arr[-1] - t_arr[0])
    if t_span <= float(base_dist):
        return base_dist
    dt_med = float(np.median(np.diff(t_arr)))
    if dt_med <= 0.0:
        return base_dist
    return max(1, int(round(float(min_distance) / dt_med)))


def classify_epidemic_regime(
    t,
    I_series,
    admissions_series,
    N,
    min_distance=30,
    prominence_ratio=0.05,
    tail_fraction=0.35,
    allow_endemic=True
):
    """Classifies trajectory dynamics into qualitative nonlinear regimes.

    Regimes:
    - 'monotonic_decay': No epidemic peak (R_eff(0) <= 1).
    - 'single_wave_extinction': Single surge followed by asymptotic decay I -> 0.
    - 'damped_multi_wave': Multiple transient peaks that decay toward extinction or equilibrium.
    - 'endemic_equilibrium': Converges to a positive steady state (I_end >= 1e-4 N, vanishing tail amp)
      when `allow_endemic=True` (open waning-immunity systems).
    - 'limit_cycle': Sustained non-decaying tail oscillations (tail amp >= 0.005 N with >= 2 tail peaks).

    Returns
    -------
    dict
        Summary classification dictionary.
    """
    I_arr = np.nan_to_num(np.asarray(I_series, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    adm_arr = np.asarray(admissions_series, dtype=float)
    N = float(N)
    if not np.isfinite(N) or N <= 0.0:
        raise ValueError(f"Population N must be finite and positive, got {N}")

    if len(I_arr) < 10:
        return {
            'regime': 'monotonic_decay',
            'num_peaks': 0,
            'peak_indices': np.array([], dtype=int),
            'tail_amplitude_frac': 0.0,
            'I_end_frac': 0.0,
            'I_tail_min_frac': 0.0,
            'I_tail_max_frac': 0.0
        }

    t_arr = None
    if t is not None:
        try:
            t_cand = np.asarray(t, dtype=float)
            if (
                t_cand.ndim == 1
                and len(t_cand) == len(I_arr)
                and np.all(np.isfinite(t_cand))
                and t_cand[-1] > t_cand[0]
                and np.all(np.diff(t_cand) >= 0.0)
            ):
                t_arr = t_cand
        except (TypeError, ValueError):
            t_arr = None

    wave_dist = _step_distance_for_grid(t_arr if len(adm_arr) == len(I_arr) else None, min_distance)
    peaks, _ = detect_epidemic_waves(adm_arr, min_distance=wave_dist, prominence_ratio=prominence_ratio)

    if t_arr is not None:
        t_span = float(t_arr[-1] - t_arr[0])
        tail_cut = t_arr[0] + (1.0 - tail_fraction) * t_span
        tail_start = min(len(I_arr) - 1, max(1, int(np.searchsorted(t_arr, tail_cut, side='left'))))
        t_tail = t_arr[tail_start:]
    else:
        tail_start = max(1, int((1.0 - tail_fraction) * len(I_arr)))
        t_tail = None
    I_tail = I_arr[tail_start:]

    I_tail_min_frac = float(np.min(I_tail)) / N
    I_tail_max_frac = float(np.max(I_tail)) / N
    tail_amp_frac = I_tail_max_frac - I_tail_min_frac
    I_end_frac = float(I_arr[-1]) / N

    tail_dist = _step_distance_for_grid(t_tail, min_distance)
    tail_peaks, _ = find_peaks(
        I_tail / N,
        distance=tail_dist,
        prominence=0.002
    )

    is_sustained = False
    if len(tail_peaks) >= 2 and tail_amp_frac >= 0.005:
        first_pk_prom = float(I_tail[tail_peaks[0]] / N - I_tail_min_frac)
        last_pk_prom = float(I_tail[tail_peaks[-1]] / N - I_tail_min_frac)
        if first_pk_prom > 0 and (last_pk_prom / first_pk_prom) >= 0.70:
            is_sustained = True

    # Fallback for slow-period limit cycles (period > tail_fraction * T):
    # check post-transient window [25%, 100%] with a stricter non-decay threshold (>= 0.85)
    if not is_sustained and allow_endemic and tail_amp_frac >= 0.005 and len(I_arr) >= 20:
        if t_arr is not None:
            post_cut = t_arr[0] + 0.25 * float(t_arr[-1] - t_arr[0])
            post_start = min(len(I_arr) - 1, max(1, int(np.searchsorted(t_arr, post_cut, side='left'))))
            t_post = t_arr[post_start:]
        else:
            post_start = max(1, len(I_arr) // 4)
            t_post = None
        I_post = I_arr[post_start:]
        post_min_frac = float(np.min(I_post)) / N
        post_dist = _step_distance_for_grid(t_post, min_distance)
        post_peaks, _ = find_peaks(
            I_post / N,
            distance=post_dist,
            prominence=0.002
        )
        if len(post_peaks) >= 2:
            first_pp = float(I_post[post_peaks[0]] / N - post_min_frac)
            last_pp = float(I_post[post_peaks[-1]] / N - post_min_frac)
            if first_pp > 0 and last_pp >= 0.005 and (last_pp / first_pp) >= 0.85:
                is_sustained = True

    if is_sustained:
        regime = 'limit_cycle'
    elif len(peaks) == 0:
        if allow_endemic and I_end_frac >= 1e-4 and tail_amp_frac < 1e-3:
            regime = 'endemic_equilibrium'
        elif allow_endemic and I_end_frac >= 1e-3 and tail_amp_frac >= 1e-3:
            regime = 'damped_multi_wave'
        else:
            regime = 'monotonic_decay'
    elif len(peaks) == 1:
        if allow_endemic and I_end_frac >= 1e-4 and tail_amp_frac < 1e-3:
            regime = 'endemic_equilibrium'
        elif allow_endemic and I_end_frac >= 1e-3 and tail_amp_frac >= 1e-3:
            regime = 'damped_multi_wave'
        else:
            regime = 'single_wave_extinction'
    else:
        if allow_endemic and I_end_frac >= 1e-4 and tail_amp_frac < 1e-3:
            regime = 'endemic_equilibrium'
        else:
            regime = 'damped_multi_wave'

    return {
        'regime': regime,
        'num_peaks': int(len(peaks)),
        'peak_indices': peaks,
        'tail_amplitude_frac': tail_amp_frac,
        'I_end_frac': I_end_frac,
        'I_tail_min_frac': I_tail_min_frac,
        'I_tail_max_frac': I_tail_max_frac
    }


def check_transient_rebound_condition(S_trough, M_trough, F_trough, N, R0, k, lam):
    """Evaluates closed SEIR-H-F transient rebound criteria at an inter-wave trough.

    Rebound condition (Blueprint Sec 4.4 / 7.4):
        S(t_trough) > N / R0
        and
        k * M(t_trough) * exp(-lam * F(t_trough)) < R0 * S(t_trough) / N - 1

    Equivalently: R_eff(t_trough) = (R0 * S(t_trough) / N) / (1 + k * M * exp(-lam * F)) > 1.

    Returns
    -------
    dict
        Condition diagnostics including boolean `rebound_predicted` and `R_eff_trough`.
    """
    S_trough = float(S_trough)
    M_trough = max(0.0, float(M_trough))
    F_trough = max(0.0, float(F_trough))
    N = float(N)
    R0 = float(R0)
    k = float(k)
    lam = float(lam)

    S_frac = S_trough / N
    S_threshold_frac = 1.0 / R0
    S_above_threshold = S_frac > S_threshold_frac

    suppression_term = k * M_trough * float(np.exp(-lam * F_trough))
    threshold_rhs = R0 * S_frac - 1.0
    R_eff_trough = (R0 * S_frac) / (1.0 + suppression_term)
    rebound_predicted = bool(S_above_threshold and (suppression_term < threshold_rhs))

    return {
        'rebound_predicted': rebound_predicted,
        'S_above_threshold': bool(S_above_threshold),
        'S_frac_trough': S_frac,
        'herd_threshold_frac': S_threshold_frac,
        'suppression_term': float(suppression_term),
        'threshold_rhs': float(threshold_rhs),
        'threshold_margin': float(threshold_rhs - suppression_term),
        'R_eff_trough': float(R_eff_trough)
    }


def analytical_hopf_threshold(R0, gamma=0.10, eta=0.033, theta=0.01, lam=1.2, k=15.0, M_star=0.50):
    """Computes blueprint closed-form critical fatigue rate estimate mu_c for SIRS-H-F.

    Formula (Blueprint Sec 4.4 & 7.4):
        mu_c = (theta / lam) * [ (gamma * (R0 - 1) + eta * k * M*) / (eta * k * M*) ]

    Note: This closed-form expression provides a first-order analytical approximation;
    for the exact bifurcation locus of the coupled 5D SIRS-H-F Jacobian (incorporating
    waning rate omega, hospital dwell delta, and mu-dependent M*(mu)), use
    `find_exact_hopf_thresholds`.
    """
    if lam <= 0 or eta <= 0 or k <= 0 or M_star <= 0 or theta < 0:
        raise ValueError("Parameters theta >= 0 and lam, eta, k, M_star > 0 must be valid positive scalars.")
    numerator = float(gamma) * (float(R0) - 1.0) + float(eta) * float(k) * float(M_star)
    denominator = float(eta) * float(k) * float(M_star)
    mu_c = (float(theta) / float(lam)) * (numerator / denominator)
    return float(mu_c)


def compute_sirs_hf_equilibria(
    N, beta0, gamma=0.10, rho=0.035, delta=0.10, omega=0.003,
    k=20.0, eta=0.10, mu=0.04, theta=0.02, lam=2.0, A_ref=None, n_grid=1200
):
    """Finds all positive endemic equilibria (S*, I*, H*, R*, M*, F*) of FatigueSIRSHF.

    Uses the cancellation-free 1D fixed-point condition:
        R0 * c * (M_upper - M*) - k * M* * exp(-lam * (mu / theta) * M*) = 0
    where c = (A_ref / (rho * gamma * N)) * (1 + rho * gamma / delta + gamma / omega)
    and M_upper = (1 - 1 / R0) / c.
    Defaults to flow-calibrated A_ref = 10 * (N / 1e5) = 1e-4 * N.

    Returns
    -------
    list of dict
        Each dict contains equilibrium components S_star, I_star, H_star, R_star,
        M_star, F_star, beta_star, and I_frac. Empty if R0 <= 1 or invalid rates.
    """
    N = float(N)
    if N <= 0.0:
        return []
    A_ref = float(A_ref) if A_ref is not None else (10.0 * (N / 1e5))
    R0 = float(beta0) / float(gamma) if gamma > 0.0 else 0.0
    if mu < 0.0 or k < 0.0 or lam < 0.0:
        raise ValueError("Fatigue and sensitivity parameters mu, k, lam must be non-negative.")
    if (
        R0 <= 1.0 or eta <= 0.0 or omega <= 0.0 or rho <= 0.0
        or gamma <= 0.0 or delta <= 0.0 or theta <= 0.0 or A_ref <= 0.0
    ):
        return []

    c = (A_ref / (rho * gamma * N)) * (1.0 + (rho * gamma) / delta + gamma / omega)
    M_upper = (1.0 - 1.0 / R0) / c
    if M_upper <= 1e-12:
        return []

    rate = lam * (mu / theta)

    def residual(M):
        """Returns 1D endemic equilibrium fixed-point residual at perceived risk M."""
        return R0 * c * (M_upper - M) - k * M * np.exp(-rate * M)

    # Multi-scale grid: uniform + dense zoom near 0 / fatigue peak + dense approach to M_upper
    n_base = max(400, int(n_grid))
    grids = [np.linspace(0.0, M_upper, n_base)]
    if rate > 0.0:
        peak_scale = min(M_upper, max(1e-9, 10.0 / rate))
        grids.append(np.geomspace(1e-12 * M_upper, peak_scale, max(200, n_base // 3)))
    grids.append(M_upper - np.geomspace(1e-15 * M_upper, 0.99 * M_upper, max(200, n_base // 3)))
    M_grid = np.unique(np.sort(np.clip(np.concatenate(grids), 0.0, M_upper)))

    vals = residual(M_grid)
    candidates = []
    for idx in range(len(M_grid) - 1):
        v1, v2 = vals[idx], vals[idx + 1]
        if M_grid[idx] > 0.0 and v1 == 0.0:
            candidates.append(float(M_grid[idx]))
        elif v1 * v2 < 0.0:
            M_root = float(brentq(residual, M_grid[idx], M_grid[idx + 1], xtol=1e-14))
            if M_root > 0.0:
                candidates.append(M_root)

    if M_grid[-1] > 0.0 and vals[-1] == 0.0:
        candidates.append(float(M_grid[-1]))

    # IEEE-754 underflow fallback if exp(-rate * M_upper) underflowed to 0.0 and missed sign flip
    if not candidates and R0 > 1.0:
        candidates.append(float(M_upper))

    # Deduplicate roots
    roots = []
    tol_dedup = 1e-10 * max(1.0, M_upper)
    for m_val in sorted(candidates):
        if not roots or abs(m_val - roots[-1]) > tol_dedup:
            roots.append(m_val)

    equilibria = []
    for M_star in roots:
        I_star = M_star * A_ref / (rho * gamma)
        H_star = rho * gamma * I_star / delta
        R_star = gamma * I_star / omega
        F_star = (mu / theta) * M_star
        exp_term = np.exp(-lam * F_star)
        S_star = (N / R0) * (1.0 + k * M_star * exp_term)
        if S_star > 0.0 and I_star > 0.0:
            beta_star = beta0 / (1.0 + k * M_star * exp_term)
            equilibria.append({
                'S_star': float(S_star),
                'I_star': float(I_star),
                'H_star': float(H_star),
                'R_star': float(R_star),
                'M_star': float(M_star),
                'F_star': float(F_star),
                'beta_star': float(beta_star),
                'I_frac': float(I_star / N)
            })
    return equilibria


def compute_sirs_hf_jacobian(
    eq, N, beta0, gamma=0.10, rho=0.035, delta=0.10, omega=0.003,
    k=20.0, eta=0.10, mu=0.04, theta=0.02, lam=2.0, A_ref=None
):
    """Computes the exact 5x5 Jacobian matrix J(S*, I*, H*, M*, F*) of FatigueSIRSHF.

    Using population conservation R = N - S - I - H, the independent dynamical coordinates
    are [S, I, H, M, F]. Defaults to flow-calibrated A_ref = 10 * (N / 1e5) = 1e-4 * N.
    """
    N = float(N)
    A_ref = float(A_ref) if A_ref is not None else (10.0 * (N / 1e5))

    S_star = float(eq['S_star'])
    I_star = float(eq['I_star'])
    M_star = float(eq['M_star'])
    F_star = float(eq['F_star'])

    exp_term = np.exp(-lam * F_star)
    denom = 1.0 + k * M_star * exp_term
    beta_star = beta0 / denom
    dbeta_dM = -beta0 * (k * exp_term) / (denom ** 2)
    dbeta_dF = beta0 * (k * M_star * lam * exp_term) / (denom ** 2)

    J = np.zeros((5, 5), dtype=float)
    # Row 0: dS/dt = -beta * S * I / N + omega * (N - S - I - H)
    J[0, 0] = -beta_star * I_star / N - omega
    J[0, 1] = -beta_star * S_star / N - omega
    J[0, 2] = -omega
    J[0, 3] = -dbeta_dM * S_star * I_star / N
    J[0, 4] = -dbeta_dF * S_star * I_star / N

    # Row 1: dI/dt = beta * S * I / N - gamma * I
    J[1, 0] = beta_star * I_star / N
    J[1, 1] = beta_star * S_star / N - gamma
    J[1, 3] = dbeta_dM * S_star * I_star / N
    J[1, 4] = dbeta_dF * S_star * I_star / N

    # Row 2: dH/dt = rho * gamma * I - delta * H
    J[2, 1] = rho * gamma
    J[2, 2] = -delta

    # Row 3: dM/dt = eta * (rho * gamma * I / A_ref - M)
    J[3, 1] = eta * rho * gamma / A_ref
    J[3, 3] = -eta

    # Row 4: dF/dt = mu * M - theta * F
    J[4, 3] = mu
    J[4, 4] = -theta

    return J


def routh_hurwitz_5d(J):
    """Evaluates characteristic polynomial, Hurwitz determinants, and eigenvalues for 5x5 Jacobian.

    Characteristic polynomial:
        det(sI - J) = s^5 + a1 s^4 + a2 s^3 + a3 s^2 + a4 s + a5

    Returns
    -------
    dict
        Contains coefficients a1..a5, Hurwitz minors delta_1..delta_5, eigenvalues,
        max_real_part, leading_eigenvalue, is_stable, and has_complex_instability.
    """
    J = np.asarray(J, dtype=float)
    if J.shape != (5, 5):
        raise ValueError(f"Expected 5x5 Jacobian, got shape {J.shape}")

    coeffs = np.poly(J)
    a1, a2, a3, a4, a5 = [float(c) for c in coeffs[1:6]]

    H_mat = np.array([
        [a1, a3, a5, 0.0, 0.0],
        [1.0, a2, a4, 0.0, 0.0],
        [0.0, a1, a3, a5, 0.0],
        [0.0, 1.0, a2, a4, 0.0],
        [0.0, 0.0, a1, a3, a5]
    ], dtype=float)

    d1 = a1
    d2 = float(np.linalg.det(H_mat[:2, :2]))
    d3 = float(np.linalg.det(H_mat[:3, :3]))
    d4 = float(np.linalg.det(H_mat[:4, :4]))
    d5 = float(np.linalg.det(H_mat[:5, :5]))

    eigs = np.linalg.eigvals(J)
    idx_lead = int(np.argmax(np.real(eigs)))
    lead_eig = complex(eigs[idx_lead])
    max_re = float(np.real(lead_eig))

    is_stable = bool(
        a1 > 0.0 and a5 > 0.0 and d1 > 0.0 and d2 > 0.0 and d3 > 0.0 and d4 > 0.0 and max_re < 0.0
    )
    has_complex_instability = bool(max_re > 0.0 and abs(np.imag(lead_eig)) > 1e-6)

    return {
        'coeffs': (a1, a2, a3, a4, a5),
        'delta_1': d1,
        'delta_2': d2,
        'delta_3': d3,
        'delta_4': d4,
        'delta_5': d5,
        'eigenvalues': eigs,
        'leading_eigenvalue': lead_eig,
        'max_real_part': max_re,
        'oscillation_freq': float(abs(np.imag(lead_eig))),
        'is_stable': is_stable,
        'has_complex_instability': has_complex_instability
    }


def find_exact_hopf_thresholds(
    N, beta0, gamma=0.10, rho=0.035, delta=0.10, omega=0.003,
    k=20.0, eta=0.10, theta=0.02, lam=2.0, A_ref=None,
    mu_range=(0.0, 0.15), n_scan=250
):
    """Numerically locates all exact Hopf bifurcation thresholds mu_c in FatigueSIRSHF.

    Parametrizes the full equilibrium manifold analytically as a single smooth 1D curve
    mu(M*) over M* in (M_min, M_upper):
        mu(M*) = (theta / (lam * M*)) * ln( k * M* / (R0 * c * (M_upper - M*)) )
    avoiding branch jumps or missed roots across saddle-node fold bifurcations.
    Identifies sign reversals of Routh-Hurwitz determinant Delta_4(M*) where
    Delta_1, Delta_2, Delta_3, a_5 > 0 and leading eigenvalues are complex,
    refining each critical point via Brent's method (`brentq`).

    Returns
    -------
    list of dict
        Sorted by `mu_c`. Each dict describes a Hopf threshold with `mu_c`,
        `crossing_direction` ('destabilizing' or 'restabilizing' as mu increases),
        `M_star`, `I_frac`, `omega_0` (imaginary eigenvalue frequency),
        and Routh-Hurwitz minors (`delta_1`..`delta_4`, `a5`, `max_real_part`).
    """
    N = float(N)
    if N <= 0.0:
        return []
    A_ref = float(A_ref) if A_ref is not None else (10.0 * (N / 1e5))
    R0 = float(beta0) / float(gamma) if gamma > 0.0 else 0.0
    if (
        R0 <= 1.0 or k <= 0.0 or lam <= 0.0 or theta <= 0.0 or eta <= 0.0
        or omega <= 0.0 or rho <= 0.0 or gamma <= 0.0 or delta <= 0.0 or A_ref <= 0.0
    ):
        return []

    c = (A_ref / (rho * gamma * N)) * (1.0 + (rho * gamma) / delta + gamma / omega)
    M_upper = (1.0 - 1.0 / R0) / c
    M_min = (R0 - 1.0) / (R0 * c + k)
    if M_upper <= M_min * (1.0 + 1e-12):
        return []

    mu_lo, mu_hi = float(mu_range[0]), float(mu_range[1])

    def eval_at_M(M_val):
        """Evaluates mu(M*), equilibrium state, Jacobian, and Routh-Hurwitz diagnostics at M*."""
        ratio = (k * M_val) / (R0 * c * (M_upper - M_val))
        mu_val = float((theta / (lam * M_val)) * np.log(ratio))
        I_star = M_val * A_ref / (rho * gamma)
        H_star = rho * gamma * I_star / delta
        R_star = gamma * I_star / omega
        F_star = (mu_val / theta) * M_val
        exp_term = np.exp(-lam * F_star)
        S_star = (N / R0) * (1.0 + k * M_val * exp_term)
        eq = {
            'S_star': float(S_star),
            'I_star': float(I_star),
            'H_star': float(H_star),
            'R_star': float(R_star),
            'M_star': float(M_val),
            'F_star': float(F_star),
            'I_frac': float(I_star / N)
        }
        J = compute_sirs_hf_jacobian(
            eq=eq, N=N, beta0=beta0, gamma=gamma, rho=rho, delta=delta, omega=omega,
            k=k, eta=eta, mu=mu_val, theta=theta, lam=lam, A_ref=A_ref
        )
        rh = routh_hurwitz_5d(J)
        return mu_val, eq, rh

    # Dense sampling over (M_min, M_upper), including log-approach to M_upper
    n_pts = max(400, int(n_scan) * 2)
    m_start = M_min + 1e-9 * (M_upper - M_min)
    m_end = M_upper - 1e-13 * M_upper
    if m_end <= m_start:
        return []

    M_lin = np.linspace(m_start, m_end, n_pts)
    M_log = M_upper - np.geomspace(1e-13 * M_upper, M_upper - m_start, max(150, n_pts // 3))
    M_grid = np.unique(np.sort(np.concatenate([M_lin, M_log])))
    M_grid = M_grid[(M_grid > M_min) & (M_grid < M_upper)]

    evals = [eval_at_M(float(mv)) for mv in M_grid]

    thresholds = []
    for i in range(len(M_grid) - 1):
        mu1, _, rh1 = evals[i]
        mu2, _, rh2 = evals[i + 1]
        if max(mu1, mu2) < mu_lo or min(mu1, mu2) > mu_hi:
            continue
        d4_1, d4_2 = rh1['delta_4'], rh2['delta_4']
        if d4_1 * d4_2 < 0.0:
            if (rh1['delta_1'] > 0 and rh1['delta_2'] > 0 and rh1['delta_3'] > 0 and rh1['coeffs'][4] > 0
                    and rh2['delta_1'] > 0 and rh2['delta_2'] > 0 and rh2['delta_3'] > 0 and rh2['coeffs'][4] > 0):
                try:
                    M_c = float(
                        brentq(
                            lambda m_val: eval_at_M(m_val)[2]['delta_4'],
                            float(M_grid[i]),
                            float(M_grid[i + 1]),
                            xtol=1e-12
                        )
                    )
                except ValueError:
                    continue
                mu_c, eq_c, rh_c = eval_at_M(M_c)
                if (
                    (mu_lo - 1e-10) <= mu_c <= (mu_hi + 1e-10)
                    and rh_c['oscillation_freq'] > 1e-6
                    and abs(rh_c['max_real_part']) < 1e-5
                ):
                    eps_M = min(1e-6 * max(1.0, M_c), 0.1 * min(M_c - M_min, M_upper - M_c))
                    mu_p, _, rh_p = eval_at_M(M_c + eps_M)
                    mu_m, _, rh_m = eval_at_M(M_c - eps_M)
                    dmu = mu_p - mu_m
                    if abs(dmu) > 1e-14:
                        dRe_dmu = (rh_p['max_real_part'] - rh_m['max_real_part']) / dmu
                    else:
                        dRe_dmu = rh_p['max_real_part'] - rh_m['max_real_part']
                    direction = 'destabilizing' if dRe_dmu > 0.0 else 'restabilizing'
                    thresholds.append({
                        'mu_c': float(np.clip(mu_c, mu_lo, mu_hi)),
                        'crossing_direction': direction,
                        'M_star': eq_c['M_star'],
                        'I_frac': eq_c['I_frac'],
                        'omega_0': rh_c['oscillation_freq'],
                        'period_days': float(2.0 * np.pi / rh_c['oscillation_freq']),
                        'delta_1': rh_c['delta_1'],
                        'delta_2': rh_c['delta_2'],
                        'delta_3': rh_c['delta_3'],
                        'delta_4': rh_c['delta_4'],
                        'a5': rh_c['coeffs'][4],
                        'max_real_part': rh_c['max_real_part']
                    })

    thresholds.sort(key=lambda d: d['mu_c'])
    return thresholds


def _prepare_fatigue_sweep_config(model_cls, fixed_params, t_max):
    """Builds default parameters, time horizon, and evaluation grid for fatigue sweeps."""
    if model_cls not in (FatigueSEIRHF, FatigueSIRSHF):
        raise ValueError(
            f"Unsupported model_cls {model_cls!r}; expected FatigueSEIRHF or FatigueSIRSHF."
        )
    if t_max is None:
        t_max = 4500.0 if model_cls is FatigueSIRSHF else 1000.0
    defaults = {
        'N': 6177224.0,
        'beta0': 0.45,
        'gamma': 0.10,
        'rho': 0.035,
        'delta': 0.10,
        'k': 20.0,
        'eta': 0.033,
        'mu': 0.025,
        'theta': 0.015,
        'lam': 1.5,
        'A_ref': 1e-4 * 6177224.0
    }
    if model_cls is FatigueSEIRHF:
        defaults['sigma'] = 0.20
    else:
        defaults['omega'] = 0.003

    auto_a_ref = True
    if fixed_params is not None:
        defaults.update(fixed_params)
        if 'A_ref' in fixed_params:
            auto_a_ref = False
        elif 'N' in fixed_params:
            defaults['A_ref'] = 1e-4 * float(defaults['N'])

    t_max_f = float(t_max)
    if not np.isfinite(t_max_f) or t_max_f <= 0.0:
        raise ValueError(f"t_max must be finite and positive, got {t_max_f}")
    n_steps = max(2, int(np.ceil(t_max_f)) + 1)
    t_eval = np.linspace(0.0, t_max_f, n_steps)
    return defaults, auto_a_ref, t_max_f, t_eval


def _run_fatigue_sweep_point(
    model_cls, defaults, auto_a_ref, param_overrides, t_max, t_eval, I0, min_distance, prominence_ratio
):
    """Simulates one fatigue parameter point and returns classified regime metrics."""
    params = defaults.copy()
    for key, val in param_overrides.items():
        params[key] = float(val)
    if auto_a_ref and 'N' in param_overrides and 'A_ref' not in param_overrides:
        params['A_ref'] = 1e-4 * float(params['N'])

    n_pop = float(params['N'])
    I0_f = float(I0)
    if not np.isfinite(n_pop) or n_pop <= 0.0:
        raise ValueError(f"Population N must be finite and positive, got {n_pop}")
    H0 = (float(params['rho']) * float(params['gamma']) * I0_f) / float(params['delta'])
    if not np.isfinite(I0_f) or I0_f < 0.0 or (I0_f + H0) > n_pop:
        raise ValueError(f"Invalid initial seed I0={I0_f} for population N={n_pop}")

    model = model_cls(**params)
    if model_cls is FatigueSEIRHF:
        y0 = [n_pop - I0_f - H0, 0.0, I0_f, H0, 0.0, 0.0, 0.0]
        i_idx = 2
    else:
        y0 = [n_pop - I0_f - H0, I0_f, H0, 0.0, 0.0, 0.0]
        i_idx = 1

    t_sol, y_sol, adm = model.simulate((0.0, t_max), y0, t_eval)
    I_series = y_sol[i_idx]
    info = classify_epidemic_regime(
        t_sol, I_series, adm, N=n_pop,
        min_distance=min_distance,
        prominence_ratio=prominence_ratio,
        allow_endemic=(model_cls is FatigueSIRSHF)
    )
    if model_cls is FatigueSEIRHF:
        final_pct = float((n_pop - y_sol[0, -1]) / n_pop * 100.0)
    else:
        final_pct = float(I_series[-1] / n_pop * 100.0)

    return {
        'num_waves': info['num_peaks'],
        'peak_adm': float(np.max(adm)),
        'peak_prevalence_pct': float(np.max(I_series) / n_pop * 100.0),
        'final_pct': final_pct,
        'tail_amplitude_frac': info['tail_amplitude_frac'],
        'regime': info['regime']
    }


def run_fatigue_2d_sweep(
    param_x_name,
    param_x_vals,
    param_y_name,
    param_y_vals,
    model_cls=FatigueSEIRHF,
    fixed_params=None,
    t_max=None,
    I0=200.0,
    min_distance=30,
    prominence_ratio=0.10
):
    """Executes a 2D parameter sweep grid over fatigue/memory behavioral parameters.

    Supports any two constructor parameters of `FatigueSEIRHF` or `FatigueSIRSHF`
    (e.g., 'k', 'eta', 'mu', 'theta', 'lam', 'beta0', 'omega').
    If `t_max` is None, defaults to 1000.0 days for closed `FatigueSEIRHF` and
    4500.0 days for open `FatigueSIRSHF` (resolving multi-year limit cycle periods).

    Returns
    -------
    dict
        Contains 2D grids (`num_waves`, `peak_adm`, `peak_prevalence_pct`,
        `final_state_pct`, `tail_amplitude_frac`, `regime_code`)
        plus coordinate arrays and regime legend.
    """
    defaults, auto_a_ref, t_max_f, t_eval = _prepare_fatigue_sweep_config(model_cls, fixed_params, t_max)
    x_vals = np.asarray(list(param_x_vals), dtype=float)
    y_vals = np.asarray(list(param_y_vals), dtype=float)
    nx = len(x_vals)
    ny = len(y_vals)

    num_waves = np.zeros((ny, nx), dtype=int)
    peak_adm = np.zeros((ny, nx), dtype=float)
    peak_prev_pct = np.zeros((ny, nx), dtype=float)
    final_state_pct = np.zeros((ny, nx), dtype=float)
    tail_amp_frac = np.zeros((ny, nx), dtype=float)
    regime_code = np.zeros((ny, nx), dtype=int)

    regime_map = {
        'monotonic_decay': 0,
        'single_wave_extinction': 1,
        'damped_multi_wave': 2,
        'endemic_equilibrium': 3,
        'limit_cycle': 4
    }

    for iy, yv in enumerate(y_vals):
        for ix, xv in enumerate(x_vals):
            point = _run_fatigue_sweep_point(
                model_cls=model_cls,
                defaults=defaults,
                auto_a_ref=auto_a_ref,
                param_overrides={param_x_name: xv, param_y_name: yv},
                t_max=t_max_f,
                t_eval=t_eval,
                I0=I0,
                min_distance=min_distance,
                prominence_ratio=prominence_ratio
            )
            num_waves[iy, ix] = point['num_waves']
            peak_adm[iy, ix] = point['peak_adm']
            peak_prev_pct[iy, ix] = point['peak_prevalence_pct']
            final_state_pct[iy, ix] = point['final_pct']
            tail_amp_frac[iy, ix] = point['tail_amplitude_frac']
            regime_code[iy, ix] = regime_map[point['regime']]

    return {
        'param_x_name': param_x_name,
        'param_x_vals': x_vals,
        'param_y_name': param_y_name,
        'param_y_vals': y_vals,
        'num_waves': num_waves,
        'peak_adm': peak_adm,
        'peak_prevalence_pct': peak_prev_pct,
        'final_state_pct': final_state_pct,
        'tail_amplitude_frac': tail_amp_frac,
        'regime_code': regime_code,
        'regime_legend': regime_map
    }


def run_fatigue_3d_sweep(
    param_x_name,
    param_x_vals,
    param_y_name,
    param_y_vals,
    param_z_name,
    param_z_vals,
    model_cls=FatigueSEIRHF,
    fixed_params=None,
    t_max=None,
    I0=200.0,
    min_distance=30,
    prominence_ratio=0.10
):
    """Executes a 3D parameter sweep over behavioral fatigue/memory dimensions.

    Returns
    -------
    pd.DataFrame
        Tidy DataFrame containing one row per 3D parameter combination with wave counts,
        peak admissions, peak prevalence, final attack/endemic share, tail oscillation
        amplitude, and qualitative regime label.
    """
    defaults, auto_a_ref, t_max_f, t_eval = _prepare_fatigue_sweep_config(model_cls, fixed_params, t_max)
    x_vals = np.asarray(list(param_x_vals), dtype=float)
    y_vals = np.asarray(list(param_y_vals), dtype=float)
    z_vals = np.asarray(list(param_z_vals), dtype=float)
    records = []

    for zv in z_vals:
        for yv in y_vals:
            for xv in x_vals:
                point = _run_fatigue_sweep_point(
                    model_cls=model_cls,
                    defaults=defaults,
                    auto_a_ref=auto_a_ref,
                    param_overrides={
                        param_x_name: xv,
                        param_y_name: yv,
                        param_z_name: zv
                    },
                    t_max=t_max_f,
                    t_eval=t_eval,
                    I0=I0,
                    min_distance=min_distance,
                    prominence_ratio=prominence_ratio
                )
                records.append({
                    param_x_name: float(xv),
                    param_y_name: float(yv),
                    param_z_name: float(zv),
                    'num_waves': point['num_waves'],
                    'peak_adm': point['peak_adm'],
                    'peak_prevalence_pct': point['peak_prevalence_pct'],
                    'final_attack_pct': point['final_pct'],
                    'tail_amplitude_frac': point['tail_amplitude_frac'],
                    'regime': point['regime']
                })

    columns = [
        param_x_name,
        param_y_name,
        param_z_name,
        'num_waves',
        'peak_adm',
        'peak_prevalence_pct',
        'final_attack_pct',
        'tail_amplitude_frac',
        'regime'
    ]
    return pd.DataFrame(records, columns=columns)


def analytical_vaccine_safety_threshold(kS, kV, M):
    """Computes analytical critical vaccine efficacy E*(M) to prevent risk compensation.

    Formula (Blueprint Sec 4.5 & 7.5):
        E*(M) = (kS - kV) * M / (1 + kS * M)
    """
    kS_f = float(kS)
    kV_f = float(kV)
    if kS_f < 0.0 or kV_f < 0.0:
        raise ValueError("Fear sensitivities kS and kV must be non-negative.")
    if np.ndim(M) == 0:
        M_f = float(M)
        if not np.isfinite(M_f):
            raise ValueError(f"Perceived risk M must be finite, got {M_f}")
        if kS_f <= kV_f or M_f <= 0.0:
            return 0.0
        return float((kS_f - kV_f) * M_f / (1.0 + kS_f * M_f))
    M_arr = np.maximum(0.0, np.asarray(M, dtype=float))
    if not np.all(np.isfinite(M_arr)):
        raise ValueError("All elements in M must be finite.")
    if kS_f <= kV_f:
        return np.zeros_like(M_arr, dtype=float)
    return ((kS_f - kV_f) * M_arr) / (1.0 + kS_f * M_arr)


def check_vaccine_safety_crossover(beta0, kS, kV, epsilon, M):
    """Evaluates vaccinated vs. unvaccinated infection hazards at risk level M."""
    beta0_f = float(beta0)
    kS_f = float(kS)
    kV_f = float(kV)
    eps_f = float(epsilon)
    M_f = max(0.0, float(M))
    if beta0_f <= 0.0 or kS_f < 0.0 or kV_f < 0.0 or not (0.0 <= eps_f <= 1.0):
        raise ValueError("Invalid parameters: require beta0 > 0, kS/kV >= 0, 0 <= epsilon <= 1.")

    lam_S = beta0_f / (1.0 + kS_f * M_f)
    lam_V = (1.0 - eps_f) * beta0_f / (1.0 + kV_f * M_f)
    eps_star = analytical_vaccine_safety_threshold(kS_f, kV_f, M_f)

    slope_diff = (1.0 - eps_f) * kS_f - kV_f
    M_cross = float(eps_f / slope_diff) if slope_diff > 1e-15 else np.inf
    return {
        'lambda_S': float(lam_S),
        'lambda_V': float(lam_V),
        'hazard_ratio': float(lam_V / lam_S),
        'eps_star': float(eps_star),
        'risk_compensated': bool(lam_V > lam_S),
        'M_cross': float(M_cross)
    }


def find_numerical_safety_threshold(beta0, kS, kV, M, gamma=0.10, rho=0.035, xtol=1e-12):
    """Numerically solves lambda_V(M; epsilon) - lambda_S(M) = 0 via Brent's method."""
    beta0_f = float(beta0)
    kS_f = float(kS)
    kV_f = float(kV)
    M_f = float(M)
    if beta0_f <= 0.0 or kS_f < 0.0 or kV_f < 0.0 or not np.isfinite(M_f):
        raise ValueError("Invalid inputs for find_numerical_safety_threshold.")
    if kS_f <= kV_f or M_f <= 0.0:
        return 0.0

    N_dummy = 1e6

    def gap(eps_val):
        m = SVIRRiskCompensation(N=N_dummy, beta0=beta0_f, gamma=gamma, kS=kS_f, kV=kV_f,
                                 epsilon=eps_val, rho=rho)
        lam_S, lam_V = m.forces_of_infection(M_f)
        return float(lam_V - lam_S)

    return float(brentq(gap, 0.0, 1.0, xtol=xtol))


def _simulate_svir_point(
    N, beta0, gamma, kS, kV, epsilon, eta, rho, vax_rate_func, A_ref,
    t_max, t_eval, I0, V0=0.0, M0=0.0
):
    """Runs one SVIRRiskCompensation trajectory and returns cumulative burden & peak metrics."""
    n_pop = float(N)
    I0_f = float(I0)
    V0_f = float(V0)
    M0_f = max(0.0, float(M0))
    S0 = n_pop - I0_f - V0_f
    if not np.isfinite(n_pop) or n_pop <= 0.0 or S0 <= 0.0 or I0_f <= 0.0 or V0_f < 0.0:
        raise ValueError(f"Invalid initial compartments for SVIR: N={n_pop}, I0={I0_f}, V0={V0_f}")

    model = SVIRRiskCompensation(
        N=n_pop, beta0=beta0, gamma=gamma, kS=kS, kV=kV,
        epsilon=epsilon, eta=eta, rho=rho,
        vax_rate_func=vax_rate_func, A_ref=A_ref
    )
    y0 = [S0, V0_f, I0_f, 0.0, M0_f]
    _, y_sol, adm = model.simulate((0.0, t_max), y0, t_eval)
    cum_inf = float(n_pop - y_sol[0, -1] - y_sol[1, -1])
    return {
        'cum_inf_pct': cum_inf / n_pop * 100.0,
        'peak_adm': float(np.max(adm)),
        'peak_prevalence_pct': float(np.max(y_sol[2]) / n_pop * 100.0),
        'max_M': float(np.max(y_sol[4])),
        'final_V_pct': float(y_sol[1, -1] / n_pop * 100.0)
    }


def run_svir_risk_compensation_sweep(
    eps_vals,
    ratio_vals,
    N=6177224.0,
    beta0=0.45,
    gamma=0.10,
    kS=20.0,
    eta=0.05,
    rho=0.035,
    nu_vax=0.005,
    vax_start_day=0.0,
    vax_rate_func=None,
    A_ref=None,
    t_max=365.0,
    I0=500.0,
    V0=0.0,
    M0=0.25
):
    """Executes a 2D (epsilon, kV/kS) parameter sweep comparing rollout vs. zero vaccination.

    Computes Delta Cumulative Infections (cum_inf_vax - cum_inf_novax) where positive values
    verify the perverse "Seatbelt Paradox" surge regime (E < E*(M)).
    """
    n_pop = float(N)
    t_max_f = float(t_max)
    kS_f = float(kS)
    if not np.isfinite(n_pop) or n_pop <= 0.0 or not np.isfinite(t_max_f) or t_max_f <= 0.0:
        raise ValueError(f"Population N and horizon t_max must be finite and positive, got N={n_pop}, t_max={t_max_f}")
    if kS_f < 0.0 or float(nu_vax) < 0.0:
        raise ValueError("Parameters kS and nu_vax must be non-negative.")

    eps_arr = np.asarray(list(eps_vals), dtype=float)
    ratio_arr = np.asarray(list(ratio_vals), dtype=float)
    if np.any((eps_arr < 0.0) | (eps_arr > 1.0)) or np.any(ratio_arr < 0.0):
        raise ValueError("Efficacy values must lie in [0, 1] and kV/kS ratios must be >= 0.")

    a_ref_f = float(A_ref) if A_ref is not None else (1e-4 * n_pop)
    n_steps = max(2, int(np.ceil(t_max_f)) + 1)
    t_eval = np.linspace(0.0, t_max_f, n_steps)

    zero_vax = lambda _t: 0.0
    if vax_rate_func is None:
        start_d = float(vax_start_day)
        nu_f = float(nu_vax)
        active_vax = lambda t, sd=start_d, nv=nu_f: (nv if t >= sd else 0.0)
    else:
        active_vax = vax_rate_func

    # No-vaccination counterfactual depends only on (N, beta0, gamma, kS, eta, rho, A_ref, y0)
    base_res = _simulate_svir_point(
        N=n_pop, beta0=beta0, gamma=gamma, kS=kS_f, kV=kS_f, epsilon=0.0,
        eta=eta, rho=rho, vax_rate_func=zero_vax, A_ref=a_ref_f,
        t_max=t_max_f, t_eval=t_eval, I0=I0, V0=V0, M0=M0
    )

    ny, nx = len(ratio_arr), len(eps_arr)
    cum_inf_vax_pct = np.zeros((ny, nx), dtype=float)
    cum_inf_novax_pct = np.full((ny, nx), base_res['cum_inf_pct'], dtype=float)
    delta_cum_inf_pct = np.zeros((ny, nx), dtype=float)
    peak_adm_vax = np.zeros((ny, nx), dtype=float)
    peak_adm_novax = np.full((ny, nx), base_res['peak_adm'], dtype=float)
    delta_peak_adm = np.zeros((ny, nx), dtype=float)
    max_M_vax = np.zeros((ny, nx), dtype=float)
    eps_star_grid = np.zeros((ny, nx), dtype=float)

    for iy, ratio in enumerate(ratio_arr):
        kV_val = kS_f * float(ratio)
        eps_star_val = analytical_vaccine_safety_threshold(kS_f, kV_val, base_res['max_M'])
        for ix, eps in enumerate(eps_arr):
            res_vax = _simulate_svir_point(
                N=n_pop, beta0=beta0, gamma=gamma, kS=kS_f, kV=kV_val, epsilon=float(eps),
                eta=eta, rho=rho, vax_rate_func=active_vax, A_ref=a_ref_f,
                t_max=t_max_f, t_eval=t_eval, I0=I0, V0=V0, M0=M0
            )
            cum_inf_vax_pct[iy, ix] = res_vax['cum_inf_pct']
            delta_cum_inf_pct[iy, ix] = res_vax['cum_inf_pct'] - base_res['cum_inf_pct']
            peak_adm_vax[iy, ix] = res_vax['peak_adm']
            delta_peak_adm[iy, ix] = res_vax['peak_adm'] - base_res['peak_adm']
            max_M_vax[iy, ix] = res_vax['max_M']
            eps_star_grid[iy, ix] = eps_star_val

    return {
        'eps_vals': eps_arr,
        'ratio_vals': ratio_arr,
        'cum_inf_vax_pct': cum_inf_vax_pct,
        'cum_inf_novax_pct': cum_inf_novax_pct,
        'delta_cum_inf_pct': delta_cum_inf_pct,
        'peak_adm_vax': peak_adm_vax,
        'peak_adm_novax': peak_adm_novax,
        'delta_peak_adm': delta_peak_adm,
        'max_M_vax': max_M_vax,
        'critical_eps_star_grid': eps_star_grid,
        'perverse_mask': delta_cum_inf_pct > 0.0,
        'baseline_cum_inf_pct': base_res['cum_inf_pct'],
        'baseline_peak_adm': base_res['peak_adm'],
        'baseline_peak_M': base_res['max_M']
    }


def run_svir_rollout_velocity_sweep(
    nu_vals,
    epsilon,
    kS=20.0,
    kV=2.0,
    N=6177224.0,
    beta0=0.45,
    gamma=0.10,
    eta=0.05,
    rho=0.035,
    vax_start_day=0.0,
    A_ref=None,
    t_max=365.0,
    I0=500.0,
    V0=0.0,
    M0=0.25
):
    """Sweeps vaccination rollout velocity nu for fixed (epsilon, kS, kV) and returns tidy metrics."""
    n_pop = float(N)
    t_max_f = float(t_max)
    if not np.isfinite(n_pop) or n_pop <= 0.0 or not np.isfinite(t_max_f) or t_max_f <= 0.0:
        raise ValueError("N and t_max must be finite and positive.")
    a_ref_f = float(A_ref) if A_ref is not None else (1e-4 * n_pop)
    n_steps = max(2, int(np.ceil(t_max_f)) + 1)
    t_eval = np.linspace(0.0, t_max_f, n_steps)
    nu_arr = np.asarray(list(nu_vals), dtype=float)
    start_d = float(vax_start_day)

    records = []
    for nv in nu_arr:
        nv_f = float(nv)
        if nv_f < 0.0:
            raise ValueError(f"Rollout rate nu must be non-negative, got {nv_f}")
        vax_fn = lambda t, sd=start_d, val=nv_f: (val if t >= sd else 0.0)
        res = _simulate_svir_point(
            N=n_pop, beta0=beta0, gamma=gamma, kS=float(kS), kV=float(kV), epsilon=float(epsilon),
            eta=eta, rho=rho, vax_rate_func=vax_fn, A_ref=a_ref_f,
            t_max=t_max_f, t_eval=t_eval, I0=I0, V0=V0, M0=M0
        )
        records.append({
            'nu': nv_f,
            'epsilon': float(epsilon),
            'kS': float(kS),
            'kV': float(kV),
            'peak_adm': res['peak_adm'],
            'cum_inf_pct': res['cum_inf_pct'],
            'peak_prevalence_pct': res['peak_prevalence_pct'],
            'max_M': res['max_M'],
            'final_V_pct': res['final_V_pct']
        })

    columns = [
        'nu', 'epsilon', 'kS', 'kV', 'peak_adm',
        'cum_inf_pct', 'peak_prevalence_pct', 'max_M', 'final_V_pct'
    ]
    return pd.DataFrame(records, columns=columns)
