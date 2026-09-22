# Behavioral Change in Compartmental Epidemic Models

This repository contains computational simulations and research on behavioral epidemiology, exploring how individual and population behavioral adaptations influence epidemic dynamics and multiple infection waves.

## Project Structure
```
behavioral-epidemic-project/
├── notebooks/
│   ├── 01_growth_and_decay.ipynb
│   ├── 02_sir_model.ipynb
│   ├── 03_svir_model.ipynb
│   ├── 04_Prevalence_dependent_contact_reduction.ipynb
│   └── 05_Perceived_risk_and_behavioral_memory.ipynb
├── resources_used/
│   ├── Bedson_2021_Review_and_agenda_for_integrated_disease_models.pdf
│   ├── Mahmud_2025_Adaptive_Human_Behavior_and_Delays.pdf
│   ├── Mahmud_2025_Supplementary_Data.pdf
│   ├── Verelst_2016_Behavioural_change_models_systematic_review.pdf
│   ├── behavioral_epidemic_student_guide.pdf
│   └── RESOURCES_GUIDE.md
├── src/
│   ├── models.py
│   └── analysis.py
├── figures/
├── data/
├── report/
└── README.md
```

## Notebooks Description
1. **`01_growth_and_decay.ipynb`**: Week 1 deliverable comparing exponential growth and decay trajectories for varying rate constants $r$.
2. **`02_sir_model.ipynb`**: Week 4 deliverable (Phase II, Section 6.1) implementing the classical SIR model with `scipy.integrate.solve_ivp`, conservation checks, and trajectory plots.
3. **`03_svir_model.ipynb`**: Section 6.3 extension introducing a vaccination compartment ($V$), exploring rollout rates $\nu$ and vaccine efficacy $\mathcal{E}$ with breakthrough dynamics.
4. **`04_Prevalence_dependent_contact_reduction.ipynb`**: Phase III (Week 8 / Section 7.2) modeling instantaneous contact reduction $\beta(I) = \beta_0 / (1 + k(I/N))$ and curve flattening across response strengths $k$.
5. **`05_Perceived_risk_and_behavioral_memory.ipynb`**: Phase III (Week 9 / Section 7.3) coupling perceived risk memory $M(t)$ with lag parameter $\eta$ and demonstrating delayed behavioral response mechanisms.

## Computational Environment
- Python 3.10+
- `numpy`
- `scipy`
- `matplotlib`
- `pandas`

## Author
Yugaswani
