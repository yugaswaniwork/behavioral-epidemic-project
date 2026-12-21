# Master Presentation Script: Technical Workflow Blueprint
**Target Document**: [`report/behavioral_epidemic_technical_workflow_blueprint.pdf`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/report/behavioral_epidemic_technical_workflow_blueprint.pdf)  
**Title on Screen**: *TECHNICAL WORKFLOW BLUEPRINT: BEHAVIORAL EPIDEMIC MODELING*  
**Presenter**: Yugaswani  
**Audience**: Dr. Sergey Lapin, Faculty Committee & Research Collaborators  
**Estimated Time**: 8 to 10 Minutes (~1.5 minutes per page)

---

## 📄 PAGE 1: Architectural Blueprint & Problem Formulation

* **What is on this page**:
  - Header with system metadata: Target States (Maryland & California), Temporal Overlap (594 days, 1,188 rows), Primary Key `(date, state_code)`.
  - Section 1: Executive Architectural Blueprint & The "Billiard Ball Fallacy".
  - Section 2: Core Architectural Assertions & Falsification Criteria (Endogenous Thermostat, Decoupling Principle, Disinhibition Threshold).
* **Visual Anchor to Point To**: The top metadata box establishing the exact spatiotemporal scope, and the three falsification principles at the bottom.

### 🎙️ Spoken Script (Word-for-Word):
> *"Good morning, Dr. Lapin and members of the committee.
> 
> Today, I am walking you through the end-to-end technical execution blueprint for our behavioral epidemic modeling project. The document on your screen is our comprehensive engineering specification.
> 
> If you look at the header block on **Page 1**, you will see the exact scope of this investigation: we are focusing on two contrasting benchmark states—**Maryland**, a compact state of 6.2 million people, and **California**, a large diverse state of nearly 40 million. We have established a synchronized calendar timeline of **594 consecutive days**—from March 1st, 2020 through October 15th, 2021—yielding a combined master dataset of exactly **1,188 observation rows**.
> 
> Why is this project necessary? As Section 1 lays out, standard epidemiological models uniformly failed in 2020 because of the **'Billiard Ball Fallacy'**—they treated human beings as passive particles bouncing randomly in a gas. Those models predicted a single catastrophic surge that would burn through the population until herd immunity was reached. 
> 
> But human societies don't behave like inert gas particles. We behave like an **adaptive behavioral thermostat**: as ICU admissions rise, public fear mounts, prompting people to put on masks and stay home. That fear throttles transmission, arresting the wave early—well before herd immunity. But once cases subside, public vigilance decays, leaving a huge pool of susceptible individuals and triggering recurrent waves.
> 
> At the bottom of Page 1, we define three explicit mathematical hypotheses that this workflow is built to test:
> 1. **The Endogenous Thermostat Hypothesis**: that transmission is governed from the inside-out by ICU pressure holding the effective reproduction number $\mathcal{R}_{\text{eff}} \approx 1.0$.
> 2. **The Decoupling Principle**: that transmission quickly decouples from commercial cell-phone GPS mobility as people adopt personal precautions like masks.
> 3. **The Disinhibition Threshold**: that during vaccine rollout, behavioral relaxation can paradoxically increase hospitalizations unless vaccine efficacy strictly exceeds a critical mathematical threshold, $\mathcal{E}^*(M)$.
> 
> Let's turn to **Page 2** to inspect the five empirical datasets we are ingesting to test these assertions."*

---

## 📄 PAGE 2: Exhaustive Dataset Specifications & Data Dictionary

* **What is on this page**:
  - Section 3: Exhaustive specifications for all 5 data feeds.
  - Detailed tables and schemas for:
    - Feed 1: CMU Delphi CTIS & HHS (15 columns, JSON API parameters).
    - Feed 2: YouGov / Imperial College Behaviour Tracker (`united-states.csv`, 33,940 rows, 424 variables).
    - Feed 3: OxCGRT Policy Tracker (58 columns, subnational state indicators).
    - Feed 4: Google Community Mobility (9 columns, 718 daily records per state).
    - Feed 5: OWID US State Vaccinations (16 columns, rollout velocity $\nu(t)$).
* **Visual Anchor to Point To**: The tables showing the exact columns and raw dimensions of Delphi CTIS and YouGov.

