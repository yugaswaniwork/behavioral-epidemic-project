"""Reproducible journal-grade calibration, uncertainty quantification, and figure fixes.

Addresses four peer-review issues without modifying existing repository APIs or tests:
1. Rebalances Track A multi-stream calibration using variance-normalized loss
   (MSE_Adm / Var(Adm_obs) + MSE_M / Var(M_obs)) and flow-calibrated A_ref = 1e-4 * N,
   with wider parameter bounds and Gauss-Newton asymptotic 95% confidence intervals.
2. Runs Track B 5D Routh-Hurwitz Hopf sensitivity sweeps over gamma, omega, and A_ref.
3. Re-runs Track C 2021 OWID SVIR calibration with a converged DE + L-BFGS-B budget
   and variance-normalized loss, reporting asymptotic 95% CIs and counterfactuals.
4. Repairs Panel B tick-label bug in figures/08_md_in_sample_fits.png and Panel C
   legend overlap in figures/08_blindfolded_exam_forecasts.png, and emits two clean
   monochrome/grayscale journal figures for the rebalanced Track A and Track C fits.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator
from scipy.optimize import differential_evolution, minimize

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.analysis import find_exact_hopf_thresholds
from src.calibration import (
    compute_mae,
    evaluate_model_performance,
    partition_train_test,
)
from src.models import (
    BaselineSEIR,
    EndogenousSEIRH,
    ExogenousMobilitySEIR,
    SVIRRiskCompensation,
    observation_link,
)

FIG_DIR = ROOT / "figures"
OUT_JSON = ROOT / "data" / "processed" / "journal_calibration_results.json"

GAMMA = 0.10
SIGMA = 0.20
DELTA = 0.10


def _rmse(obs: np.ndarray, sim: np.ndarray) -> float:
    return float(np.sqrt(np.mean((obs - sim) ** 2)))


def _r2(obs: np.ndarray, sim: np.ndarray) -> float:
    ss_res = float(np.sum((obs - sim) ** 2))
    ss_tot = float(np.sum((obs - np.mean(obs)) ** 2))
    return float(1.0 - ss_res / ss_tot) if ss_tot > 0 else 0.0


def _rk4_integrate(rhs_fn, y0, t_end: int, substeps: int = 4) -> np.ndarray:
    """Fast fixed-step RK4 over integer days 0..t_end (used inside DE loop only)."""
    y = np.asarray(y0, dtype=float)
    out = np.empty((t_end + 1, len(y)), dtype=float)
    out[0] = y
    dt = 1.0 / substeps
    half = 0.5 * dt
    sixth = dt / 6.0
    t = 0.0
    for d in range(t_end):
        for _ in range(substeps):
            k1 = rhs_fn(t, y)
            k2 = rhs_fn(t + half, y + half * k1)
            k3 = rhs_fn(t + half, y + half * k2)
            k4 = rhs_fn(t + dt, y + dt * k3)
            y = y + sixth * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            t += dt
        out[d + 1] = y
    return out


def _gn_ci(residual_fn, theta_hat: np.ndarray, bounds: list[tuple[float, float]],
           n_obs: int, rng_draws: int = 300, seed: int = 42):
    """Compute Gauss-Newton asymptotic SE and 95% CI via central finite-difference Jacobian."""
    theta_hat = np.asarray(theta_hat, dtype=float)
    p = len(theta_hat)
    r0 = residual_fn(theta_hat)
    m = len(r0)
    J = np.zeros((m, p), dtype=float)
    for j in range(p):
        lo, hi = bounds[j]
        step = max(1e-6, 1e-4 * (hi - lo))
        tp = theta_hat.copy()
        tm = theta_hat.copy()
        tp[j] = min(hi, theta_hat[j] + step)
        tm[j] = max(lo, theta_hat[j] - step)
        denom = tp[j] - tm[j]
        if denom <= 0:
            continue
        J[:, j] = (residual_fn(tp) - residual_fn(tm)) / denom

    dof = max(1, m - p)
    s2 = float(np.sum(r0 ** 2) / dof)
    jtj = J.T @ J
    # Mild Tikhonov stabilization only if near-singular
    diag_scale = np.maximum(np.diag(jtj), 1e-12)
    reg = 1e-10 * np.diag(diag_scale)
    try:
        cov = s2 * np.linalg.pinv(jtj + reg)
    except np.linalg.LinAlgError:
        cov = np.zeros((p, p))
    se = np.sqrt(np.maximum(0.0, np.diag(cov)))
    ci_lo = np.maximum([b[0] for b in bounds], theta_hat - 1.96 * se)
    ci_hi = np.minimum([b[1] for b in bounds], theta_hat + 1.96 * se)

    # Flag near-bound estimates (within 1% of range)
    at_bound = []
    for j, (lo, hi) in enumerate(bounds):
        rng = max(1e-12, hi - lo)
        at_bound.append(bool((theta_hat[j] - lo) / rng < 0.01 or (hi - theta_hat[j]) / rng < 0.01))

    # Draw parameter samples for approximate forecast uncertainty band
    rng = np.random.default_rng(seed)
    draws = []
    try:
        # Ensure PSD for multivariate sampling
        eigvals, eigvecs = np.linalg.eigh(cov)
        eigvals = np.maximum(eigvals, 0.0)
        L = eigvecs @ np.diag(np.sqrt(eigvals))
        z = rng.standard_normal((rng_draws, p))
        raw = theta_hat[None, :] + z @ L.T
        for row in raw:
            clipped = np.clip(row, [b[0] for b in bounds], [b[1] for b in bounds])
            draws.append(clipped)
    except Exception:
        draws = [theta_hat.copy() for _ in range(min(50, rng_draws))]

    return se, ci_lo, ci_hi, at_bound, np.asarray(draws)


def fit_track_a_rebalanced(df: pd.DataFrame) -> dict:
    """Re-run Track A with variance-normalized loss and flow-calibrated A_ref = 1e-4 * N."""
    print("=== 1. REBALANCED TRACK A CALIBRATION (MD & CA, A_ref=1e-4*N) ===")
    tr_md, te_md = partition_train_test(df, state_code="MD")
    full_md = pd.concat([tr_md, te_md], ignore_index=True)
    N_md = float(tr_md["population_N"].iloc[0])
    A_ref_md = 1e-4 * N_md

    t_tr = np.arange(len(tr_md), dtype=float)
    t_full = np.arange(len(full_md), dtype=float)
    t_te = t_full[len(tr_md):]

    obs_adm_tr = tr_md["daily_hosp_admissions_obs"].values.astype(float)
    obs_adm_te = te_md["daily_hosp_admissions_obs"].values.astype(float)
    obs_adm_full = full_md["daily_hosp_admissions_obs"].values.astype(float)
    obs_mask_tr = tr_md["mask_adherence_norm"].values.astype(float)
    sd_adm = max(1.0, float(np.std(obs_adm_tr)))
    sd_mask = max(1e-3, float(np.std(obs_mask_tr)))

    mob_vals_full = full_md["composite_mobility_mob"].values.astype(float)
    mob_pchip = PchipInterpolator(t_full, mob_vals_full, extrapolate=True)
    # Continuous linear interpolation over smooth pre-sampled PCHIP grid (no step kinks)
    t_lut = np.linspace(0.0, float(t_full[-1]), int(t_full[-1] * 4) + 1)
    mob_lut = mob_pchip(t_lut)
    mob_max_i = len(mob_lut) - 2
    def mob_fn(t):
        x = min(max(float(t) * 4.0, 0.0), float(mob_max_i))
        i = int(x)
        frac = x - i
        return float(mob_lut[i] + frac * (mob_lut[i + 1] - mob_lut[i]))

    # --- BaselineSEIR (3 params) ---
    b_base = [(0.15, 0.60), (0.005, 0.08), (1.0, 200.0)]

    def sim_base(th, t_grid):
        beta0, rho, I0 = th
        m = BaselineSEIR(N=N_md, beta0=beta0, gamma=GAMMA, sigma=SIGMA, rho=rho)
        _, _, adm = m.simulate((t_grid[0], t_grid[-1]), [N_md - I0, 0.0, I0, 0.0], t_grid)
        return adm

    def res_base(th):
        return (sim_base(th, t_tr) - obs_adm_tr) / sd_adm

    def loss_base(th):
        try:
            r = res_base(th)
            return float(np.mean(r ** 2)) if np.all(np.isfinite(r)) else 1e12
        except Exception:
            return 1e12

    print("  [1/3] Fitting BaselineSEIR...", flush=True)
    de_b = differential_evolution(loss_base, b_base, popsize=6, maxiter=25, seed=42, polish=True)
    th_base = de_b.x
    adm_base_tr = sim_base(th_base, t_tr)
    adm_base_full = sim_base(th_base, t_full)
    adm_base_te = adm_base_full[len(tr_md):]

    # --- ExogenousMobilitySEIR (4 params) ---
    b_exo = [(0.15, 0.60), (0.1, 3.0), (0.005, 0.08), (1.0, 200.0)]

    def sim_exo(th, t_grid):
        beta0, alpha, rho, I0 = th
        m = ExogenousMobilitySEIR(N=N_md, beta0=beta0, gamma=GAMMA, sigma=SIGMA, rho=rho, alpha=alpha, mobility_func=mob_fn)
        _, _, adm = m.simulate((t_grid[0], t_grid[-1]), [N_md - I0, 0.0, I0, 0.0], t_grid)
        return adm

    def sim_exo_fast(th):
        beta0, alpha, rho, I0 = th
        def rhs(t, y):
            S, E, I, R = y
            mv = mob_fn(t)
            be = beta0 * max(0.05, 1.0 + alpha * mv)
            inf = be * max(0.0, S) * max(0.0, I) / N_md
            return np.array([-inf, inf - SIGMA * E, SIGMA * E - GAMMA * I, GAMMA * I])
        ys = _rk4_integrate(rhs, [N_md - I0, 0.0, I0, 0.0], len(t_tr) - 1, substeps=4)
        return np.maximum(0.0, rho * GAMMA * ys[:, 2])

    def res_exo(th):
        return (sim_exo_fast(th) - obs_adm_tr) / sd_adm

    def loss_exo(th):
        try:
            r = res_exo(th)
            return float(np.mean(r ** 2)) if np.all(np.isfinite(r)) else 1e12
        except Exception:
            return 1e12

    print("  [2/3] Fitting ExogenousMobilitySEIR...", flush=True)
    de_e = differential_evolution(loss_exo, b_exo, popsize=10, maxiter=40, seed=42, polish=True)
    th_exo = de_e.x
    adm_exo_tr = sim_exo(th_exo, t_tr)
    adm_exo_full = sim_exo(th_exo, t_full)
    adm_exo_te = adm_exo_full[len(tr_md):]

    # --- EndogenousSEIRH (5 params, variance-normalized dual-stream loss, A_ref = 1e-4 * N) ---
    b_endo = [(0.15, 0.80), (0.5, 100.0), (0.005, 0.25), (0.005, 0.08), (1.0, 200.0)]

    def sim_endo(th, t_grid, N_val=N_md, A_val=A_ref_md):
        beta0, k, eta, rho, I0 = th
        H0 = (rho * GAMMA * I0) / DELTA
        m = EndogenousSEIRH(N=N_val, beta0=beta0, gamma=GAMMA, sigma=SIGMA, rho=rho, delta=DELTA, k=k, eta=eta, A_ref=A_val)
        _, y, adm = m.simulate((t_grid[0], t_grid[-1]), [N_val - I0 - H0, 0.0, I0, H0, 0.0, 0.0], t_grid)
        return adm, observation_link(y[5]), y[5]

    def res_endo(th):
        adm, msk, _ = sim_endo(th, t_tr)
        return np.concatenate([(adm - obs_adm_tr) / sd_adm, (msk - obs_mask_tr) / sd_mask])

    def loss_endo(th):
        try:
            adm, msk, _ = sim_endo(th, t_tr)
            if not (np.all(np.isfinite(adm)) and np.all(np.isfinite(msk))):
                return 1e12
            return float(np.mean(((adm - obs_adm_tr) / sd_adm) ** 2) + np.mean(((msk - obs_mask_tr) / sd_mask) ** 2))
        except Exception:
            return 1e12

    t0 = time.time()
    print("  [3/3] Fitting EndogenousSEIRH (MD)...", flush=True)
    de_en = differential_evolution(loss_endo, b_endo, popsize=8, maxiter=30, seed=42, polish=False)
    loc_en = minimize(loss_endo, de_en.x, method="L-BFGS-B", bounds=b_endo, options={"ftol": 1e-12, "gtol": 1e-8})
    th_endo = loc_en.x if loc_en.fun <= de_en.fun else de_en.x
    se_en, lo_en, hi_en, bd_en, draws_en = _gn_ci(res_endo, th_endo, b_endo, len(t_tr) * 2, rng_draws=120, seed=42)
    adm_endo_tr, msk_endo_tr, _ = sim_endo(th_endo, t_tr)
    adm_endo_full, msk_endo_full, _ = sim_endo(th_endo, t_full)
    adm_endo_te = adm_endo_full[len(tr_md):]

    # Forecast uncertainty envelope from parameter covariance draws
    band_trajs = []
    for dr in draws_en[:80]:
        try:
            a, _, _ = sim_endo(dr, t_full)
            if np.all(np.isfinite(a)):
                band_trajs.append(a)
        except Exception:
            pass
    band_arr = np.asarray(band_trajs)
    p05 = np.percentile(band_arr, 5, axis=0)
    p95 = np.percentile(band_arr, 95, axis=0)

    print(f"  MD Endogenous (rebalanced, {time.time()-t0:.1f}s): {np.round(th_endo, 4)}, at_bound={bd_en}")
    print(f"  95% CI lo={np.round(lo_en,4)}, hi={np.round(hi_en,4)}")

    # Evaluate train and holdout scores
    def pack(obs_t, sim_t, obs_h, sim_h, t_train, t_test, p_cnt):
        tr_s = evaluate_model_performance(t_train, obs_t, sim_t, p=p_cnt)
        te_s = evaluate_model_performance(t_test, obs_h, sim_h, p=p_cnt)
        tr_s["rmse"] = _rmse(obs_t, sim_t)
        te_s["rmse"] = _rmse(obs_h, sim_h)
        tr_s["r2"] = _r2(obs_t, sim_t)
        te_s["r2"] = _r2(obs_h, sim_h)
        return {"train": tr_s, "holdout": te_s}

    sc_base = pack(obs_adm_tr, adm_base_tr, obs_adm_te, adm_base_te, t_tr, t_te, 3)
    sc_exo = pack(obs_adm_tr, adm_exo_tr, obs_adm_te, adm_exo_te, t_tr, t_te, 4)
    sc_endo = pack(obs_adm_tr, adm_endo_tr, obs_adm_te, adm_endo_te, t_tr, t_te, 5)
    sc_endo["train"]["mask_mae"] = compute_mae(obs_mask_tr, msk_endo_tr)

    print(f"  MD Train MAE:   Base={sc_base['train']['mae']:.2f}, Exo={sc_exo['train']['mae']:.2f}, Endo={sc_endo['train']['mae']:.2f} (Mask MAE={sc_endo['train']['mask_mae']:.3f})")
    print(f"  MD Holdout MAE: Base={sc_base['holdout']['mae']:.2f}, Exo={sc_exo['holdout']['mae']:.2f}, Endo={sc_endo['holdout']['mae']:.2f}")
    print(f"  MD Delta AICc (Exo - Endo) = {sc_exo['holdout']['aic'] - sc_endo['holdout']['aic']:.2f}")

    # --- California Independent & Zero-Shot Transfer ---
    tr_ca, te_ca = partition_train_test(df, state_code="CA")
    full_ca = pd.concat([tr_ca, te_ca], ignore_index=True)
    N_ca = float(tr_ca["population_N"].iloc[0])
    A_ref_ca = 1e-4 * N_ca
    obs_adm_tr_ca = tr_ca["daily_hosp_admissions_obs"].values.astype(float)
    obs_adm_te_ca = te_ca["daily_hosp_admissions_obs"].values.astype(float)
    obs_adm_full_ca = full_ca["daily_hosp_admissions_obs"].values.astype(float)
    obs_mask_tr_ca = tr_ca["mask_adherence_norm"].values.astype(float)
    sd_adm_ca = max(1.0, float(np.std(obs_adm_tr_ca)))
    sd_mask_ca = max(1e-3, float(np.std(obs_mask_tr_ca)))

    th_trans = th_endo.copy()
    th_trans[4] = th_endo[4] * (N_ca / N_md)
    adm_trans_full, _, _ = sim_endo(th_trans, t_full, N_val=N_ca, A_val=A_ref_ca)
    adm_trans_te = adm_trans_full[len(tr_ca):]
    sc_trans = evaluate_model_performance(t_te, obs_adm_te_ca, adm_trans_te, p=5)

    b_endo_ca = [(0.15, 0.80), (0.5, 100.0), (0.005, 0.25), (0.005, 0.08), (1.0, 1000.0)]

    def res_ca(th):
        adm, msk, _ = sim_endo(th, t_tr, N_val=N_ca, A_val=A_ref_ca)
        return np.concatenate([(adm - obs_adm_tr_ca) / sd_adm_ca, (msk - obs_mask_tr_ca) / sd_mask_ca])

    def loss_ca(th):
        try:
            adm, msk, _ = sim_endo(th, t_tr, N_val=N_ca, A_val=A_ref_ca)
            if not (np.all(np.isfinite(adm)) and np.all(np.isfinite(msk))):
                return 1e12
            return float(np.mean(((adm - obs_adm_tr_ca) / sd_adm_ca) ** 2) + np.mean(((msk - obs_mask_tr_ca) / sd_mask_ca) ** 2))
        except Exception:
            return 1e12

    print("  [CA] Fitting EndogenousSEIRH (CA)...", flush=True)
    de_ca = differential_evolution(loss_ca, b_endo_ca, popsize=8, maxiter=30, seed=42, polish=False)
    loc_ca = minimize(loss_ca, de_ca.x, method="L-BFGS-B", bounds=b_endo_ca, options={"ftol": 1e-12, "gtol": 1e-8})
    th_ca = loc_ca.x if loc_ca.fun <= de_ca.fun else de_ca.x
    se_ca, lo_ca, hi_ca, bd_ca, _ = _gn_ci(res_ca, th_ca, b_endo_ca, len(t_tr) * 2, rng_draws=40, seed=42)
    adm_ca_full, msk_ca_full, _ = sim_endo(th_ca, t_full, N_val=N_ca, A_val=A_ref_ca)
    adm_ca_te = adm_ca_full[len(tr_ca):]
    sc_ca = evaluate_model_performance(t_te, obs_adm_te_ca, adm_ca_te, p=5)
    sc_ca["train_mae"] = compute_mae(obs_adm_tr_ca, adm_ca_full[:len(tr_ca)])
    sc_ca["train_mask_mae"] = compute_mae(obs_mask_tr_ca, msk_ca_full[:len(tr_ca)])

    print(f"  CA Endogenous (rebalanced): {np.round(th_ca, 4)}, at_bound={bd_ca}")
    print(f"  CA Zero-shot MAE={sc_trans['mae']:.2f} vs Indep CA MAE={sc_ca['mae']:.2f}")
    print(f"  k_MD/k_CA = {th_endo[1]/th_ca[1]:.3f}, eta_MD/eta_CA = {th_endo[2]/th_ca[2]:.3f}")

    # Plot monochrome/grayscale publication figure: journal_track_a_rebalanced.png
    plt.rcParams.update({"font.family": "serif", "font.size": 9.0, "axes.edgecolor": "#222222"})
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.6), gridspec_kw={"hspace": 0.34, "wspace": 0.24})
    dates_full = pd.to_datetime(full_md["date"])
    split_dt = pd.to_datetime(tr_md["date"].iloc[-1])

    # Panel A: MD admissions + 90% param band
    ax = axes[0, 0]
    ax.scatter(dates_full, obs_adm_full, s=7, color="#666666", alpha=0.55, label="Observed HHS")
    ax.fill_between(dates_full, p05, p95, color="#BDBDBD", alpha=0.45, label="Endogenous 90% param. band")
    ax.plot(dates_full, adm_endo_full, color="#000000", lw=2.0, label=f"Endogenous SEIR-H (MAE {sc_endo['holdout']['mae']:.1f}/d)")
    ax.plot(dates_full, adm_base_full, color="#555555", lw=1.3, ls="--", label=f"Baseline SEIR (MAE {sc_base['holdout']['mae']:.1f}/d)")
    ax.plot(dates_full, adm_exo_full, color="#888888", lw=1.3, ls=":", label=f"Exog. Mobility (MAE {sc_exo['holdout']['mae']:.1f}/d)")
    ax.axvline(split_dt, color="#000000", ls="-.", lw=1.0)
    ax.set_ylim(0, min(1150, max(obs_adm_full.max(), adm_base_full.max()) * 1.15))
    ax.set_title("A. MD Rebalanced Calibration & Holdout (A_ref = 10^-4 N)", fontweight="bold", fontsize=9.8)
    ax.set_ylabel("Daily admissions (persons/day)")
    ax.legend(loc="upper left", fontsize=7.2, frameon=True, edgecolor="#CCCCCC")
    ax.grid(True, color="#E5E5E5", lw=0.5)

    # Panel B: MD mask adherence fit
    ax = axes[0, 1]
    obs_mask_full = full_md["mask_adherence_norm"].values.astype(float)
    ax.scatter(dates_full, obs_mask_full, s=7, color="#666666", alpha=0.55, label="Delphi CTIS survey")
    ax.plot(dates_full, msk_endo_full, color="#000000", lw=2.0, label=f"Hill link g(M(t)) (Train MAE {sc_endo['train']['mask_mae']:.3f})")
    ax.axvline(split_dt, color="#000000", ls="-.", lw=1.0)
    ax.set_ylim(0.0, 1.05)
    ax.set_title("B. MD Mask Adherence Link (Variance-Normalized Loss)", fontweight="bold", fontsize=9.8)
    ax.set_ylabel("Mask adherence proportion")
    ax.legend(loc="lower right", fontsize=7.5, frameon=True, edgecolor="#CCCCCC")
    ax.grid(True, color="#E5E5E5", lw=0.5)

    # Panel C: CA transfer vs indep
    ax = axes[1, 0]
    ax.scatter(dates_full, obs_adm_full_ca, s=7, color="#666666", alpha=0.55, label="Observed CA HHS")
    ax.plot(dates_full, adm_trans_full, color="#000000", lw=2.0, ls="--", label=f"Zero-shot MD->CA (MAE {sc_trans['mae']:.1f}/d)")
    ax.plot(dates_full, adm_ca_full, color="#333333", lw=1.8, label=f"Independent CA fit (MAE {sc_ca['mae']:.1f}/d)")
    ax.axvline(split_dt, color="#000000", ls="-.", lw=1.0)
    ax.set_ylim(0, max(obs_adm_full_ca.max(), adm_trans_full.max(), adm_ca_full.max()) * 1.15)
    ax.set_title("C. CA Generalization (Rebalanced, A_ref = 10^-4 N)", fontweight="bold", fontsize=9.8)
    ax.set_ylabel("Daily admissions (persons/day)")
    ax.set_xlabel("Date")
    ax.legend(loc="upper left", fontsize=7.5, frameon=True, edgecolor="#CCCCCC")
    ax.grid(True, color="#E5E5E5", lw=0.5)

    # Panel D: Holdout MAE comparison bar chart (legacy vs rebalanced)
    ax = axes[1, 1]
    labels = ["Baseline\nSEIR", "Exogenous\nMobility", "Endogenous\nSEIR-H"]
    x = np.arange(3)
    w = 0.36
    vals_rb = [sc_base["holdout"]["mae"], sc_exo["holdout"]["mae"], sc_endo["holdout"]["mae"]]
    b1 = ax.bar(x, vals_rb, width=0.52, color=["#B0B0B0", "#707070", "#1F1F1F"], edgecolor="#000000", lw=0.8)
    for bar, v in zip(b1, vals_rb):
        ax.text(bar.get_x() + bar.get_width() / 2.0, v + max(vals_rb) * 0.02, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, max(vals_rb) * 1.22)
    ax.set_ylabel("Holdout MAE (persons/day)")
    ax.set_title("D. Rebalanced MD Holdout MAE Comparison", fontweight="bold", fontsize=9.8)
    ax.grid(True, axis="y", color="#E5E5E5", lw=0.5)

    for ax in [axes[0, 0], axes[0, 1], axes[1, 0]]:
        ax.tick_params(axis="x", rotation=20)
    fig.savefig(FIG_DIR / "journal_track_a_rebalanced.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    names = ["beta0", "k", "eta", "rho", "I0"]
    return {
        "A_ref_scale": 1e-4,
        "loss_type": "variance_normalized_mse",
        "md_baseline": {"params": {"beta0": float(th_base[0]), "rho": float(th_base[1]), "I0": float(th_base[2])}, "scores": sc_base},
        "md_exogenous": {"params": {"beta0": float(th_exo[0]), "alpha": float(th_exo[1]), "rho": float(th_exo[2]), "I0": float(th_exo[3])}, "scores": sc_exo},
        "md_endogenous": {
            "params": {n: float(v) for n, v in zip(names, th_endo)},
            "se": {n: float(v) for n, v in zip(names, se_en)},
            "ci95_lo": {n: float(v) for n, v in zip(names, lo_en)},
            "ci95_hi": {n: float(v) for n, v in zip(names, hi_en)},
            "at_bound": {n: bool(v) for n, v in zip(names, bd_en)},
            "scores": sc_endo,
        },
        "ca_transfer_scores": sc_trans,
        "ca_endogenous": {
            "params": {n: float(v) for n, v in zip(names, th_ca)},
            "se": {n: float(v) for n, v in zip(names, se_ca)},
            "ci95_lo": {n: float(v) for n, v in zip(names, lo_ca)},
            "ci95_hi": {n: float(v) for n, v in zip(names, hi_ca)},
            "at_bound": {n: bool(v) for n, v in zip(names, bd_ca)},
            "scores": sc_ca,
        },
    }


def fix_legacy_nb08_figures(df: pd.DataFrame) -> None:
    """Repair Panel B y-axis date-tick bug in 08_md_in_sample_fits.png and Panel C overlap in 08_blindfolded_exam_forecasts.png."""
    print("=== 2. FIXING LEGACY NB08 FIGURES (PANEL B TICKS & PANEL C LEGEND) ===")
    tr_md, te_md = partition_train_test(df, state_code="MD")
    full_md = pd.concat([tr_md, te_md], ignore_index=True)
    N_md = float(tr_md["population_N"].iloc[0])
    t_tr = np.arange(len(tr_md), dtype=float)
    t_full = np.arange(len(full_md), dtype=float)
    t_te = t_full[len(tr_md):]

    obs_adm_tr = tr_md["daily_hosp_admissions_obs"].values.astype(float)
    obs_adm_te = te_md["daily_hosp_admissions_obs"].values.astype(float)
    obs_adm_full = full_md["daily_hosp_admissions_obs"].values.astype(float)
    obs_mask_tr = tr_md["mask_adherence_norm"].values.astype(float)

    # Exact calibrated NB08 parameters (legacy run)
    p_b = {"beta0": 0.2, "rho": 0.015, "I0": 1.0}
    p_e = {"beta0": 0.21578595422812974, "alpha": 0.8844161089968581, "rho": 0.059682196724294846, "I0": 20.797784726013067}
    p_en = {"beta0": 0.5275286335618848, "k": 50.0, "eta": 0.15, "rho": 0.015, "I0": 50.0}

    mob_full = full_md["composite_mobility_mob"].values.astype(float)
    mob_fn = lambda t: float(np.interp(t, t_full, mob_full))

    _, _, adm_base_full = BaselineSEIR(N=N_md, beta0=p_b["beta0"], rho=p_b["rho"]).simulate(
        (0, t_full[-1]), [N_md - p_b["I0"], 0.0, p_b["I0"], 0.0], t_full
    )
    _, _, adm_exo_full = ExogenousMobilitySEIR(N=N_md, beta0=p_e["beta0"], alpha=p_e["alpha"], rho=p_e["rho"], mobility_func=mob_fn).simulate(
        (0, t_full[-1]), [N_md - p_e["I0"], 0.0, p_e["I0"], 0.0], t_full
    )
    H0 = (p_en["rho"] * GAMMA * p_en["I0"]) / DELTA
    _, y_en_full, adm_endo_full = EndogenousSEIRH(
        N=N_md, beta0=p_en["beta0"], k=p_en["k"], eta=p_en["eta"], rho=p_en["rho"]
    ).simulate((0, t_full[-1]), [N_md - p_en["I0"] - H0, 0.0, p_en["I0"], H0, 0.0, 0.0], t_full)

    n_tr = len(tr_md)
    dates_tr = pd.to_datetime(tr_md["date"])
    dates_full = pd.to_datetime(full_md["date"])
    split_dt = dates_tr.iloc[-1]

    pt_b = evaluate_model_performance(t_tr, obs_adm_tr, adm_base_full[:n_tr], p=3)
    pt_e = evaluate_model_performance(t_tr, obs_adm_tr, adm_exo_full[:n_tr], p=4)
    pt_en = evaluate_model_performance(t_tr, obs_adm_tr, adm_endo_full[:n_tr], p=5)

    ph_b = evaluate_model_performance(t_te, obs_adm_te, adm_base_full[n_tr:], p=3)
    ph_e = evaluate_model_performance(t_te, obs_adm_te, adm_exo_full[n_tr:], p=4)
    ph_en = evaluate_model_performance(t_te, obs_adm_te, adm_endo_full[n_tr:], p=5)

    plt.rcParams.update({"font.family": "serif", "font.size": 9.5, "axes.edgecolor": "#222222"})

    # Fixed 08_md_in_sample_fits.png (monochrome academic styling, fixed Panel B y-axis!)
    fig, axes = plt.subplots(3, 1, figsize=(11.5, 9.6), sharex=True)
    axes[0].plot(dates_tr, obs_adm_tr, ".", color="#555555", alpha=0.65, ms=4.5, label="Observed Admissions (Delphi HHS)")
    axes[0].plot(dates_tr, adm_base_full[:n_tr], color="#666666", lw=1.7, ls="-", label=f"Baseline SEIR (MAE={pt_b['mae']:.1f})")
    axes[0].plot(dates_tr, adm_exo_full[:n_tr], color="#888888", lw=1.7, ls="--", label=f"Exogenous Mobility (MAE={pt_e['mae']:.1f})")
    axes[0].plot(dates_tr, adm_endo_full[:n_tr], color="#000000", lw=2.2, label=f"Endogenous SEIR-H (MAE={pt_en['mae']:.1f})")
    axes[0].set_ylabel("Daily Admissions (persons/day)")
    axes[0].set_title("A. Legacy In-Sample Calibration: Daily Hospital Admissions (Maryland, Train Window)", fontweight="bold")
    axes[0].legend(loc="upper right", frameon=True, edgecolor="#CCCCCC", fontsize=8.5)
    axes[0].set_ylim(bottom=0)
    axes[0].grid(True, color="#E5E5E5", lw=0.5)

    axes[1].plot(dates_tr, obs_mask_tr, ".", color="#555555", alpha=0.65, ms=4.5, label="Delphi CTIS Mask Adherence (Observed)")
    axes[1].plot(dates_tr, np.full(len(dates_tr), 0.20, dtype=float), color="#666666", lw=1.5, ls=":", label="Baseline / Exogenous (No Memory, g(0)=0.20)")
    axes[1].plot(dates_tr, observation_link(y_en_full[5, :n_tr]), color="#000000", lw=2.2, label="Endogenous SEIR-H g(M(t)) Observation Link")
    axes[1].set_ylabel("Mask Adherence Proportion")
    axes[1].set_title("B. Behavioral Adherence: Latent Risk Observation Link vs. Delphi CTIS Survey", fontweight="bold")
    axes[1].legend(loc="upper left", frameon=True, edgecolor="#CCCCCC", fontsize=8.5)
    axes[1].set_ylim(0.0, 1.05)
    axes[1].set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    axes[1].grid(True, color="#E5E5E5", lw=0.5)

    beta_base = np.full(n_tr, p_b["beta0"], dtype=float)
    beta_exo = p_e["beta0"] * np.maximum(0.05, 1.0 + p_e["alpha"] * mob_full[:n_tr])
    beta_endo = p_en["beta0"] / (1.0 + p_en["k"] * np.maximum(0.0, y_en_full[5, :n_tr]))
    axes[2].plot(dates_tr, beta_base, color="#666666", lw=1.7, label=r"Baseline $\beta_0$ (Constant)")
    axes[2].plot(dates_tr, beta_exo, color="#888888", lw=1.7, ls="--", label=r"Exogenous $\beta_0(1 + \alpha\,\mathrm{Mob}(t))$")
    axes[2].plot(dates_tr, beta_endo, color="#000000", lw=2.2, label=r"Endogenous $\beta_{\mathrm{eff}}(M) = \beta_0/(1+kM)$")
    axes[2].set_ylabel(r"Effective Transmission $\beta(t)$ (day$^{-1}$)")
    axes[2].set_title("C. Transmission Modulation: Static vs. Exogenous vs. Endogenous Feedback", fontweight="bold")
    axes[2].legend(loc="lower left", frameon=True, edgecolor="#CCCCCC", fontsize=8.5)
    axes[2].set_xlabel("Date")
    axes[2].grid(True, color="#E5E5E5", lw=0.5)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "08_md_in_sample_fits.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Fixed 08_blindfolded_exam_forecasts.png (monochrome academic styling, zero overlap in Panel C!)
    fig = plt.figure(figsize=(12.2, 8.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 1.0], hspace=0.34, wspace=0.24)
    ax_top = fig.add_subplot(gs[0, :])
    ax_top.plot(dates_full, obs_adm_full, ".", color="#555555", alpha=0.65, ms=4.5, label="Observed Admissions (Delphi HHS)")
    ax_top.plot(dates_full, adm_base_full, color="#666666", lw=1.9, ls="-", label=f"Baseline SEIR (Holdout MAE={ph_b['mae']:.1f})")
    ax_top.plot(dates_full, adm_exo_full, color="#888888", lw=1.9, ls="--", label=f"Exogenous Mobility (Holdout MAE={ph_e['mae']:.1f})")
    ax_top.plot(dates_full, adm_endo_full, color="#000000", lw=2.3, label=f"Endogenous SEIR-H (Holdout MAE={ph_en['mae']:.1f})")
    ax_top.axvline(split_dt, color="#000000", ls="-.", lw=1.5, label="Train / Holdout Split (2020-09-30)")
    ax_top.axvspan(dates_full.iloc[0], split_dt, color="#E8E8E8", alpha=0.45, label="Training Window (T=214d)")
    ax_top.axvspan(split_dt, dates_full.iloc[-1], color="#D0D0D0", alpha=0.25, label="Holdout Window (T=212d)")
    ax_top.set_ylabel("Daily Admissions (persons/day)")
    ax_top.set_title("A. Out-of-Sample Winter 2020-2021 Forecast with Frozen Parameters (Legacy Calibration)", fontweight="bold")
    ax_top.legend(loc="upper left", frameon=True, edgecolor="#CCCCCC", fontsize=8.3, ncol=2)
    ax_top.set_ylim(0, max(obs_adm_full.max(), adm_endo_full.max(), adm_base_full.max()) * 1.18)
    ax_top.grid(True, color="#E5E5E5", lw=0.5)

    ax_bl = fig.add_subplot(gs[1, 0])
    models = ["Baseline\nSEIR", "Exogenous\nMobility", "Endogenous\nSEIR-H"]
    maes = [ph_b["mae"], ph_e["mae"], ph_en["mae"]]
    bars = ax_bl.bar(models, maes, color=["#B0B0B0", "#707070", "#1F1F1F"], edgecolor="#000000", lw=0.9, width=0.52)
    for bar in bars:
        yv = bar.get_height()
        ax_bl.text(bar.get_x() + bar.get_width() / 2.0, yv + 12, f"{yv:.1f}", ha="center", va="bottom", fontweight="bold", fontsize=9.5)
    ax_bl.set_ylabel("Holdout MAE (persons/day)")
    ax_bl.set_title("B. Out-of-Sample Holdout MAE Comparison", fontweight="bold")
    ax_bl.set_ylim(0, max(maes) * 1.22)
    ax_bl.grid(True, axis="y", color="#E5E5E5", lw=0.5)

    ax_br = fig.add_subplot(gs[1, 1])
    x = np.arange(3)
    width = 0.35
    dt_errs = [ph_b["peak_timing_error_days"], ph_e["peak_timing_error_days"], ph_en["peak_timing_error_days"]]
    da_errs = [ph_b["peak_amplitude_error_pct"], ph_e["peak_amplitude_error_pct"], ph_en["peak_amplitude_error_pct"]]
    b1 = ax_br.bar(x - width / 2, dt_errs, width, label="Peak Timing Error (days)", color="#C8C8C8", edgecolor="#000000", lw=0.8)
    b2 = ax_br.bar(x + width / 2, da_errs, width, label="Peak Amplitude Error (%)", color="#333333", edgecolor="#000000", lw=0.8)
    for b in b1:
        yv = b.get_height()
        ax_br.text(b.get_x() + b.get_width() / 2.0, yv + 7, f"{yv:.0f}d", ha="center", va="bottom", fontsize=8.8)
    for b in b2:
        yv = b.get_height()
        ax_br.text(b.get_x() + b.get_width() / 2.0, yv + 7, f"{yv:.0f}%", ha="center", va="bottom", fontsize=8.8)
    ax_br.set_xticks(x)
    ax_br.set_xticklabels(models)
    ax_br.set_title("C. Winter Wave Peak Errors (Timing vs. Amplitude)", fontweight="bold")
    ax_br.legend(loc="upper left", frameon=True, edgecolor="#CCCCCC", fontsize=8.3)
    ax_br.set_ylim(0, max(max(dt_errs), max(da_errs)) * 1.38)
    ax_br.grid(True, axis="y", color="#E5E5E5", lw=0.5)

    fig.savefig(FIG_DIR / "08_blindfolded_exam_forecasts.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("  Repaired 08_md_in_sample_fits.png and 08_blindfolded_exam_forecasts.png.")


def run_track_b_sensitivity() -> list[dict]:
    """Run exact 5D Routh-Hurwitz Hopf sensitivity across gamma, omega, and A_ref."""
    print("=== 3. TRACK B HOPF SENSITIVITY ANALYSIS ===")
    N_md = 6_177_224.0
    cases = [
        ("Canonical baseline", 0.10, 0.003, 1.0e-4 * N_md),
        ("Slower recovery (gamma=0.08)", 0.08, 0.003, 1.0e-4 * N_md),
        ("Faster recovery (gamma=0.12)", 0.12, 0.003, 1.0e-4 * N_md),
        ("Slower waning (omega=0.002)", 0.10, 0.002, 1.0e-4 * N_md),
        ("Faster waning (omega=0.005)", 0.10, 0.005, 1.0e-4 * N_md),
        ("Tighter risk scale (0.5e-4 N)", 0.10, 0.003, 0.5e-4 * N_md),
        ("Looser risk scale (2.0e-4 N)", 0.10, 0.003, 2.0e-4 * N_md),
    ]
    out = []
    for label, g, om, ar in cases:
        hopfs = find_exact_hopf_thresholds(
            N=N_md, beta0=0.45, gamma=g, rho=0.035, delta=0.10,
            omega=om, k=20.0, eta=0.10, theta=0.02, lam=2.0, A_ref=ar,
            mu_range=(0.0, 0.15), n_scan=250,
        )
        if len(hopfs) >= 2:
            mc1 = float(hopfs[0]["mu_c"])
            mc2 = float(hopfs[-1]["mu_c"])
            t1 = float(2.0 * np.pi / hopfs[0]["omega_0"]) if hopfs[0]["omega_0"] > 0 else None
            t2 = float(2.0 * np.pi / hopfs[-1]["omega_0"]) if hopfs[-1]["omega_0"] > 0 else None
        elif len(hopfs) == 1:
            mc1, mc2 = float(hopfs[0]["mu_c"]), None
            t1 = float(2.0 * np.pi / hopfs[0]["omega_0"]) if hopfs[0]["omega_0"] > 0 else None
            t2 = None
        else:
            mc1, mc2, t1, t2 = None, None, None, None
        row = {
            "label": label, "gamma": g, "omega": om, "A_ref_scale": ar / N_md,
            "n_hopf": len(hopfs), "mu_c1": mc1, "mu_c2": mc2,
            "width": (mc2 - mc1) if (mc1 is not None and mc2 is not None) else None,
            "period_c1_d": t1, "period_c2_d": t2,
        }
        out.append(row)
        print(f"  {label:30s}: n={len(hopfs)}, mu_c1={mc1}, mu_c2={mc2}")
    return out


def fit_track_c_converged(df: pd.DataFrame) -> dict:
    """Re-run 2021 OWID SVIR calibration with converged DE + L-BFGS-B budget and variance-normalized loss."""
    print("=== 4. CONVERGED TRACK C 2021 OWID CALIBRATION (MD & CA) ===")
    df = df.copy()
    df["date_dt"] = pd.to_datetime(df["date"])

    results = {}
    plt.rcParams.update({"font.family": "serif", "font.size": 9.0, "axes.edgecolor": "#222222"})
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.6), sharex="col", gridspec_kw={"hspace": 0.28, "wspace": 0.24})

    for col_idx, sc in enumerate(["MD", "CA"]):
        sub = df[(df["state_code"] == sc) & (df["date_dt"] >= "2021-01-12")].sort_values("date_dt").reset_index(drop=True)
        N_sc = float(sub["population_N"].iloc[0])
        A_sc = 1e-4 * N_sc
        dates_sc = sub["date_dt"]
        t_arr = np.arange(len(sub), dtype=float)
        obs_adm = sub["daily_hosp_admissions_obs"].values.astype(float)
        obs_mask = sub["mask_adherence_norm"].values.astype(float)
        obs_V_pct = sub["cumulative_vax_pct_V"].values.astype(float)
        sd_adm = max(1.0, float(np.std(obs_adm)))
        sd_mask = max(1e-3, float(np.std(obs_mask)))

        nu_cond = sub["vaccine_velocity_nu"].values / np.maximum(0.10, 1.0 - obs_V_pct / 100.0)
        pchip_cond = PchipInterpolator(t_arr, nu_cond, extrapolate=True)
        t_end = float(t_arr[-1])
        t_nlut = np.linspace(0.0, t_end, int(t_end * 4) + 1)
        nu_lut = np.maximum(0.0, pchip_cond(t_nlut))
        nu_max_i = len(nu_lut) - 2
        def nu_fn(t, lut=nu_lut, mi=nu_max_i):
            x = min(max(float(t) * 4.0, 0.0), float(mi))
            i = int(x)
            return float(lut[i] + (x - i) * (lut[i + 1] - lut[i]))

        V0 = N_sc * (float(obs_V_pct[0]) / 100.0)
        I_est = max(100.0, float(obs_adm[0]) / (0.035 * GAMMA))
        m0_clip = float(np.clip(obs_mask[0], 0.21, 0.94))
        M0 = 0.50 * (m0_clip - 0.20) / (0.95 - m0_clip)
        R0_init = 0.15 * N_sc

        bounds = [
            (0.25, 0.65), (5.0, 60.0), (0.0, 40.0), (0.30, 0.95),
            (0.005, 0.10), (0.020, 0.050), (0.4 * I_est, 1.6 * I_est),
        ]
        names = ["beta0", "kS", "kV", "epsilon", "eta", "rho", "I0"]

        def sim_svir(th):
            beta0, kS, kV, eps, eta, rho, I0 = th
            S0 = N_sc - V0 - I0 - R0_init
            if S0 <= 0 or kV > kS:
                return None, None
            m = SVIRRiskCompensation(
                N=N_sc, beta0=beta0, gamma=GAMMA, kS=kS, kV=kV,
                epsilon=eps, eta=eta, rho=rho, vax_rate_func=nu_fn, A_ref=A_sc
            )
            _, y, adm = m.simulate((0.0, t_end), [S0, V0, I0, R0_init, M0], t_arr)
            return adm, y

        def sim_svir_fast(th):
            beta0, kS, kV, eps, eta, rho, I0 = th
            S0 = N_sc - V0 - I0 - R0_init
            if S0 <= 0 or kV > kS:
                return None, None
            def rhs(t, y):
                S, V, I, R, M = y
                Sp, Vp, Ip, Mp = max(0.0, S), max(0.0, V), max(0.0, I), max(0.0, M)
                nv = nu_fn(t)
                bS = beta0 / (1.0 + kS * Mp)
                bV = (1.0 - eps) * beta0 / (1.0 + kV * Mp)
                iS = bS * Sp * Ip / N_sc
                iV = bV * Vp * Ip / N_sc
                adm_t = rho * GAMMA * Ip
                return np.array([-iS - nv * Sp, nv * Sp - iV, iS + iV - GAMMA * Ip, GAMMA * Ip, eta * (adm_t / A_sc - M)])
            ys = _rk4_integrate(rhs, [S0, V0, I0, R0_init, M0], int(t_end), substeps=4)
            return np.maximum(0.0, rho * GAMMA * ys[:, 2]), ys.T

        def res_svir(th):
            adm, y = sim_svir_fast(th)
            if adm is None or not np.all(np.isfinite(adm)):
                return np.full(2 * len(t_arr), 1e4)
            msk = observation_link(y[4])
            return np.concatenate([(adm - obs_adm) / sd_adm, (msk - obs_mask) / sd_mask])

        def loss_svir(th):
            adm, y = sim_svir_fast(th)
            if adm is None or not np.all(np.isfinite(adm)):
                return 1e12
            msk = observation_link(y[4])
            return float(np.mean(((adm - obs_adm) / sd_adm) ** 2) + np.mean(((msk - obs_mask) / sd_mask) ** 2))

        t0 = time.time()
        print(f"  [Track C {sc}] Running converged DE (pop=8, iter=30) + L-BFGS-B...", flush=True)
        de = differential_evolution(loss_svir, bounds, popsize=8, maxiter=30, seed=42, polish=False)
        loc = minimize(loss_svir, de.x, method="L-BFGS-B", bounds=bounds, options={"ftol": 1e-11, "gtol": 1e-8, "maxiter": 100})
        th_hat = loc.x if loc.fun <= de.fun else de.x
        se, lo, hi, at_bd, _ = _gn_ci(res_svir, th_hat, bounds, 2 * len(t_arr), rng_draws=20, seed=42)
        adm_fit, y_fit = sim_svir(th_hat)
        msk_fit = observation_link(y_fit[4])
        elapsed = time.time() - t0

        # Counterfactuals on fixed baseline (matching NB10)
        y0_cf = [N_sc - V0 - I_est - R0_init, V0, I_est, R0_init, M0]
        _, yc, adm_caut = SVIRRiskCompensation(N=N_sc, beta0=0.45, gamma=GAMMA, kS=20.0, kV=20.0, epsilon=0.85, eta=0.04, rho=0.035, vax_rate_func=nu_fn, A_ref=A_sc).simulate((0.0, t_end), y0_cf, t_arr)
        _, ys, adm_sev = SVIRRiskCompensation(N=N_sc, beta0=0.45, gamma=GAMMA, kS=20.0, kV=1.0, epsilon=0.50, eta=0.04, rho=0.035, vax_rate_func=nu_fn, A_ref=A_sc).simulate((0.0, t_end), y0_cf, t_arr)
        excess_pct = float(((N_sc - ys[0, -1] - ys[1, -1]) - (N_sc - yc[0, -1] - yc[1, -1])) / N_sc * 100.0)

        adm_mae = compute_mae(obs_adm, adm_fit)
        mask_mae = compute_mae(obs_mask, msk_fit)
        adm_rmse = _rmse(obs_adm, adm_fit)
        adm_r2 = _r2(obs_adm, adm_fit)
        print(f"  {sc} ({elapsed:.1f}s): kV/kS={th_hat[2]/th_hat[1]:.3f}, eps={th_hat[3]:.3f}, Adm MAE={adm_mae:.1f}/d, Mask MAE={mask_mae:.4f}, R2_adm={adm_r2:.3f}, excess={excess_pct:.2f}%")

        results[sc] = {
            "params": {n: float(v) for n, v in zip(names, th_hat)},
            "se": {n: float(v) for n, v in zip(names, se)},
            "ci95_lo": {n: float(v) for n, v in zip(names, lo)},
            "ci95_hi": {n: float(v) for n, v in zip(names, hi)},
            "at_bound": {n: bool(v) for n, v in zip(names, at_bd)},
            "kV_over_kS": float(th_hat[2] / th_hat[1]),
            "adm_mae": adm_mae, "adm_rmse": adm_rmse, "adm_r2": adm_r2,
            "mask_mae": mask_mae, "excess_inf_pct": excess_pct,
            "cond_vax_end_pct": float(y_fit[1, -1] / N_sc * 100.0),
            "owid_vax_end_pct": float(obs_V_pct[-1]),
            "elapsed_s": elapsed,
            "n_evals_de_pop": 8, "n_evals_de_maxiter": 30, "polished": True,
        }

        ax_t = axes[0, col_idx]
        ax_b = axes[1, col_idx]
        ax_t.scatter(dates_sc, obs_adm, s=7, color="#666666", alpha=0.55, label="Observed HHS")
        ax_t.plot(dates_sc, adm_fit, color="#000000", lw=2.0, label=f"Converged SVIR (MAE {adm_mae:.1f}/d)")
        ax_t.plot(dates_sc, adm_caut, color="#666666", lw=1.4, ls="--", label="Cautious (kV/kS=1.0, E=0.85)")
        ax_t.plot(dates_sc, adm_sev, color="#333333", lw=1.6, ls="-.", label="Severe Comp. (kV/kS=0.05, E=0.50)")
        ax_t.set_title(f"{sc}: 2021 OWID Converged SVIR & Counterfactuals", fontweight="bold", fontsize=9.8)
        ax_t.set_ylabel("Daily admissions (persons/day)")
        ax_t.legend(loc="upper center", fontsize=7.2, frameon=True, edgecolor="#CCCCCC")
        ax_t.grid(True, color="#E5E5E5", lw=0.5)

        ax_b.scatter(dates_sc, obs_mask, s=7, color="#666666", alpha=0.55, label="Delphi CTIS survey")
        ax_b.plot(dates_sc, msk_fit, color="#000000", lw=2.0, label=f"Fitted g(M(t)) (MAE {mask_mae:.3f})")
        ax_b.set_ylabel("Mask adherence proportion")
        ax_b.set_xlabel("Date")
        ax_b.set_ylim(0.2, 1.05)
        ax_b.set_title(f"{sc}: Observed vs. Fitted Mask Adherence", fontweight="bold", fontsize=9.8)
        ax_b.legend(loc="lower left", fontsize=7.5, frameon=True, edgecolor="#CCCCCC")
        ax_b.grid(True, color="#E5E5E5", lw=0.5)
        ax_b.tick_params(axis="x", rotation=20)

    fig.savefig(FIG_DIR / "journal_track_c_owid_converged.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    return results


def main() -> None:
    df = pd.read_csv(ROOT / "data" / "processed" / "master_epidemic_behavior_panel.csv")
    fix_legacy_nb08_figures(df)
    track_a = fit_track_a_rebalanced(df)
    track_b_sens = run_track_b_sensitivity()
    track_c = fit_track_c_converged(df)

    payload = {
        "track_a_rebalanced": track_a,
        "track_b_sensitivity": track_b_sens,
        "track_c_converged": track_c,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nSaved all journal results to {OUT_JSON}")


if __name__ == "__main__":
    main()
