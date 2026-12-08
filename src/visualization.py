"""Publication-Grade Visualization Templates for Behavioral Epidemic Dynamics.

Provides reusable 300 DPI Matplotlib plotting functions for Track B (Phase 4) and
Track C (Phase 5) bifurcation diagrams, phase-portrait trajectories, wave-count heatmaps,
Hopf stability diagrams, and SVIR risk compensation safety contours.
"""

import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, TwoSlopeNorm


def apply_publication_style():
    """Configures consistent publication-grade Matplotlib styling."""
    plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
    plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
    plt.rcParams['font.size'] = 10
    plt.rcParams['axes.titlesize'] = 11
    plt.rcParams['axes.labelsize'] = 10
    plt.rcParams['figure.titlesize'] = 13
    plt.rcParams['figure.dpi'] = 150


def plot_2d_regime_heatmap(
    sweep_res,
    x_label,
    y_label,
    title_prefix='',
    out_path=None
):
    """Plots a 2-panel 2D bifurcation sweep showing wave counts and peak burden."""
    waves = np.asarray(sweep_res['num_waves'])
    peaks = np.asarray(sweep_res['peak_adm'])
    if waves.size == 0 or peaks.size == 0:
        raise ValueError("Cannot plot 2D regime heatmap for an empty sweep grid.")

    apply_publication_style()
    X, Y = np.meshgrid(sweep_res['param_x_vals'], sweep_res['param_y_vals'])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))

    # Panel A: Wave Count Classification
    max_w = max(3, int(np.max(waves)))
    cmap_w = matplotlib.colormaps['viridis'].resampled(max_w + 1)
    bounds = np.arange(-0.5, max_w + 1.5, 1.0)
    norm = BoundaryNorm(bounds, cmap_w.N)

    im1 = ax1.pcolormesh(X, Y, waves, cmap=cmap_w, norm=norm, shading='auto')
    cbar1 = fig.colorbar(im1, ax=ax1, ticks=np.arange(0, max_w + 1))
    cbar1.set_label('Detected Epidemic Wave Crests')
    ax1.set_xlabel(x_label)
    ax1.set_ylabel(y_label)
    ax1.set_title(f'{title_prefix}A. Multi-Wave Count Topology', fontweight='bold')

    # Panel B: Peak Daily Hospital Admissions
    ny, nx = peaks.shape
    if nx >= 2 and ny >= 2 and np.ptp(peaks) > 1e-12:
        cp2 = ax2.contourf(X, Y, peaks, levels=20, cmap='YlOrRd')
        cbar2 = fig.colorbar(cp2, ax=ax2)
        cbar2.set_label('Peak Daily Admissions [persons/day]')
        cs2 = ax2.contour(X, Y, peaks, levels=6, colors='black', linewidths=0.8, alpha=0.7)
        ax2.clabel(cs2, inline=True, fmt='%.0f', fontsize=8.5)
    else:
        im2 = ax2.pcolormesh(X, Y, peaks, cmap='YlOrRd', shading='auto')
        cbar2 = fig.colorbar(im2, ax=ax2)
        cbar2.set_label('Peak Daily Admissions [persons/day]')
    ax2.set_xlabel(x_label)
    ax2.set_ylabel(y_label)
    ax2.set_title(f'{title_prefix}B. Peak Hospital Burden Contour', fontweight='bold')

    fig.tight_layout()
    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        fig.savefig(out_path, dpi=300, bbox_inches='tight')
        plt.close(fig)
    return fig


