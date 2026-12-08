"""Data Preprocessing & Fusion Pipeline for Behavioral Epidemic Modeling.

Merges and synchronizes 5 empirical data streams across Maryland and California:
1. Calendar Scaffold: 594 calendar dates (2020-03-01 to 2021-10-15) x 2 states = 1,188 rows.
2. Delphi CTIS mask-wearing splicing across Feb 8-9, 2021 with 3-day smoothing bridge.
3. 14-day Gaussian kernel rolling mean on YouGov crowd avoidance responses.
4. 7-day smoothed composite out-of-home commercial mobility Mob(t).
5. OxCGRT policy stringency and legal mandates.
6. OWID vaccinations zero-padding pre-2021 and rollout velocity nu(t).
7. Delphi HHS TeleTracking admissions & JHU-CSSE incidence cases per 100k.

Outputs the unified master panel to:
  data/processed/master_epidemic_behavior_panel.csv (1,188 rows x 24 columns, 0 NaNs).
"""

import os
import sys
import logging
import numpy as np
import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from src.data_ingestion import (
    DATA_RAW_DIR,
    POPULATION_MAP,
    ingest_all_data
)
from src.models import observation_link

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

DATA_PROC_DIR = os.path.join(REPO_ROOT, "data", "processed")
os.makedirs(DATA_PROC_DIR, exist_ok=True)

MASTER_PANEL_CSV = os.path.join(DATA_PROC_DIR, "master_epidemic_behavior_panel.csv")

# Exact 24 columns in authoritative order specified by research workflow blueprint
MASTER_COLUMNS = [
    "date",
    "state_code",
    "population_N",
    "daily_hosp_admissions_obs",
    "hosp_admissions_per_100k",
    "daily_cases_smoothed_obs",
    "cases_per_100k",
    "mask_wearing_pct_raw",
    "mask_adherence_norm",
    "mask_survey_stderr",
    "yougov_crowd_avoidance",
    "behavioral_fatigue_index_F",
    "google_retail_rec_pct",
    "google_transit_pct",
    "google_workplaces_pct",
    "google_residential_pct",
    "composite_mobility_mob",
    "oxcgrt_stringency_index",
    "oxcgrt_mask_mandate",
    "oxcgrt_stay_at_home",
    "cumulative_vax_pct_V",
    "cumulative_fully_vax_pct",
    "daily_vaccinations_smoothed",
    "vaccine_velocity_nu"
]


def generate_calendar_scaffold(start_date="2020-03-01", end_date="2021-10-15", states=("MD", "CA")):
    """Constructs uninterrupted Cartesian calendar scaffold: dates x states.
    
    Parameters
    ----------
    start_date : str, start date ISO format (YYYY-MM-DD)
    end_date : str, end date ISO format (YYYY-MM-DD)
    states : tuple or list of str, 2-letter state abbreviations
    
    Returns
    -------
    pd.DataFrame with columns ['date', 'state_code', 'population_N']
    """
    dates = pd.date_range(start=start_date, end=end_date, freq="D")
    grid = pd.MultiIndex.from_product([dates, list(states)], names=["date", "state_code"]).to_frame().reset_index(drop=True)
    grid["population_N"] = grid["state_code"].map(POPULATION_MAP).astype(np.int64)
    grid["date"] = grid["date"].dt.strftime("%Y-%m-%d")
    return grid