### 🎙️ Spoken Script (Word-for-Word):
> *"Turning to **Page 2**, our workflow grounds every equation in five multi-modal, verified empirical data streams. Rather than making assumptions, we audited the raw data files down to individual rows, columns, and API parameters.
> 
> Let's look at the feeds:
> 
> - **Feed 1 is Carnegie Mellon's Delphi COVIDcast and HHS pipeline**: Ingested via their public JSON REST API. It provides our two primary signals: `confirmed_admissions_covid_1d`—daily acute hospital admissions from HHS—and `smoothed_wwearing_mask`—the daily percentage of adults wearing masks in public. As you can see in the table, each JSON record returns 15 fields, including survey standard error and daily sample size, averaging 2,600 respondents a day in Maryland and over 16,000 in California.
> 
> - **Feed 2 is the Imperial College / YouGov Behaviour Tracker**: This is a longitudinal survey dataset stored as a 48 MB compressed archive containing exactly **33,940 individual respondent rows** across **424 survey variables**. We extract question `i12_health_1` for mask-wearing, `i12_health_6` for crowd avoidance, and respondent weights.
> 
> - **Feeds 3, 4, and 5 cover Policy, Mobility, and Vaccines**: 
>   - Oxford's **OxCGRT** provides 58 columns tracking official policy indices like stay-at-home orders and mask mandates.
>   - **Google Community Mobility** provides 718 daily records per state across retail, transit, and workplace foot-traffic.
>   - And **Our World in Data** provides 16 columns of state-level vaccination numbers, giving us the empirical vaccination rollout rate $\nu(t)$.
> 
> Crucially, our audit identified two major empirical challenges: first, Delphi changed its mask-survey methodology on February 9th, 2021; second, YouGov survey responses in Maryland are clustered on 143 distinct dates, creating missing days if joined naively.
> 
> Let's look at **Page 3** to see the exact engineering pipeline we built to solve these challenges and fuse these streams."*

---

## 📄 PAGE 3: Data Fusion Pipeline & Master Panel Architecture

* **What is on this page**:
  - Section 4: Data Fusion Pipeline & Master Panel Architecture.
  - Section 4.1: Master Panel Complete Data Dictionary (24 Columns organized into 5 signal clusters).
  - Preprocessing Algorithms:
    - CTIS Signal Splicing Formula across Feb 8–9, 2021.
    - 14-day Gaussian Kernel Smoothing on YouGov crowd avoidance.
    - Composite Mobility Calculation.
    - Observation link linking latent perceived risk $M(t)$ to survey percentages.
  - Sample Master Panel Rows Preview.
* **Visual Anchor to Point To**: The 24-Column Data Dictionary table and the Gaussian kernel smoothing equation in the middle callout box.

### 🎙️ Spoken Script (Word-for-Word):
> *"On **Page 3**, we present the data engineering core of the project: the **Data Fusion Pipeline**.
> 
> To prevent data leakage and alignment errors, we don't do ad-hoc merges. As detailed in Section 4, we generate a strict **Cartesian calendar scaffold**: 594 consecutive calendar dates multiplied by 2 states, establishing a base matrix of exactly **1,188 rows**.
> 
> Then, our pipeline applies three rigorous mathematical preprocessing algorithms:
> 
> 1. **Signal Splicing**: Across the February 8th–9th schema change in Delphi, we splice the legacy daily mask signal with the 7-day smoothed signal using a 3-day $C^0$ moving average bridge, guaranteeing a seamless transition without artificial step-jumps.
> 2. **14-day Gaussian Kernel Smoothing**: To solve YouGov's date sparsity in Maryland without losing statistical validity, we apply a Gaussian kernel filter with a 7-day standard deviation, shown in the equation box. This turns periodic survey clusters into a continuous, weighted time series of crowd avoidance, allowing us to compute the empirical **Behavioral Fatigue Index**, $F_{\text{obs}}(t) = 1.0 - A_{\text{crowd}}(t)$.
> 3. **Composite Mobility**: We average retail, transit, and workplace mobility into a single commercial displacement index, $\text{Mob}(t)$.
> 
> The table in the center displays our resulting **24-column Master Panel** (`master_epidemic_behavior_panel.csv`), grouped into five clean signal clusters:
> - Primary Keys and Population constants.
> - Epidemiological observations (admissions, incidence, vaccination coverage).
> - Observed behavioral signals (mask adherence and fatigue index).
> - Exogenous mobility predictors.
> - Legal policy controls.
> 
> At the bottom, you can see the actual first rows of the master panel for Maryland and California.
> 
> Now that our data foundation is airtight, let's examine the differential equations on **Page 4**."*