def plot_hopf_bifurcation_diagram(
    mu_vals,
    I_star_frac,
    max_eig_re,
    lc_min_frac,
    lc_max_frac,
    delta_4_vals,
    hopf_thresholds,
    out_path=None
):
    """Plots 3-panel supercritical Hopf bifurcation diagram for SIRS-H-F."""
    apply_publication_style()
    fig, axes = plt.subplots(3, 1, figsize=(11, 10.5), sharex=True)

    mu_vals = np.asarray(mu_vals, dtype=float)
    I_star_frac = np.asarray(I_star_frac, dtype=float)
    max_eig_re = np.asarray(max_eig_re, dtype=float)
    lc_min_frac = np.asarray(lc_min_frac, dtype=float)
    lc_max_frac = np.asarray(lc_max_frac, dtype=float)
    delta_4_vals = np.asarray(delta_4_vals, dtype=float)

    stable_mask = max_eig_re < 0.0
    unstable_mask = max_eig_re >= 0.0

    # Use NaN masking so disjoint stable/unstable segments do not bridge across Hopf gaps
    I_stable_pct = np.where(stable_mask, I_star_frac * 100.0, np.nan)
    I_unstable_pct = np.where(unstable_mask, I_star_frac * 100.0, np.nan)
    lc_min_pct = np.where(unstable_mask, lc_min_frac * 100.0, np.nan)
    lc_max_pct = np.where(unstable_mask, lc_max_frac * 100.0, np.nan)

    # Panel A: Bifurcation branch + Limit Cycle Envelope
    axes[0].plot(
        mu_vals, I_stable_pct, 'o-', color='#0F766E', lw=2.2, ms=3,
        label=r'Stable Endemic Steady State $I^*/N$'
    )
    if np.any(unstable_mask):
        axes[0].plot(
            mu_vals, I_unstable_pct, '--', color='#DC2626', lw=2.0,
            label=r'Unstable Steady State ($\mathrm{Re}(\lambda_{1,2}) > 0$)'
        )
        axes[0].fill_between(
            mu_vals,
            lc_min_frac * 100.0,
            lc_max_frac * 100.0,
            where=unstable_mask,
            color='#F59E0B', alpha=0.25, label='Stable Limit Cycle Envelope $[I_{\\min}, I_{\\max}]/N$'
        )
        axes[0].plot(mu_vals, lc_max_pct, '-', color='#D97706', lw=2.0, label='Limit Cycle Upper Crest $I_{\\max}/N$')
        axes[0].plot(mu_vals, lc_min_pct, ':', color='#B45309', lw=2.0, label='Limit Cycle Lower Trough $I_{\\min}/N$')

    for idx, th in enumerate(hopf_thresholds):
        lbl = f"Hopf $\\mu_{{c{idx+1}}} = {th['mu_c']:.4f}$"
        axes[0].axvline(th['mu_c'], color='purple', linestyle='-.', lw=1.6, label=lbl)

    axes[0].set_ylabel('Infectious Share $I/N$ (%)')
    axes[0].set_title('A. Supercritical Hopf Bifurcation & Limit Cycle Envelope in Open SIRS-H-F', fontweight='bold')
    finite_lc = lc_max_frac[np.isfinite(lc_max_frac)]
    max_lc_pct = float(np.max(finite_lc) * 100.0) if finite_lc.size > 0 else 0.0
    axes[0].set_ylim(0.0, max(14.8, max_lc_pct * 1.28))
    axes[0].legend(loc='upper left', frameon=True, framealpha=0.95, fontsize=8.5, ncol=2)

    # Panel B: Leading Eigenvalue Real Part
    axes[1].axhline(0.0, color='black', lw=1.2, ls='--')
    axes[1].plot(mu_vals, max_eig_re, color='#1D4ED8', lw=2.2, label=r'$\max_i \mathrm{Re}(\lambda_i)$ of 5D Jacobian')
    axes[1].fill_between(
        mu_vals, 0.0, max_eig_re, where=(max_eig_re > 0.0),
        color='#EF4444', alpha=0.20, label='Oscillatory Instability Region'
    )
    for th in hopf_thresholds:
        axes[1].axvline(th['mu_c'], color='purple', linestyle='-.', lw=1.6)
    axes[1].set_ylabel(r'Leading $\mathrm{Re}(\lambda)$ [day$^{-1}$]')
    axes[1].set_title('B. Linear Stability Spectrum Crossing Imaginary Axis', fontweight='bold')
    axes[1].legend(loc='upper right', frameon=True)

    # Panel C: Routh-Hurwitz Determinant Delta_4
    axes[2].axhline(0.0, color='black', lw=1.2, ls='--')
    axes[2].plot(mu_vals, delta_4_vals, color='#7C3AED', lw=2.2, label=r'Routh-Hurwitz Minor $\Delta_4(\mu)$')
    for th in hopf_thresholds:
        axes[2].axvline(th['mu_c'], color='purple', linestyle='-.', lw=1.6)
    axes[2].set_xlabel(r'Fatigue Accumulation Rate $\mu$ [day$^{-1}$]')
    axes[2].set_ylabel(r'Hurwitz Determinant $\Delta_4$')
    axes[2].set_title(
        r'C. Routh-Hurwitz Criterion Verification ($\Delta_4 = 0$ at Hopf Bifurcation)',
        fontweight='bold'
    )
    axes[2].legend(loc='upper right', frameon=True)

    fig.tight_layout()
    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        fig.savefig(out_path, dpi=300, bbox_inches='tight')
        plt.close(fig)
    return fig