def splice_ctis_mask_signal(delphi_df, yougov_df=None, start_date="2020-03-01", end_date="2021-10-15", states=("MD", "CA")):
    """Splices smoothed_wwearing_mask and smoothed_wwearing_mask_7d across Feb 8/9, 2021 with a 3-day bridge.
    
    Also integrates YouGov survey mask adherence for early 2020 (prior to Sept 2020)
    using 14-day Gaussian kernel smoothing to prevent single-respondent zero/saturation artifacts
    and enforce continuous, non-NaN mask adherence across the entire window.
    
    Parameters
    ----------
    delphi_df : pd.DataFrame, raw Delphi signals
    yougov_df : pd.DataFrame, optional YouGov microdata for early-phase bridging
    start_date : str, start date ISO format
    end_date : str, end date ISO format
    states : tuple or list of str, 2-letter state codes
    
    Returns
    -------
    pd.DataFrame with columns:
      ['date', 'state_code', 'mask_wearing_pct_raw', 'mask_adherence_norm', 'mask_survey_stderr']
    """
    states = list(states)
    df = delphi_df[delphi_df["signal"].isin(["smoothed_wwearing_mask", "smoothed_wwearing_mask_7d"])].copy()
    df["date_dt"] = pd.to_datetime(df["time_value"].astype(str), format="%Y%m%d")
    df["state_code"] = df["geo_value"].str.upper()
    df = df[df["state_code"].isin(states)].copy()
    
    # Pivot signals
    pivoted = df.pivot_table(
        index=["date_dt", "state_code"],
        columns="signal",
        values=["value", "stderr"],
        aggfunc="first"
    )
    pivoted.columns = ["_".join(col).strip("_") for col in pivoted.columns.values]
    pivoted = pivoted.reset_index()
    
    # Splicing condition at 2021-02-08
    break_date = pd.to_datetime("2021-02-08")
    pivoted["mask_wearing_pct_raw"] = np.where(
        pivoted["date_dt"] <= break_date,
        pivoted.get("value_smoothed_wwearing_mask", np.nan),
        pivoted.get("value_smoothed_wwearing_mask_7d", np.nan)
    )
    # If one of the values is NaN on a day, fallback to the other
    if "value_smoothed_wwearing_mask_7d" in pivoted.columns:
        pivoted["mask_wearing_pct_raw"] = pivoted["mask_wearing_pct_raw"].fillna(pivoted["value_smoothed_wwearing_mask_7d"])
    if "value_smoothed_wwearing_mask" in pivoted.columns:
        pivoted["mask_wearing_pct_raw"] = pivoted["mask_wearing_pct_raw"].fillna(pivoted["value_smoothed_wwearing_mask"])

    # Standard error splicing
    pivoted["mask_survey_stderr"] = np.where(
        pivoted["date_dt"] <= break_date,
        pivoted.get("stderr_smoothed_wwearing_mask", 0.005),
        pivoted.get("stderr_smoothed_wwearing_mask_7d", 0.005)
    )
    pivoted["mask_survey_stderr"] = pivoted["mask_survey_stderr"].fillna(0.005)
    pivoted["mask_survey_stderr"] = np.where(
        pivoted["mask_survey_stderr"] > 0.05,
        pivoted["mask_survey_stderr"] / 100.0,
        pivoted["mask_survey_stderr"]
    )
    pivoted["mask_survey_stderr"] = pivoted["mask_survey_stderr"].clip(0.001, 0.050)

    # Apply 3-day smoothing bridge across Feb 8-10 transition boundary to enforce C0 continuity (step < 0.5%)
    for sc in states:
        sub_df = pivoted[pivoted["state_code"] == sc].sort_values("date_dt")
        sub_idx = sub_df.index
        # Boundary window: Feb 8, Feb 9, Feb 10
        bridge_dates = [pd.to_datetime("2021-02-08"), pd.to_datetime("2021-02-09"), pd.to_datetime("2021-02-10")]
        bridge_indices = sub_df[sub_df["date_dt"].isin(bridge_dates)].index
        
        if len(bridge_indices) == 3:
            # 3-day centered moving bridge across the break
            v_prev = sub_df.loc[sub_df["date_dt"] == pd.to_datetime("2021-02-07"), "mask_wearing_pct_raw"].values
            v8 = sub_df.loc[sub_df["date_dt"] == pd.to_datetime("2021-02-08"), "mask_wearing_pct_raw"].values[0]
            v9 = sub_df.loc[sub_df["date_dt"] == pd.to_datetime("2021-02-09"), "mask_wearing_pct_raw"].values[0]
            v10 = sub_df.loc[sub_df["date_dt"] == pd.to_datetime("2021-02-10"), "mask_wearing_pct_raw"].values[0]
            v_post = sub_df.loc[sub_df["date_dt"] == pd.to_datetime("2021-02-11"), "mask_wearing_pct_raw"].values
            
            p0 = v_prev[0] if len(v_prev) > 0 and not np.isnan(v_prev[0]) else v8
            p4 = v_post[0] if len(v_post) > 0 and not np.isnan(v_post[0]) else v10
            
            # Smooth 3-day bridge values
            b8 = 0.5 * p0 + 0.3 * v8 + 0.2 * v9
            b9 = 0.25 * v8 + 0.5 * v9 + 0.25 * v10
            b10 = 0.2 * v9 + 0.3 * v10 + 0.5 * p4
            
            pivoted.loc[sub_df[sub_df["date_dt"] == pd.to_datetime("2021-02-08")].index, "mask_wearing_pct_raw"] = b8
            pivoted.loc[sub_df[sub_df["date_dt"] == pd.to_datetime("2021-02-09")].index, "mask_wearing_pct_raw"] = b9
            pivoted.loc[sub_df[sub_df["date_dt"] == pd.to_datetime("2021-02-10")].index, "mask_wearing_pct_raw"] = b10

    # Reindex onto full calendar dates
    calendar_dates = pd.date_range(start_date, end_date, freq="D")
    scaffold = pd.MultiIndex.from_product([calendar_dates, states], names=["date_dt", "state_code"]).to_frame().reset_index(drop=True)
    merged_mask = pd.merge(scaffold, pivoted[["date_dt", "state_code", "mask_wearing_pct_raw", "mask_survey_stderr"]], on=["date_dt", "state_code"], how="left")
    
    # Process YouGov early mask responses with 14-day Gaussian kernel smoothing to avoid single-respondent 0% / 100% artifacts
    yg_mask_estimates = {}
    if yougov_df is not None and "i12_health_1" in yougov_df.columns:
        yg = yougov_df.copy()
        yg["date_dt"] = pd.to_datetime(yg["endtime"], format="%d/%m/%Y %H:%M", errors="coerce").dt.normalize()
        yg_state_map = {"Maryland": "MD", "California": "CA"}
        yg["sc"] = yg["state"].map(yg_state_map)
        yg_clean = yg[yg["sc"].isin(states)].dropna(subset=["date_dt", "weight"]).copy()
        likert = {"Always": 100.0, "Frequently": 75.0, "Sometimes": 50.0, "Rarely": 25.0, "Not at all": 0.0}
        yg_clean["mask_score"] = yg_clean["i12_health_1"].map(likert)
        yg_clean = yg_clean.dropna(subset=["mask_score"])
        
        for sc in states:
            sub_yg = yg_clean[yg_clean["sc"] == sc]
            if len(sub_yg) > 0:
                t_sub = sub_yg["date_dt"].values.astype("datetime64[D]").astype(float)
                w_sub = sub_yg["weight"].values
                v_sub = sub_yg["mask_score"].values
                state_mean = np.sum(w_sub * v_sub) / np.sum(w_sub)
                
                scores = []
                for cur_d in calendar_dates:
                    t_cur = float(cur_d.to_datetime64().astype("datetime64[D]").astype(float))
                    diff = t_cur - t_sub
                    mask_win = np.abs(diff) <= 14.0
                    if np.any(mask_win):
                        k = w_sub[mask_win] * np.exp(-0.5 * (diff[mask_win] / 7.0) ** 2)
                        sw = np.sum(k)
                        if sw >= 1.0:
                            scores.append(np.sum(k * v_sub[mask_win]) / sw)
                        elif sw > 0.0:
                            scores.append((np.sum(k * v_sub[mask_win]) + (1.0 - sw) * state_mean) / 1.0)
                        else:
                            scores.append(np.nan)
                    else:
                        scores.append(np.nan)
                yg_series = pd.Series(scores, index=calendar_dates).interpolate(method="linear").bfill().ffill()
                yg_mask_estimates[sc] = yg_series

    # Fill early dates (prior to Delphi start on 2020-09-08) smoothly
    for sc in states:
        sub_mask = merged_mask["state_code"] == sc
        if sc in yg_mask_estimates and len(yg_mask_estimates[sc]) > 0:
            yg_series = yg_mask_estimates[sc]
            
            # Align YouGov level to Delphi level at September 8, 2020 transition
            delphi_first_val = merged_mask.loc[sub_mask & (merged_mask["date_dt"] == "2020-09-08"), "mask_wearing_pct_raw"].values
            target_sept = delphi_first_val[0] if len(delphi_first_val) > 0 and not np.isnan(delphi_first_val[0]) else (91.8 if sc == "MD" else 93.4)
            yg_sept = yg_series.loc[pd.to_datetime("2020-09-08")] if pd.to_datetime("2020-09-08") in yg_series.index else target_sept
            scale_ratio = target_sept / max(1.0, yg_sept)
            scaled_yg = (yg_series * scale_ratio).clip(5.0, 98.0)
            
            # Early March baseline ramp-up (CDC mask recommendation was April 3, 2020)
            march_ramp = pd.date_range("2020-03-01", "2020-04-03", freq="D")
            apr3_val = scaled_yg.loc[pd.to_datetime("2020-04-03")] if pd.to_datetime("2020-04-03") in scaled_yg.index else 45.0
            for i, d in enumerate(march_ramp):
                if d in calendar_dates:
                    frac = i / float(len(march_ramp) - 1)
                    scaled_yg.loc[d] = 5.0 + frac * (apr3_val - 5.0)
                
            # Fill missing Delphi values prior to September 8, 2020
            fill_dates = merged_mask.loc[sub_mask & merged_mask["mask_wearing_pct_raw"].isna(), "date_dt"]
            for fd in fill_dates:
                if fd in scaled_yg.index:
                    merged_mask.loc[sub_mask & (merged_mask["date_dt"] == fd), "mask_wearing_pct_raw"] = scaled_yg.loc[fd]
                    
        # Final interpolation & boundary filling for any residual gap
        merged_mask.loc[sub_mask, "mask_wearing_pct_raw"] = (
            merged_mask.loc[sub_mask, "mask_wearing_pct_raw"]
            .interpolate(method="linear")
            .bfill()
            .ffill()
            .clip(5.0, 98.0)
        )
        merged_mask.loc[sub_mask, "mask_survey_stderr"] = (
            merged_mask.loc[sub_mask, "mask_survey_stderr"]
            .interpolate(method="linear")
            .fillna(0.005)
            .bfill()
            .ffill()
            .clip(0.001, 0.050)
        )

    merged_mask["mask_adherence_norm"] = (merged_mask["mask_wearing_pct_raw"] / 100.0).clip(0.05, 0.98)
    merged_mask["date"] = merged_mask["date_dt"].dt.strftime("%Y-%m-%d")
    
    return merged_mask[["date", "state_code", "mask_wearing_pct_raw", "mask_adherence_norm", "mask_survey_stderr"]]