---

## 📄 PAGE 4: Vectorized Mathematical Systems & Dimensional Integrity

* **What is on this page**:
  - Section 5: Vectorized Mathematical Systems & Dimensional Integrity.
  - Model 1: Baseline SEIR (Kermack-McKendrick) and proof of why multi-wave dynamics are impossible.
  - Model 2: Endogenous Severity-Memory SEIR-H Model with dimensional correction (admissions inflow $\rho\gamma I$ vs hospital stock $H$) and non-linear survey observation link $g(M)$.
  - Model 3: Exogenous Mobility-Forced SEIR benchmark.
  - Model 4: Behavioral Fatigue SEIR-F/SIRS-F (transient rebound vs true supercritical Hopf bifurcation).
  - Model 5: SVIR Risk Compensation and analytical proof of critical vaccine safety threshold $\mathcal{E}^*(M)$.
  - Mathematical Parameter Dictionary Table (units, baseline values, search ranges, empirical links).
* **Visual Anchor to Point To**: The SEIR-H equations in Section 5.2 and the Parameter Dictionary table at the bottom.

### 🎙️ Spoken Script (Word-for-Word):
> *"Page 4 contains the core applied mathematics of our investigation.
> 
> In our initial audit, we uncovered a critical physical mistake in previous modeling attempts: researchers frequently equated currently occupied hospital beds—which is a static *stock* of hundreds of patients—directly with daily new hospital admissions—which is a daily *inflow* of dozens of patients. That introduced a ten-fold dimensional mismatch that corrupted parameter estimation.
> 
> We resolved this rigorously in **Model 2 (Endogenous SEIR-H)**:
> - As you can see in the equations, acute hospital admissions flow is explicitly derived as $\text{Adm}_{\text{sim}}(t) = \rho \gamma I(t)$.
> - This admissions flow drives our perceived risk equation: $dM/dt = \eta (\text{Adm}/A_{\text{ref}} - M)$, normalized by a reference hospital threshold $A_{\text{ref}} = 10^{-3} N$ (or 100 admissions per 100,000 population). This guarantees that perceived risk $M(t)$ remains a dimensionless variable bounded cleanly between 0 and 2.
> - Transmission is then endogenously throttled: $\beta(M) = \beta_0 / (1 + k M)$.
> - And to bridge latent psychological risk $M(t)$ to real survey percentages, we formulated an explicit non-linear observation link: $g(M) = 0.20 + 0.75 \cdot \frac{M}{M + 0.50}$, ensuring the loss function is properly scaled.
> 
> In **Model 4**, we introduce behavioral fatigue: $dF/dt = \mu M - \theta F$. As fatigue accumulates, it discounts perceived risk by $e^{-\lambda F}$. In a closed system, this explains why rebound waves occur while $S > N/\mathcal{R}_0$. With waning immunity in SIRS-F, we prove it triggers an authentic **supercritical Hopf bifurcation**, creating sustained limit cycles.
> 
> In **Model 5**, we analyze vaccine risk compensation ($k_V < k_S$). We analytically derive the exact safety threshold:
> $$\mathcal{E}^*(M) = \frac{(k_S - k_V)M}{1 + k_S M}$$
> If vaccine efficacy falls below $\mathcal{E}^*$, vaccinated individuals taking bigger risks will cause cumulative hospitalizations to paradoxically increase.
> 
> The table at the bottom provides our complete parameter dictionary, search bounds, and empirical constraints.
> 
> Now, how do we fit and validate these models? Let's turn to **Page 5**."*

---

## 📄 PAGE 5: Calibration Engine & The "Blindfolded Exam" Protocol