def _diverging_norm(arr):
    """Creates a zero-centered TwoSlopeNorm when values span negative and positive bounds."""
    finite_vals = arr[np.isfinite(arr)]
    if finite_vals.size == 0:
        return None
    vmin, vmax = float(np.min(finite_vals)), float(np.max(finite_vals))
    if vmin < 0.0 < vmax:
        return TwoSlopeNorm(vmin=vmin, vcenter=0.0, vmax=vmax)
    return None


def _plot_signed_panel(fig, ax, X, Y, Z, title, cbar_label, zero_label=None):
    """Renders a 2D signed delta contour/pcolormesh panel safely across arbitrary shapes."""
    ny, nx = Z.shape
    norm = _diverging_norm(Z)
    if nx >= 2 and ny >= 2 and np.ptp(Z) > 1e-12:
        cp = ax.contourf(X, Y, Z, levels=21, cmap='RdBu_r', norm=norm)
        cbar = fig.colorbar(cp, ax=ax)
        cbar.set_label(cbar_label)
        if float(np.min(Z)) < 0.0 < float(np.max(Z)):
            cs0 = ax.contour(X, Y, Z, levels=[0.0], colors='black', linewidths=2.2, linestyles='--')
            fmt_fn = (lambda _v, lbl=zero_label: lbl) if zero_label else '0.0'
            ax.clabel(cs0, inline=True, fmt=fmt_fn, fontsize=9)
    else:
        im = ax.pcolormesh(X, Y, Z, cmap='RdBu_r', norm=norm, shading='auto')
        cbar = fig.colorbar(im, ax=ax)
        cbar.set_label(cbar_label)
    ax.set_title(title, fontweight='bold')


def plot_svir_risk_compensation_contours(
    sweep_res,
    kS=None,
    M_overlay=None,
    title_prefix='',
    out_path=None
):
    """Plots 2-panel Track C SVIR risk compensation safety contours over (epsilon, kV/kS)."""
    delta_inf = np.asarray(sweep_res['delta_cum_inf_pct'], dtype=float)
    delta_adm = np.asarray(sweep_res['delta_peak_adm'], dtype=float)
    if delta_inf.size == 0 or delta_adm.size == 0:
        raise ValueError("Cannot plot SVIR risk compensation contours for an empty sweep grid.")

    apply_publication_style()
    eps_vals = np.asarray(sweep_res['eps_vals'], dtype=float)
    ratio_vals = np.asarray(sweep_res['ratio_vals'], dtype=float)
    X, Y = np.meshgrid(eps_vals, ratio_vals)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.8), sharey=True)
    _plot_signed_panel(
        fig, ax1, X, Y, delta_inf,
        title=f'{title_prefix}A. Net Infection Shift (Rollout vs. No Vaccine)',
        cbar_label=r'$\Delta$ Cumulative Infections (% Population)',
        zero_label='0% Break-Even'
    )
    _plot_signed_panel(
        fig, ax2, X, Y, delta_adm,
        title=f'{title_prefix}B. Peak Hospital Admissions Shift',
        cbar_label=r'$\Delta$ Peak Admissions [persons/day]',
        zero_label='0/d Break-Even'
    )

    if kS is not None and M_overlay is not None and float(M_overlay) > 0.0 and float(kS) > 0.0:
        kS_f = float(kS)
        M_f = float(M_overlay)
        eps_line = ((kS_f * (1.0 - ratio_vals)) * M_f) / (1.0 + kS_f * M_f)
        for ax in (ax1, ax2):
            ax.plot(
                eps_line, ratio_vals, color='#FACC15', lw=2.4, ls='-',
                label=rf'Analytical $\mathcal{{E}}^*(M={M_f:.2f})$'
            )
            ax.legend(loc='upper right', frameon=True, framealpha=0.92, fontsize=9)

    ax1.set_ylabel(r'Behavioral Disinhibition Ratio ($k_V / k_S$)')
    ax1.set_xlabel(r'Vaccine Transmission Efficacy ($\mathcal{E}$)')
    ax2.set_xlabel(r'Vaccine Transmission Efficacy ($\mathcal{E}$)')
    if float(np.max(eps_vals)) > float(np.min(eps_vals)):
        ax1.set_xlim(float(np.min(eps_vals)), float(np.max(eps_vals)))
        ax2.set_xlim(float(np.min(eps_vals)), float(np.max(eps_vals)))
    if float(np.max(ratio_vals)) > float(np.min(ratio_vals)):
        ax1.set_ylim(float(np.min(ratio_vals)), float(np.max(ratio_vals)))

    fig.tight_layout()
    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        fig.savefig(out_path, dpi=300, bbox_inches='tight')
        plt.close(fig)
    return fig
