# Spoken Presenter Script: Combined Phases 4, 5 & 6 Findings + Research Paper Plan

**Accompanying PDF**: [`report/combined_phase4_5_6_and_paper_roadmap.pdf`](file:///C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/report/combined_phase4_5_6_and_paper_roadmap.pdf)  
**Presenter**: Yugaswani  
**Total Presentation Time**: ~9 to 11 minutes (~1.2 minutes per page)  
**Audience**: Dr. Sergey Lapin, Faculty Committee & Evaluators  

---

## 🎬 [PAGE 1: The Big Picture, Scorecard & Glossary] (~1.2 Minutes)

`[Action: Display Page 1 on the screen. Look up at Dr. Lapin and the committee, smile, and speak naturally.]`

> *"Good morning, Dr. Lapin and committee members.
> 
> Today I’m presenting the completion of our behavioral epidemic modeling project—bringing together **Phases 4, 5, and 6**, our complete end-project findings across Maryland and California, and what we are writing our journal paper on.
> 
> `[Action: Point to the blue box at the top: 'Where Everything Came Together (Phases 1–6 Storyline)']`
> 
> To put the whole journey in one sentence: earlier in Phases 1 through 3, we proved humans act like a **Living Thermostat**—rising hospital numbers trigger fear and masks, slashing winter forecast errors by **87.7%** compared to Google GPS data.
> 
> That solved Year 1, but left us with two massive questions we tackled in Phases 4 and 5:
> - **Phase 4 (Mask Burnout):** If fear stops a wave, why did huge second and third waves keep roaring back?
> - **Phase 5 (The Seatbelt Effect):** When vaccines roll out, can people dropping their masks actually make infections go *up*?
> - And **Phase 6:** How did we package the whole system into reproducible software and an academic paper?
> 
> `[Action: Sweep your finger down Section 1: 'Headline Scorecard Across Phases 4, 5 & 6']`
> 
> Look at Section 1—all six major milestones in one glance:
> - In **Phase 4**, mask burnout created **2.8-times larger Wave 2 rebounds**, sparked **35.8% endless wave loops** when immunity faded, and matched real U.S. YouGov crowd surveys up to **$r = 0.78$**.
> - In **Phase 5**, we proved the **Vaccine Seatbelt Paradox** threshold—showing a **22.2% danger zone** where leaky vaccines plus dropped masks accelerate outbreaks, backed up by 2021 real-world vaccine data.
> - And in **Phase 6**, all **77 automated software tests** pass cleanly and our manuscript draft is ready.
> 
> `[Action: Gesture briefly toward Section 2 at the bottom: 'Plain-English Glossary']`
> 
> Throughout this walk-through, think of just four everyday nicknames in Section 2: **Behavioral Fatigue** means *Mask Burnout*; a **Hopf Limit Cycle** is an *Endless Wave Clockwork Loop*; **Risk Compensation** is *The Seatbelt Effect*; and our **Safety Threshold ($E^*$)** is simply the *Minimum Safe Vaccine Strength*.
> 
> Let’s flip to **Page 2** to see how burnout makes Wave 2 explode!"*

---

## 🎬 [PAGE 2: Phase 4 Part 1 — Mask Burnout & Figure 1] (~1.3 Minutes)

`[Action: Flip to Page 2. Point to the teal equation card at the top.]`

> *"On **Page 2**, we look at our first Phase 4 discovery: **Why Burnout Creates 2.8-Times Larger Rebound Waves**.
> 
> `[Action: Point to 'Burnout Tank' on the left side and 'Shield Power' on the right side of the teal box]`
> 
> Think of public patience like a tank (`dF/dt = mu*M - theta*F`). When hospital panic drags on, mental tiredness builds up. And as tiredness grows, the shield term `exp(-lambda * F)` shrinks how strongly people mask up—even when hospitals start filling again.
> 
> `[Action: Point to the comparison table below the equation box, especially the red highlighted bottom row]`
> 
> In the table, we ran Maryland over 2,000 days in a closed world where getting sick protects you forever. Notice what happened around **Day 130**: Wave 1 scares people at **312 admissions/day**, pushing cases back down while **89.5% of the state is still vulnerable**. If people stay patient (`mu = 0.000`), Wave 2 stays tiny at **97 admissions/day**. But with heavy burnout (`mu = 0.040`, the red row), **Wave 2 explodes to 868 admissions/day at Day 387—2.8 times larger than Wave 1**—before finally dying down to zero!
> 
> `[Action: Point directly to Figure 1 and trace each panel from top to bottom]`
> 
> Look at **Figure 1** to see the proof step-by-step:
> - In **Panel A at the top**, compare the **teal solid line** (no burnout—low and steady), **blue** (mild), and **orange** (medium) against the **solid red line** (heavy burnout). Notice the red dot at Day 64 (Wave 1), the red triangle dip at Day 130, and then that gigantic **red spike up to 868/day** at Day 387 before crashing to zero around Day 600!
> - In **Panel B in the middle**, watch why that happened: the **solid red line** (Behavioral Fatigue) climbs up past **3.5**, while the **green dashed line** (Adherence Retention—our protective shield) plunges right down from **1.0 to nearly 0.0**! Meanwhile, the **solid blue line** shows hospital fear waking up *too late* during Wave 2.
> - In **Panel C at the bottom**, look at the **yellow dot** at Day 130: the **purple dash-dotted line** (uninfected people, right axis) stays high at **89.5%**—way above the purple dotted herd threshold (`0.222`). So the moment burnout pushes the **solid red reproduction line** back above the black dashed `1.0` threshold, Wave 2 ignites!
> 
> Now, does COVID stay in a forever loop here? Let’s turn to **Page 3** to find out!"*

---

## 🎬 [PAGE 3: Phase 4 Part 2 — Endless Wave Loops & Figure 2 + YouGov Polls] (~1.3 Minutes)

`[Action: Flip to Page 3. Gesture to the opening paragraph at the top.]`

> *"On **Page 3**, we answer a crucial mathematical question: **When do waves stop after one echo, and when do they repeat forever?**
> 
> Across **418 closed-immunity test runs**, we got **ZERO forever loops**—once enough people catch it once, the virus runs out of hosts.
> 
> `[Action: Point dramatically to Figure 2 across the middle of Page 3]`
> 
> But the moment we added realistic **fading immunity (around 333 days)**, **35.8% of our test scenarios locked into perpetual repeating clockwork waves**! Look at **Figure 2**:
> - In **Panel A at the top** over 6,000 days: look at the **solid teal line** (low burnout, `0.020`)—it ripples once and flattens quietly below **1%**. Now look at the **solid orange line** (danger-zone burnout, `0.045`)—after an initial spike, it locks into **identical orange wave peaks hitting ~10.6% of the entire state every ~800 days forever!**
> - In **Panel B on the bottom-left**, we plot sick share vs. fear: the teal line spirals gently to the **teal dot** (`Stable Equilibrium`), while the **solid orange closed racetrack loop** spins perpetually around the **red X** (`Unstable Focus`)!
> - In **Panel C on the bottom-right**, you see that exact same **orange loop in 3D**—sick share, fear, and tiredness chasing one another forever.
> 
> `[Action: Point down to Section 3: 'Testing Burnout Math Against Real YouGov Polls']`
> 
> Most importantly, Section 3 checks whether real human tiredness matches this equation. Across 562 days from April 2020 to October 2021:
> - In **Maryland**, our burnout score correlates with real YouGov crowd-avoidance surveys at **$r = 0.759$**—beating a simple calendar-time baseline ($0.704$)!
> - In **California**, we got **$r = 0.745$ to $0.780$**—a strong positive match, though simple time drift (`0.785`) is very close there because our pure Phase 4 model intentionally left out 2021 variants and vaccines, and YouGov had a 148-day polling gap over winter.
> 
> `[Action: Point to the amber callout box at the bottom]`
> 
> To explain late 2021 accurately, we had to bring in vaccines—let’s turn to **Page 4 for Phase 5: The Seatbelt Paradox**!"*

---

## 🎬 [PAGE 4: Phase 5 Part 1 — The Seatbelt Paradox & Figure 3] (~1.4 Minutes)

`[Action: Flip to Page 4. Point to the red equation box at the top.]`

> *"On **Page 4**, we introduce **Phase 5: The Vaccine Seatbelt Paradox**. Just like drivers with seatbelts sometimes take riskier turns, vaccinated people often drop masks much faster than unvaccinated people ($k_V < k_S$).
> 
> `[Action: Point to the formula E*(M) inside the red box]`
> 
> Here is our closed-form **Safe Vaccine Line**: $E^*(M) = [(k_S - k_V)M] / [1 + k_S M]$, verified numerically to **`1.11 × 10^-16` precision**:
> - If vaccine transmission blocking ($E$) beats $E^*$, vaccination strictly helps.
> - If vaccine blocking drops *below* $E^*$, vaccinated people socialize unmasked so much faster that they spread more disease than cautious unvaccinated hosts!
> 
> `[Action: Sweep across the 5-row Decision Table, highlighting the red bottom row]`
> 
> The Decision Table translates this into plain English: if vaccinated people keep **50% caution**, you need a **47%** block during a wave. But under **Total Abandonment (0% masks, the red bottom row)** during a surge ($M = 1.0$), you need a **93.8% transmission block**—meaning even an **88% vaccine** triggers paradoxical surges!
> 
> `[Action: Point to Figure 3 and walk through Panels A, B, C, and D]`
> 
> Look at **Figure 3** to watch this happen over 365 days when vaccinees drop masks completely:
> - In **Panel A (top-left)**, daily hospital admissions: the **black dashed line** is **no vaccination** (peaking at **183/day**). Look at the **solid teal line** with an **88% strong vaccine**—the peak drops cleanly to **127/day**. Now look at the **solid red line** with only **45% blocking power**—it shoots straight up past the no-vaccine baseline to **534 admissions/day!** Meanwhile the **orange dash-dotted line** (70% block) lingers slightly above the black baseline.
> - In **Panel B (top-right)**, cumulative infections tell the same story: no vaccines yields **15.4%** infected (black dashed), the strong 88% shot slashes it in half to **7.0%** (teal), while the 45% Seatbelt Paradox line explodes to **52.7% infected** (solid red)!
> - In **Panel C (bottom-left)**, the **pink shaded zone** proves why: when `E = 0.45`, the **red dashed vaccinated hazard line** stays flat high at `~0.25`, towering *above* the **black solid unvaccinated curve** almost the entire year!
> - And in **Panel D (bottom-right)**, look at the dramatic fork as vaccination rollout speed increases from `0` to `1.5%/day`: above threshold (`E = 0.85`, **teal squares**), faster rollout crushes hospital peaks down from **183 to 44/day**; below threshold (`E = 0.45`, **red circles**), faster rollout *doubles* the hospital peak from **183 up to 386/day**!
> 
> Now turn to **Page 5** to see our full 361-scenario danger map and real 2021 state data."*

---

## 🎬 [PAGE 5: Phase 5 Part 2 — Danger Zone Atlas & Figure 4 + Real 2021 OWID & Figure 5] (~1.4 Minutes)

`[Action: Flip to Page 5. Point to Figure 4 at the top.]`

> *"On **Page 5**, look at **Figure 4—our 361-Scenario Risk Compensation Atlas**.
> - Across the bottom axis is vaccine blocking power (**30% to 95%**); up the side is how much mask caution vaccinees keep (**0% at the bottom to 100% at the top**).
> - Look at the **deep red triangle in the bottom-left**: **22.2% of all tested scenarios** sit in the backfire zone—adding up to **+43.9% extra cumulative infections** in Panel A and **+500 admissions/day higher peaks** in Panel B!
> - Look at the **blue area across the top-right**: safe protection, cutting infections cleanly.
> - Best of all, notice how our **solid yellow diagonal curve ($E^*(M)$)** predicts the **black dashed `0% Break-Even` line** right down to its shape before we ever run a simulation!
> 
> `[Action: Point to Section 4 table and Figure 5 below it]`
> 
> Below that, Section 4 tests **actual 2021 OWID vaccination data** from January 12 to October 15, 2021 across Maryland (**71.82% vaccinated**) and California (**73.13% vaccinated**):
> - Fitting our model estimates mask caution dropped **35% in Maryland** (`kV/kS = 0.649`) and **65% in California** (`kV/kS = 0.348`).
> - Look at **Figure 5 at the bottom**:
>   - On the **bottom row**, the **black solid curve** shows real vaccination rising smoothly past **70%**, while the **purple solid curve** shows real Delphi mask surveys plunging from **~95% down to ~50–65%**. Notice the **green dashed line** (`Cond. Hazard V(t)/N`) tracks uninfected vaccinees smoothly (`~60–61%`), fixing naive population rate undercounting (the grey dotted line at `40%`).
>   - On the **top row**, grey dots are real hospital admissions showing the late-summer 2021 Delta resurgence. The **green dashed cautious scenario** crushes admissions to zero, while the **red dash-dotted 'Severe Seatbelt' curve** (`kV/kS = 0.05, E = 0.50`) erupts right during August–October—adding **+8.57% excess population infections** (`~530,000` extra cases in MD and `~3.39 million` in CA)!
> 
> Let's turn to **Page 6** to see how Phase 6 engineered this into finished software."*

---

## 🎬 [PAGE 6: Phase 6 Synthesis, CLI Presets & Verification Audit] (~1.0 Minute)

`[Action: Flip to Page 6. Point to the tables in Sections 5 and 6.]`

> *"On **Page 6**, **Phase 6** turned six phases of mathematics into a clean, push-button open-science toolkit on GitHub (`commit c0b6e3b`).
> 
> `[Action: Point down the 4 rows of Section 5: Four Blueprint CLI Presets]`
> 
> From the command line (`run_simulator.py`), anyone can run our four benchmark scenarios in **under 5 seconds** and immediately get structured JSON telemetry plus 300-DPI PNG figures:
> - `--preset billiard-ball` (passive baseline),
> - `--preset thermostat` (endogenous hospital braking),
> - `--preset fatigue-resurgence` (Phase 4 Wave 2 rebounds), and
> - `--preset seatbelt-paradox` (Phase 5 vaccine backfire).
> 
> `[Action: Point to Section 6: 'Final Engineering & Quality Audit']`
> 
> Look at our final software audit in Section 6:
> - **All 77 automated unit and integration tests pass cleanly** across all 6 test suites (`123.62s, 0 errors`).
> - **Headless CLI tests pass in 4.77 seconds**, **all 6 compiled report PDFs have 0 missing glyphs**, **all 4 milestone notebooks execute cleanly with 0 errors and 17 publication-grade figures**, and our draft LaTeX paper balances cleanly across all 12 environments.
> 
> Let’s flip to **Page 7** to pull the entire project together in one visual story."*

---

## 🎬 [PAGE 7: End-Project Unified Synthesis & Figure 6] (~1.1 Minutes)

`[Action: Flip to Page 7. Point to Figure 6 at the top.]`

> *"On **Page 7**, we zoom out to see how Phases 1 through 6 connect into **one unified theory**.
> 
> Look at **Figure 6**—our Track A 'Blindfolded Exam' foundation:
> - Notice the **vertical purple dashed line** at `2020-09-30` separating the green training window on the left from the red Blindfolded Holdout Exam on the right.
> - Look at the **dashed orange Phone GPS curve**: it explodes right off the chart (`MAE = 738.0/d`, **+419% amplitude overshoot** in Panel C!), while the **solid crimson passive curve** overshoots by **+238%** (`MAE = 262.7/d`).
> - Meanwhile, our **solid teal Endogenous Thermostat** hugs the black observed dots all winter (`MAE = 90.7/d`, cutting GPS error by **87.7%**!).
> 
> `[Action: Point down to Section 7: 'How All 7 Equations Work Together From Day 1 to Reopening']`
> 
> Together, Section 7 summarizes the three human laws governing an entire pandemic from Day 1 through reopening:
> 1. **Track A (Year 1):** Hospital fear & masks act as a living thermostat (`-87.7%` error vs. GPS, `1.000` zero-shot invariance across MD and CA).
> 2. **Track B (Year 1–2):** Mask burnout triggers **2.8x rebound waves**, and combined with fading immunity creates **35.8% Hopf cycles** matching YouGov fatigue polls (`r = 0.76`).
> 3. **Track C (Vaccine Era):** Vaccinated relaxation requires efficacy **$E > E^*(M)$**, revealing a **22.2% backfire hazard** and explaining late-summer resurgence risk.
> 
> Finally, let’s turn to **Page 8** to see what we will write our research paper on!"*

---

## 🎬 [PAGE 8: What We Will Write Our Research Paper On] (~1.2 Minutes)

`[Action: Flip to Page 8. Smile warmly and look up at the committee.]`

> *"Page 8 lays out our concrete publication plan drafted in **`report/manuscript_draft.tex`**, targeting **Epidemics (Elsevier)** or **Dialogues in Health**.
> 
> `[Action: Point to the purple box at the top: 'Working Paper Title & Core Scientific Thesis']`
> 
> Our working title is: *'Endogenous Behavioral Feedback, Burnout Limit Cycles, and Vaccine Risk Compensation in Compartmental Epidemic Models'*.
> 
> `[Action: Trace down Section 8: 'The Three Publishable Contributions']`
> 
> Reviewers look for clear novelty, and Section 8 highlights our **three crisp contributions**:
> 1. **Physical Alignment & Out-of-Sample Proof:** Fixing the common hospital-bed vs. daily-admissions bug, linking latent fear to real mask surveys, and beating Google GPS by $\Delta\mathrm{AIC} = 909.58$ with `1.000` cross-state invariance.
> 2. **Exact Wave-Cycle Mechanism:** Drawing the exact mathematical line between transient burnout bursts (`0/418` loops) and open waning-immunity Hopf cycles ($\Delta_4 = 0$, validated against YouGov polls).
> 3. **Actionable Vaccine Safety Guardrail:** Proving Theorem 1—$E^*(M) = (k_S - k_V)M / (1 + k_S M)$—grounded in real 2021 OWID vaccination data.
> 
> `[Action: Point to Section 9 and the green box at the bottom]`
> 
> Section 9 gives our exact 5-section manuscript blueprint—importantly including **Section 5's transparent limitations**: acknowledging YouGov's 148-day winter polling gap, noting why single-strain models omit mid-2021 Alpha/Delta transmissibility jumps, and positioning multi-strain coupled extensions as clear future work.
> 
> All code, tests, figures, and the LaTeX draft are pushed live on GitHub and ready for final Overleaf formatting. Thank you, Dr. Lapin and members of the committee—I'm happy to take your questions!"*

---

## 🛡️ Presenter's Quick-Answer Cheat-Sheet (Phases 4, 5 & 6 FAQ)

1. **If Dr. Lapin asks:** *"Why did closed `FatigueSEIRHF` fail to make endless waves even with high burnout?"*  
   $\rightarrow$ **Your Answer:** *"Because in a closed population, $dS/dt \le 0$ permanently shrinks the susceptible pool. Burnout triggers massive transient Wave 2 rebounds (up to `2.8x` larger at `868 adm/d`), but once herd depletion crosses threshold, the epidemic still decays to zero (`0 / 418` perpetual loops). True perpetual Hopf limit cycles require waning immunity in open `SIRS-H-F` (`35.8%` of grid runs)."*

2. **If an evaluator asks:** *"Why does `E*(M)` depend on fear level `M`—doesn't vaccine efficacy stay fixed?"*  
   $\rightarrow$ **Your Answer:** *"A vaccine's biological efficacy is fixed for a given strain, yes—but the **protection gap** between vaccinated and unvaccinated people depends on how cautious the unvaccinated group currently is (`k_S * M`). During high surges (`M = 1.0`), cautious unvaccinated people cut contact sharply, so a vaccinated person who abandons masks completely needs >`93.8%` blocking power just to break even on per-contact infection risk."*

3. **If someone asks:** *"Why does the California YouGov fit (`r = 0.745–0.780`) slightly trail simple calendar time (`0.785`)?"*  
   $\rightarrow$ **Your Answer:** *"Because YouGov fatigue climbed almost steadily over 2020–2021 and suffered a 148-day winter polling hiatus bridged linearly, while our autonomous single-strain Phase 4 model intentionally excluded 2021 vaccines and Alpha/Delta variant shocks. Even so, both Maryland (`r = 0.759`, beating calendar drift `0.704`) and California comfortably pass the empirical $r > 0.65$ benchmark."*

4. **If someone asks about line colors in any figure:**  
   - **Figure 1 (Page 2):** Teal/Blue/Orange = low/medium burnout; **Solid Red** = heavy burnout exploding to `868/d` Wave 2; **Green Dashed** = adherence shield crashing near `0`; **Yellow Dot** = `Day 130` rebound crossing `R_eff > 1`.
   - **Figure 2 (Page 3):** **Solid Teal** = calm equilibrium below `1%`; **Solid Orange** = endless clockwork loop spiking above `10%` around the **Red X**.
   - **Figure 3 (Page 4):** **Black Dashed** = no vaccine (`183/d`, `15.4%`); **Solid Red** = Seatbelt Paradox surge (`534/d`, `52.7%`); **Solid Teal** = strong 88% vaccine (`127/d`, `7.0%`); **Pink Shading** = perverse hazard zone; **Bottom Right** = Teal squares slope down vs. Red circles slope up.
   - **Figure 4 (Page 5 Top):** **Deep Red** = backfire zone (`22.2%` of grid); **Blue** = net protection; **Black Dashed** = `0% Break-Even`; **Solid Yellow** = theoretical $E^*(M)$ curve.
   - **Figure 5 (Page 5 Bottom):** **Grey Dots** = observed 2021 admissions; **Red Dash-Dot** = Severe Seatbelt Delta-timing surge; **Black Solid** = real OWID uptake (`~72–73%`); **Purple Solid** = real Delphi masks dropping from `~95%` to `~50–65%`.
   - **Figure 6 (Page 7):** **Black Dots** = HHS admissions; **Vertical Purple Dashed** = `2020-09-30` freeze date; **Orange Dashed** = Phone GPS (`MAE 738/d`, `+419%`); **Crimson Solid** = Baseline (`MAE 263/d`, `+238%`); **Teal Solid** = Thermostat (`MAE 90.7/d`, `38%`).