* **What is on this page**:
  - Section 6: Calibration Engine, Validation Protocol & Nonlinear Dynamics.
  - Section 6.1: Two-Stage Optimization Pipeline (Differential Evolution global search + L-BFGS-B local polishing) and joint weighted loss function.
  - Section 6.2: Chronological Split & The "Blindfolded Exam":
    - Training Partition: March 1, 2020 – September 30, 2020 (214 days).
    - Holdout Testing Partition: October 1, 2020 – April 30, 2021 (212 days).
  - Section 6.3: Model Selection & Information Criteria (AIC, BIC, Holdout MAE, Peak Timing Error $\Delta t_{\text{peak}}$, Peak Amplitude Error $\Delta A_{\text{peak}}$).
  - Section 6.4: 2D Parameter Grid Sweeps & Peak Detection (`scipy.signal.find_peaks`).
* **Visual Anchor to Point To**: The chronological split diagram in Section 6.2 and the joint loss function equation.

### 🎙️ Spoken Script (Word-for-Word):
> *"Turning to **Page 5**, this is where we demonstrate scientific rigor in model validation.
> 
> Anyone can overfit a curve to past data by adding parameters. To prove that our endogenous behavioral model genuinely captures epidemiological reality, we designed a strict **'Blindfolded Exam'**:
> 
> - **The Training Window (March 1st to September 30th, 2020)**: We feed the first 214 days into our optimizer. We calibrate our five core parameters ($\beta_0, k, \eta, \rho, I_0$) against Maryland data using a **two-stage optimization architecture**:
>   - Phase 1 runs **Differential Evolution**—a global genetic algorithm across 25 candidate vectors—to explore the non-convex parameter landscape without getting trapped in local minima.
>   - Phase 2 runs **L-BFGS-B gradient polishing** to converge to numerical tolerances of $10^{-12}$.
>   - The loss function balances hospital admissions error weighted by Poisson dispersion against survey mask error weighted by survey standard error.
> 
> - **The Holdout Testing Window (October 1st, 2020 to April 30th, 2021)**: Then comes the blindfolded test. We freeze all parameters and task the model with predicting the massive **Winter 2020–2021 surge** across 212 unseen future days.
> 
> We evaluate our model against the Exogenous Google Mobility model using five quantitative metrics:
> 1. **AIC and BIC** to penalize extra degrees of freedom.
> 2. **Holdout Mean Absolute Error (MAE)** to quantify daily forecast accuracy.
> 3. **Peak Timing Error ($\Delta t_{\text{peak}}$)** to measure whether we accurately predicted the exact calendar week the winter wave crested.
> 4. **Peak Amplitude Error ($\Delta A_{\text{peak}}$)** to evaluate height accuracy.
> 
> Finally, we take the behavioral parameters estimated in Maryland and evaluate them on California without refitting, testing whether behavioral fear and memory parameters represent universal human invariants.
> 
> Let's look at **Page 6** to review our software implementation and execution roadmap."*

---

## 📄 PAGE 6: Software Architecture & 6-Phase Execution Roadmap

* **What is on this page**:
  - Section 7: Software Architecture, Verification Protocols & Execution Roadmap.
  - Codebase Architecture & Modular Package Layout Table (`data/`, `src/`, `notebooks/`, `tests/`, `report/`).
  - Automated Unit Test Suite Summary (11/11 tests passing, verification of mass conservation and nonnegativity).
  - 6-Phase Research Execution Roadmap Table (Weeks 11 to 16, milestones, target modules, acceptance criteria).
  - Standalone CLI Scenario Simulator (`run_simulator.py`) syntax and argument options.
  - Final deliverables: LaTeX manuscript and ReportLab PDF compiler.
* **Visual Anchor to Point To**: The 6-Phase Roadmap table and the unit test pass summary.