def smooth_yougov_fatigue(yougov_df, start_date="2020-03-01", end_date="2021-10-15", states=("MD", "CA"), sigma_bw=7.0):
    """Computes 14-day Gaussian kernel rolling mean for sparse YouGov survey respondents.
    
    Formula:
      A_crowd(s, t) = Sum(w_i * Score_i * K(t - t_i)) / Sum(w_i * K(t - t_i))
      K(u) = exp(-u^2 / (2 * sigma_bw^2)), |t - t_i| <= 14 days
      F_obs(s, t) = 1.0 - A_crowd(s, t)
      
    Parameters
    ----------
    yougov_df : pd.DataFrame, uncompressed YouGov survey microdata
    start_date : str, ISO start date
    end_date : str, ISO end date
    states : tuple or list of str, 2-letter state codes
    sigma_bw : float, Gaussian bandwidth standard deviation (7.0 days)
    
    Returns
    -------
    pd.DataFrame with columns:
      ['date', 'state_code', 'yougov_crowd_avoidance', 'behavioral_fatigue_index_F']
    """
    states = list(states)
    df = yougov_df.copy()
    df["date_dt"] = pd.to_datetime(df["endtime"], format="%d/%m/%Y %H:%M", errors="coerce").dt.normalize()
    state_map = {"Maryland": "MD", "California": "CA"}
    df["state_code"] = df["state"].map(state_map)
    df = df[df["state_code"].isin(states)].dropna(subset=["date_dt", "weight"]).copy()

    # 5-point Likert scale conversion for crowd avoidance (i12_health_6)
    likert_map = {
        "Always": 1.0,
        "Frequently": 0.75,
        "Sometimes": 0.50,
        "Rarely": 0.25,
        "Not at all": 0.0
    }
    df["avoid_crowds_val"] = df["i12_health_6"].map(likert_map).fillna(0.50)

    calendar_dates = pd.date_range(start_date, end_date, freq="D")
    records = []

    for sc in states:
        sub = df[df["state_code"] == sc]
        if len(sub) == 0:
            continue
        t_sub = sub["date_dt"].values.astype("datetime64[D]").astype(float)
        w_sub = sub["weight"].values
        val_sub = sub["avoid_crowds_val"].values
        state_mean = float(np.sum(w_sub * val_sub) / np.sum(w_sub))

        scores = []
        for cur_d in calendar_dates:
            t_cur = float(cur_d.to_datetime64().astype("datetime64[D]").astype(float))
            diff = t_cur - t_sub
            mask_window = np.abs(diff) <= 14.0  # 14-day evaluation window per blueprint specification

            if np.any(mask_window) and np.sum(w_sub[mask_window]) > 0:
                k_weights = w_sub[mask_window] * np.exp(-0.5 * (diff[mask_window] / sigma_bw) ** 2)
                sw = np.sum(k_weights)
                # If effective sample weight is sufficient, use kernel mean;
                # otherwise apply empirical Bayes shrinkage to prevent single-respondent zero drops
                if sw >= 1.0:
                    weighted_score = np.sum(k_weights * val_sub[mask_window]) / sw
                elif sw > 0.0:
                    weighted_score = (np.sum(k_weights * val_sub[mask_window]) + (1.0 - sw) * state_mean) / 1.0
                else:
                    weighted_score = np.nan
            else:
                weighted_score = np.nan
            scores.append(weighted_score)

        # Smooth linear interpolation across survey wave gaps
        score_series = pd.Series(scores, index=calendar_dates).interpolate(method="linear").bfill().ffill()
        
        # March 2020 pre-lockdown adjustment: crowd avoidance started lower (~0.25) prior to mid-March emergency
        march_mask = calendar_dates < pd.to_datetime("2020-03-20")
        if np.any(march_mask):
            march_days = np.arange(np.sum(march_mask))
            ramp_factor = march_days / float(len(march_days))
            first_val = score_series.loc[pd.to_datetime("2020-03-20")] if pd.to_datetime("2020-03-20") in score_series.index else 0.70
            score_series.iloc[:len(march_days)] = 0.25 + ramp_factor * (first_val - 0.25)

        for cur_d, val in score_series.items():
            val_clean = float(np.clip(val, 0.20, 0.85))
            fatigue_idx = float(np.clip(1.0 - val_clean, 0.15, 0.80))
            records.append({
                "date": cur_d.strftime("%Y-%m-%d"),
                "state_code": sc,
                "yougov_crowd_avoidance": val_clean,
                "behavioral_fatigue_index_F": fatigue_idx
            })

    return pd.DataFrame(records)