### 🎙️ Spoken Script (Word-for-Word):
> *"Finally, on **Page 6**, we present our software engineering architecture and the structured 6-phase roadmap for Weeks 11 through 16.
> 
> We have engineered this project not as informal scripts, but as a production-grade, test-driven Python package:
> - All raw downloads and processed master panels reside in `data/`.
> - The core computational engines are modularized in `src/`: `data_ingestion.py` for API connectors, `preprocessing.py` for fusion, `models.py` for vectorized ODEs, `calibration.py` for optimization, `analysis.py` for bifurcation sweeps, and `simulator.py` for scenario testing.
> - As documented in Section 7, we have already built an automated unit test suite. **All 11 unit tests currently pass in under one second**, mathematically verifying mass conservation ($\sum dY/dt = 0$) within $10^{-3}$ persons and strict nonnegativity ($Y_i \ge 0$) across all five compartmental models.
> 
> In the center table, you see our **6-Phase Execution Roadmap** spanning the remaining weeks of the term:
> - **Phase 1 (Weeks 11.1–11.2)**: Automated data ingestion and master panel assembly.
> - **Phase 2 (Weeks 11.3–12.1)**: ODE engine consolidation and completion of the Week 10 Funk awareness model notebook.
> - **Phase 3 (Weeks 12.2–13.1)**: Model calibration and the out-of-sample Blindfolded Exam.
> - **Phase 4 (Weeks 13.2–14.1)**: 2D bifurcation grid sweeps, wave counting, and fatigue correlation.
> - **Phase 5 (Weeks 14.2–15.1)**: Vaccine disinhibition contours and policy safety thresholds.
> - **Phase 6 (Weeks 15.2–16)**: Compiling the final LaTeX manuscript and automated PDF report.
> 
> In addition, we have implemented an interactive command-line tool, `run_simulator.py`. With a single command, anyone can simulate custom public health scenarios—such as a 20% increase in mask adherence or a 50% increase in pandemic fatigue—and immediately generate publication-quality trajectory plots.
> 
> In conclusion: this technical workflow blueprint gives us a mathematically rigorous, dimensionally sound, and fully reproducible pipeline to solve one of the most pressing challenges in epidemic modeling—understanding how human behavior shapes the course of an epidemic.
> 
> Thank you, Dr. Lapin. I am ready for your questions and guidance."*

---

## 🛡️ Defensive Technical Q&A Cheat-Sheet (For Dr. Lapin & Committee)

| Likely Question from Dr. Lapin | Technical Focus Area | Bulletproof 20-Second Response |
| :--- | :--- | :--- |
| **"Why calibrate on hospital admissions instead of confirmed positive cases?"** | *Epidemiological observability (Page 2 & 4)* | *"Case notifications are severely distorted by changes in testing capacity, reporting backlogs, and asymptomatic spread—especially early in 2020. Hospital admissions represent severe, clinical events that are consistently documented by HHS and directly drive the public risk perception reported in headlines."* |
| **"In your Endogenous SEIR-H model, how do you prevent the optimization from getting stuck in local minima?"** | *Non-convex optimization (Page 5)* | *"Because the joint loss landscape over five parameters is non-convex, we avoid naive gradient descent. We use Differential Evolution with a population of 25 vectors to explore the global parameter space, and only use L-BFGS-B gradient polishing once the global basin of attraction is identified."* |
| **"How do you justify your non-linear observation link for survey mask-wearing?"** | *Measurement theory (Page 3 & 4)* | *"Perceived risk $M(t)$ is a latent psychological state evolving in $[0, 2]$, while survey masking is bounded in $[0, 1]$ with an empirical floor of ~20% and saturation at ~95%. The Hill-type function $g(M) = 0.20 + 0.75 \frac{M}{M + 0.50}$ is strictly monotonic, maps the physical scales, and prevents dimensional scale mismatch from dominating the loss function."* |
| **"Can a closed SEIR model with behavioral memory produce true limit cycles?"** | *Dynamical systems theory (Page 4)* | *"No, and that is a key mathematical distinction we clarify in Section 5.4. In a closed population without vital dynamics or waning immunity ($dS/dt \le 0$), all multi-wave dynamics are transient oscillatory bursts that must terminate once $S < N/\mathcal{R}_0$. True limit cycles and supercritical Hopf bifurcations only emerge when immunity wanes, as proven in our SIRS-H-F system."* |
| **"What evidence do you have that the code works right now?"** | *Software verification (Page 6)* | *"Our test suite in `tests/test_models.py` and `tests/test_fusion.py` runs 11 automated unit tests verifying analytical mass conservation, state nonnegativity, calendar scaffolding dimensions, and observation link monotonicity—all passing in 0.835 seconds."* |