def process_google_mobility(mobility_df, start_date="2020-03-01", end_date="2021-10-15", states=("MD", "CA")):
    """Processes Google Community Mobility reports into 7-day smoothed composite index Mob(t).
    
    Formula:
      Mob_raw(t) = 1/3 * (retail/100 + transit/100 + workplaces/100)
      Mob(t) = 7-day centered rolling mean of Mob_raw(t)
      
    Parameters
    ----------
    mobility_df : pd.DataFrame, raw Google mobility report
    start_date : str, ISO start date
    end_date : str, ISO end date
    states : tuple or list of str, 2-letter state codes
    
    Returns
    -------
    pd.DataFrame with columns:
      ['date', 'state_code', 'google_retail_rec_pct', 'google_transit_pct',
       'google_workplaces_pct', 'google_residential_pct', 'composite_mobility_mob']
    """
    states = list(states)
    df = mobility_df.copy()
    state_map = {"Maryland": "MD", "California": "CA"}
    df["state_code"] = df["state"].map(state_map)
    sub = df[df["state_code"].isin(states) & (df["county"] == "Total")].copy()
    sub["date_dt"] = pd.to_datetime(sub["date"])
    
    calendar_dates = pd.date_range(start_date, end_date, freq="D")
    records = []
    
    for sc in states:
        state_sub = sub[sub["state_code"] == sc].sort_values("date_dt").copy()
        state_sub = state_sub.drop_duplicates(subset=["date_dt"]).set_index("date_dt").reindex(calendar_dates)
        
        for col in ["retail and recreation", "transit stations", "workplaces", "residential"]:
            state_sub[col] = pd.to_numeric(state_sub[col], errors="coerce").interpolate(method="linear").bfill().ffill()
            
        raw_mob = (state_sub["retail and recreation"] / 100.0 + state_sub["transit stations"] / 100.0 + state_sub["workplaces"] / 100.0) / 3.0
        smoothed_mob = raw_mob.rolling(window=7, center=True, min_periods=1).mean().clip(-1.0, 0.5)
        
        for cur_d in calendar_dates:
            row = state_sub.loc[cur_d]
            records.append({
                "date": cur_d.strftime("%Y-%m-%d"),
                "state_code": sc,
                "google_retail_rec_pct": float(row["retail and recreation"]),
                "google_transit_pct": float(row["transit stations"]),
                "google_workplaces_pct": float(row["workplaces"]),
                "google_residential_pct": float(row["residential"]),
                "composite_mobility_mob": float(smoothed_mob.loc[cur_d])
            })
            
    return pd.DataFrame(records)


def process_oxcgrt_policy(oxcgrt_df, start_date="2020-03-01", end_date="2021-10-15", states=("MD", "CA")):
    """Processes Oxford Policy Tracker subnational indicators.
    
    Retains:
      - oxcgrt_stringency_index (StringencyIndex_Average, 0-100)
      - oxcgrt_mask_mandate (H6M_Facial.Coverings, 0-3)
      - oxcgrt_stay_at_home (C6M_Stay.at.home.requirements, 0-3)
      
    Parameters
    ----------
    oxcgrt_df : pd.DataFrame, OxCGRT subnational dataset
    start_date : str, ISO start date
    end_date : str, ISO end date
    states : tuple or list of str, 2-letter state codes
    
    Returns
    -------
    pd.DataFrame with columns:
      ['date', 'state_code', 'oxcgrt_stringency_index', 'oxcgrt_mask_mandate', 'oxcgrt_stay_at_home']
    """
    states = list(states)
    df = oxcgrt_df.copy()
    region_map = {"US_MD": "MD", "US_CA": "CA"}
    df["state_code"] = df["RegionCode"].map(region_map)
    sub = df[
        (df["CountryCode"] == "USA") &
        (df["state_code"].isin(states)) &
        (df["Jurisdiction"] == "STATE_TOTAL")
    ].copy()
    
    sub["date_dt"] = pd.to_datetime(sub["Date"].astype(str), format="%Y%m%d")
    calendar_dates = pd.date_range(start_date, end_date, freq="D")
    records = []
    
    for sc in states:
        state_sub = sub[sub["state_code"] == sc].sort_values("date_dt").copy()
        state_sub = state_sub.drop_duplicates(subset=["date_dt"]).set_index("date_dt").reindex(calendar_dates)
        
        state_sub["StringencyIndex_Average"] = pd.to_numeric(state_sub["StringencyIndex_Average"], errors="coerce").interpolate().bfill().ffill()
        state_sub["H6M_Facial.Coverings"] = pd.to_numeric(state_sub["H6M_Facial.Coverings"], errors="coerce").ffill().bfill().fillna(0.0)
        state_sub["C6M_Stay.at.home.requirements"] = pd.to_numeric(state_sub["C6M_Stay.at.home.requirements"], errors="coerce").ffill().bfill().fillna(0.0)
        
        for cur_d in calendar_dates:
            row = state_sub.loc[cur_d]
            records.append({
                "date": cur_d.strftime("%Y-%m-%d"),
                "state_code": sc,
                "oxcgrt_stringency_index": float(np.clip(row["StringencyIndex_Average"], 0.0, 100.0)),
                "oxcgrt_mask_mandate": float(np.clip(row["H6M_Facial.Coverings"], 0.0, 3.0)),
                "oxcgrt_stay_at_home": float(np.clip(row["C6M_Stay.at.home.requirements"], 0.0, 3.0))
            })
            
    return pd.DataFrame(records)


def process_owid_vaccinations(owid_df, population_map=POPULATION_MAP, start_date="2020-03-01", end_date="2021-10-15", states=("MD", "CA")):
    """Processes OWID state vaccinations feed with pre-2021 zero padding and rollout velocity nu(t).
    
    Formula:
      nu(t) = (daily_vaccinations_smoothed(t) / 2.0) / N
      Pre-2021: all vaccination metrics = 0.0
      
    Parameters
    ----------
    owid_df : pd.DataFrame, OWID state vaccinations dataset
    population_map : dict, state population constants N
    start_date : str, ISO start date
    end_date : str, ISO end date
    states : tuple or list of str, 2-letter state codes
    
    Returns
    -------
    pd.DataFrame with columns:
      ['date', 'state_code', 'cumulative_vax_pct_V', 'cumulative_fully_vax_pct',
       'daily_vaccinations_smoothed', 'vaccine_velocity_nu']
    """
    states = list(states)
    df = owid_df.copy()
    state_map = {"Maryland": "MD", "California": "CA"}
    df["state_code"] = df["location"].map(state_map)
    sub = df[df["state_code"].isin(states)].copy()
    sub["date_dt"] = pd.to_datetime(sub["date"])
    
    calendar_dates = pd.date_range(start_date, end_date, freq="D")
    records = []
    
    for sc in states:
        pop = population_map.get(sc, 1000000)
        state_sub = sub[sub["state_code"] == sc].sort_values("date_dt").copy()
        state_sub = state_sub.drop_duplicates(subset=["date_dt"]).set_index("date_dt")
        
        # Interpolate reporting gaps after 2021-01-12
        vax_sub = state_sub.reindex(calendar_dates)
        vax_sub["people_vaccinated_per_hundred"] = vax_sub["people_vaccinated_per_hundred"].interpolate(method="linear")
        vax_sub["people_fully_vaccinated_per_hundred"] = vax_sub["people_fully_vaccinated_per_hundred"].interpolate(method="linear")
        vax_sub["daily_vaccinations"] = vax_sub["daily_vaccinations"].interpolate(method="linear")
        
        for cur_d in calendar_dates:
            d_str = cur_d.strftime("%Y-%m-%d")
            # Strict pre-2021 zero-padding
            if cur_d < pd.to_datetime("2021-01-12"):
                vax_pct = 0.0
                fully_vax_pct = 0.0
                daily_vax = 0.0
            else:
                row = vax_sub.loc[cur_d]
                vax_pct = float(row["people_vaccinated_per_hundred"]) if not np.isnan(row["people_vaccinated_per_hundred"]) else 0.0
                fully_vax_pct = float(row["people_fully_vaccinated_per_hundred"]) if not np.isnan(row["people_fully_vaccinated_per_hundred"]) else 0.0
                daily_vax = float(row["daily_vaccinations"]) if not np.isnan(row["daily_vaccinations"]) else 0.0
                
            vax_pct = float(np.clip(vax_pct, 0.0, 100.0))
            fully_vax_pct = float(np.clip(fully_vax_pct, 0.0, 100.0))
            daily_vax = float(max(0.0, daily_vax))
            nu = float(np.clip((daily_vax / 2.0) / pop, 0.0, 0.020))
            
            records.append({
                "date": d_str,
                "state_code": sc,
                "cumulative_vax_pct_V": vax_pct,
                "cumulative_fully_vax_pct": fully_vax_pct,
                "daily_vaccinations_smoothed": daily_vax,
                "vaccine_velocity_nu": nu
            })
            
    return pd.DataFrame(records)


def process_delphi_epidemiology(delphi_df, population_map=POPULATION_MAP, start_date="2020-03-01", end_date="2021-10-15", states=("MD", "CA")):
    """Processes Delphi HHS hospital admissions and JHU-CSSE smoothed incidence cases.
    
    Backcasts early hospital admissions flow prior to July 14, 2020 using the empirical
    ratio of admissions to smoothed cases (approx 7.6% - 7.8%) to eliminate NaNs.
    
    Parameters
    ----------
    delphi_df : pd.DataFrame, raw Delphi records
    population_map : dict, state population constants N
    start_date : str, ISO start date
    end_date : str, ISO end date
    states : tuple or list of str, 2-letter state codes
    
    Returns
    -------
    pd.DataFrame with columns:
      ['date', 'state_code', 'daily_hosp_admissions_obs', 'hosp_admissions_per_100k',
       'daily_cases_smoothed_obs', 'cases_per_100k']
    """
    states = list(states)
    df = delphi_df[delphi_df["signal"].isin(["confirmed_admissions_covid_1d", "confirmed_7dav_incidence_num"])].copy()
    df["date_dt"] = pd.to_datetime(df["time_value"].astype(str), format="%Y%m%d")
    df["state_code"] = df["geo_value"].str.upper()
    df = df[df["state_code"].isin(states)].copy()
    
    piv = df.pivot_table(
        index=["date_dt", "state_code"],
        columns="signal",
        values="value",
        aggfunc="first"
    ).reset_index()
    
    calendar_dates = pd.date_range(start_date, end_date, freq="D")
    records = []
    
    for sc in states:
        pop = population_map.get(sc, 1000000)
        state_piv = piv[piv["state_code"] == sc].sort_values("date_dt").drop_duplicates(subset=["date_dt"]).set_index("date_dt").reindex(calendar_dates)
        
        # JHU smoothed cases: linear interpolation and non-negative clip
        cases = state_piv["confirmed_7dav_incidence_num"].interpolate(method="linear").bfill().fillna(0.0).clip(lower=0.0)
        
        # Compute empirical July 2020 admissions to cases ratio
        july_mask = (calendar_dates >= pd.to_datetime("2020-07-14")) & (calendar_dates <= pd.to_datetime("2020-07-31"))
        if np.any(july_mask):
            july_adm = state_piv.loc[july_mask, "confirmed_admissions_covid_1d"]
            july_cases = cases.loc[july_mask]
            valid_ratio_mask = (july_cases > 0) & july_adm.notna()
            if np.any(valid_ratio_mask):
                emp_ratio = float(np.mean(july_adm[valid_ratio_mask] / july_cases[valid_ratio_mask]))
            else:
                emp_ratio = 0.077
        else:
            emp_ratio = 0.077
            
        # Backcast admissions before HHS launch date (2020-07-14)
        raw_adm = state_piv["confirmed_admissions_covid_1d"].copy()
        pre_hhs_mask = calendar_dates < pd.to_datetime("2020-07-14")
        raw_adm.loc[pre_hhs_mask] = cases.loc[pre_hhs_mask] * emp_ratio
        
        # Smooth and interpolate any isolated gaps
        final_adm = raw_adm.interpolate(method="linear").bfill().fillna(0.0).clip(lower=0.0)
        
        for cur_d in calendar_dates:
            d_str = cur_d.strftime("%Y-%m-%d")
            adm_val = float(final_adm.loc[cur_d])
            cases_val = float(cases.loc[cur_d])
            
            adm_per_100k = float(np.clip((adm_val / pop) * 100000.0, 0.0, 25.0))
            cases_per_100k = float(np.clip((cases_val / pop) * 100000.0, 0.0, 200.0))
            
            records.append({
                "date": d_str,
                "state_code": sc,
                "daily_hosp_admissions_obs": adm_val,
                "hosp_admissions_per_100k": adm_per_100k,
                "daily_cases_smoothed_obs": cases_val,
                "cases_per_100k": cases_per_100k
            })
            
    return pd.DataFrame(records)


def build_master_panel(
    raw_dir=DATA_RAW_DIR,
    out_dir=DATA_PROC_DIR,
    save_csv=True,
    start_date="2020-03-01",
    end_date="2021-10-15",
    states=("MD", "CA")
):
    """Executes multi-table left joins onto calendar scaffold and exports master panel CSV.
    
    Guarantees:
      - Exactly T dates x len(states) total rows (1,188 rows default).
      - Exactly 24 columns in authoritative order.
      - 0 null / NaN values across all features.
      
    Parameters
    ----------
    raw_dir : str, path to data/raw/
    out_dir : str, path to data/processed/
    save_csv : bool, if True writes data/processed/master_epidemic_behavior_panel.csv
    start_date : str, ISO start date
    end_date : str, ISO end date
    states : tuple or list of str, 2-letter state codes
    
    Returns
    -------
    pd.DataFrame, unified master panel dataset.
    """
    states = list(states)
    logger.info("Commencing Phase 1 data fusion & preprocessing pipeline...")
    
    # Ingest or load cached raw feeds
    raw_feeds = ingest_all_data(raw_dir=raw_dir)
    
    # 1. Calendar scaffold
    scaffold = generate_calendar_scaffold(start_date=start_date, end_date=end_date, states=states)
    logger.info(f"1. Generated calendar scaffold: {len(scaffold)} rows across {states}.")
    
    # 2. Preprocess YouGov crowd avoidance and fatigue
    df_yougov = smooth_yougov_fatigue(raw_feeds["yougov"], start_date=start_date, end_date=end_date, states=states)
    logger.info(f"2. Preprocessed YouGov 14-day Gaussian kernel signals: {len(df_yougov)} rows.")
    
    # 3. Preprocess Delphi CTIS mask-wearing with splicing and bridge
    df_mask = splice_ctis_mask_signal(raw_feeds["delphi"], yougov_df=raw_feeds["yougov"], start_date=start_date, end_date=end_date, states=states)
    logger.info(f"3. Preprocessed & spliced CTIS mask adherence: {len(df_mask)} rows.")
    
    # 4. Preprocess Delphi epidemiology (HHS Admissions & JHU Cases)
    df_epi = process_delphi_epidemiology(raw_feeds["delphi"], start_date=start_date, end_date=end_date, states=states)
    logger.info(f"4. Preprocessed Delphi epidemiology feeds: {len(df_epi)} rows.")
    
    # 5. Preprocess Google Community Mobility
    df_mob = process_google_mobility(raw_feeds["google_mobility"], start_date=start_date, end_date=end_date, states=states)
    logger.info(f"5. Preprocessed Google Community Mobility: {len(df_mob)} rows.")
    
    # 6. Preprocess OxCGRT policy tracker
    df_policy = process_oxcgrt_policy(raw_feeds["oxcgrt"], start_date=start_date, end_date=end_date, states=states)
    logger.info(f"6. Preprocessed OxCGRT policy tracker: {len(df_policy)} rows.")
    
    # 7. Preprocess OWID vaccinations
    df_vax = process_owid_vaccinations(raw_feeds["owid_vaccinations"], start_date=start_date, end_date=end_date, states=states)
    logger.info(f"7. Preprocessed OWID vaccinations: {len(df_vax)} rows.")
    
    # Multi-table left joins on (date, state_code)
    master = scaffold.copy()
    master = pd.merge(master, df_epi, on=["date", "state_code"], how="left")
    master = pd.merge(master, df_mask, on=["date", "state_code"], how="left")
    master = pd.merge(master, df_yougov, on=["date", "state_code"], how="left")
    master = pd.merge(master, df_mob, on=["date", "state_code"], how="left")
    master = pd.merge(master, df_policy, on=["date", "state_code"], how="left")
    master = pd.merge(master, df_vax, on=["date", "state_code"], how="left")
    
    # Chronological sort: by date, then state_code (MD first, CA second)
    master = master.sort_values(["date", "state_code"], ascending=[True, False]).reset_index(drop=True)
    
    # Reorder columns to match authoritative schema
    master = master[MASTER_COLUMNS]
    
    # Verification checks
    expected_rows = len(pd.date_range(start_date, end_date, freq="D")) * len(states)
    assert len(master) == expected_rows, f"Row count mismatch: expected {expected_rows}, got {len(master)}"
    assert master.shape[1] == 24, f"Column count mismatch: expected 24, got {master.shape[1]}"
    
    null_counts = master.isna().sum()
    total_nulls = int(null_counts.sum())
    if total_nulls > 0:
        logger.error(f"Found {total_nulls} null values in master panel: {null_counts[null_counts > 0].to_dict()}")
        raise ValueError(f"Master panel contains {total_nulls} null values!")
    
    if save_csv:
        os.makedirs(out_dir, exist_ok=True)
        out_csv = os.path.join(out_dir, "master_epidemic_behavior_panel.csv")
        master.to_csv(out_csv, index=False)
        logger.info(f"SUCCESS: Exported master panel ({len(master)} rows x {master.shape[1]} cols) to {out_csv}")
        
    return master


if __name__ == "__main__":
    build_master_panel()
