import os
import sys

script_path = r'C:\Users\neema\OneDrive\Documents\behavioral-epidemic-project\report\generate_technical_workflow_pdf.py'

with open(script_path, 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Fix footer em-dash in draw_page_decorations
old_footer = 'self.drawString(36, 26, "Confidential Engineering Specification — Empirical Fusion, Dimensional ODEs & Validation Protocol")'
new_footer = 'self.drawString(36, 26, "Confidential Engineering Specification | Empirical Fusion, Dimensional ODEs & Validation Protocol")'
assert old_footer in code, "Footer string not found"
code = code.replace(old_footer, new_footer)

# 2. Fix Section 3.2 text in Page 2 (F_obs in [0, 1] and formula)
old_d2 = (
    '"&nbsp;&nbsp;&nbsp;&nbsp;<b>A_crowd(s, t) = [∑ wᵢ · Scoreᵢ · exp(-(t - tᵢ)² / (2σ²))] / [∑ wᵢ · exp(-(t - tᵢ)² / (2σ²))]</b>, &nbsp; σ = 7.0 days, |t - tᵢ| ≤ 14 d.<br/>"\n'
    '        "• <b>Likert Scale Mapping</b>: <code>i12_health_6</code> (crowd avoidance) & <code>i12_health_1</code> (masking): Always=1.0, Frequently=0.75, "\n'
    '        "Sometimes=0.50, Rarely=0.25, Not at all=0.0. Cumulative Fatigue Index: <b>F_obs(s, t) = 1.0 - A_crowd(s, t) ∈ [0, 1]</b>."'
)
new_d2 = (
    '"&nbsp;&nbsp;&nbsp;&nbsp;<b>A_crowd(s, t) = [Sum w_i * Score_i * exp(-(t - t_i)^2 / (2*sigma^2))] / [Sum w_i * exp(-(t - t_i)^2 / (2*sigma^2))]</b>, &nbsp; sigma = 7.0 days, |t - t_i| <= 14 d.<br/>"\n'
    '        "• <b>Likert Scale Mapping</b>: <code>i12_health_6</code> (crowd avoidance) & <code>i12_health_1</code> (masking): Always=1.0, Frequently=0.75, "\n'
    '        "Sometimes=0.50, Rarely=0.25, Not at all=0.0. Cumulative Fatigue Index: <b>F_obs(s, t) = 1.0 - A_crowd(s, t) in [0, 1]</b>."'
)
if old_d2 in code:
    code = code.replace(old_d2, new_d2)
else:
    print("Warning: old_d2 not found exactly, replacing via substring")
    code = code.replace("∈ [0, 1]", "in [0, 1]")

# 3. Append Section 3.3 text (d345_desc) to story
old_sec33 = (
    '    story.append(Paragraph("<b>3.3 Dataset 3, 4 & 5: OxCGRT Policy, Google Mobility & OWID Vaccinations</b>", h2_style))\n'
    '    d345_desc = (\n'
    '        "• <b>Oxford Policy (OxCGRT)</b>: Subnational US compact feed (58 cols). Filtered for <code>RegionCode.isin([\'US_MD\', \'US_CA\'])</code>. "\n'
    '        "Extracts <code>StringencyIndex_Average</code> (0-100), <code>H6M_Facial.Coverings</code> (0-3), and <code>C6M_Stay.at.home</code> (0-3).<br/>"\n'
    '        "• <b>Google Community Mobility</b>: 718 daily rows/state (Feb 15, 2020 to Feb 1, 2022). Percentage change relative to Jan 3–Feb 6, 2020 baseline. "\n'
    '        "Out-of-home commercial displacement index: <b>Mob(t) = ⅓ [(retail/100) + (transit/100) + (workplaces/100)] ∈ [-1.0, +0.5]</b>.<br/>"\n'
    '        "• <b>OWID State Vaccinations</b>: Dedicated <code>us_state_vaccinations.csv</code> (16 cols). Zero-padded pre-Jan 12, 2021. Daily rollout velocity "\n'
    '        "<b>ν(t) = daily_vaccinations(t) / (2·N)</b> accounts for standard 2-dose regimens, driving SVIR susceptible transitions."\n'
    '    )\n'
    '    # Delphi API Query Specification'
)
new_sec33 = (
    '    story.append(Paragraph("<b>3.3 Dataset 3, 4 & 5: OxCGRT Policy, Google Mobility & OWID Vaccinations</b>", h2_style))\n'
    '    d345_desc = (\n'
    '        "• <b>Oxford Policy (OxCGRT)</b>: Subnational US compact feed (58 cols). Filtered for <code>RegionCode.isin([\'US_MD\', \'US_CA\'])</code>. "\n'
    '        "Extracts <code>StringencyIndex_Average</code> (0-100), <code>H6M_Facial.Coverings</code> (0-3), and <code>C6M_Stay.at.home</code> (0-3).<br/>"\n'
    '        "• <b>Google Community Mobility</b>: 718 daily rows/state (Feb 15, 2020 to Feb 1, 2022). Percentage change relative to Jan 3 - Feb 6, 2020 baseline. "\n'
    '        "Out-of-home commercial displacement index: <b>Mob(t) = (1/3) * [(retail/100) + (transit/100) + (workplaces/100)] in [-1.0, +0.5]</b>.<br/>"\n'
    '        "• <b>OWID State Vaccinations</b>: Dedicated <code>us_state_vaccinations.csv</code> (16 cols). Zero-padded pre-Jan 12, 2021. Daily rollout velocity "\n'
    '        "<b>nu(t) = daily_vaccinations(t) / (2 * N)</b> accounts for standard 2-dose regimens, driving SVIR susceptible transitions."\n'
    '    )\n'
    '    story.append(Paragraph(d345_desc, body_style))\n'
    '    story.append(Spacer(1, 2))\n'
    '    # Delphi API Query Specification'
)
assert old_sec33 in code, "Section 3.3 block not found"
code = code.replace(old_sec33, new_sec33)

# 4. Fix Page 4 unrendered math symbols in m34_text and m5_text
code = code.replace("α ∈ [0.5, 2.5]", "α in [0.5, 2.5]")
code = code.replace("μ ∈ [0.005, 0.05]", "μ in [0.005, 0.05]")
code = code.replace("θ ∈ [0.002, 0.02]", "θ in [0.002, 0.02]")
code = code.replace("λ ∈ [0.5, 3.0]", "λ in [0.5, 3.0]")
code = code.replace(" &nbsp; ⟹ &nbsp; ", " &nbsp; <=> &nbsp; ")

# 5. Fix Page 5 unrendered math symbols in calib_desc and metrics
code = code.replace("β₀ ∈ [0.20, 0.60], k ∈ [2.0, 50.0], η ∈ [0.008, 0.15], ρ ∈ [0.015, 0.06], I₀ ∈ [1, 50]",
                    "β₀ in [0.20, 0.60], k in [2.0, 50.0], η in [0.008, 0.15], ρ in [0.015, 0.06], I₀ in [1, 50]")
code = code.replace("L(θ) = ∑ₜ [ (Adm_sim(t; θ) - Adm_obs(t)) / σ_Adm(t) ]² + w_M ∑ₜ [ (M_obs,sim(t; θ) - M_obs(t)) / σ_M(t) ]²",
                    "L(θ) = Sum_t [ (Adm_sim(t; θ) - Adm_obs(t)) / σ_Adm(t) ]² + w_M * Sum_t [ (M_obs,sim(t; θ) - M_obs(t)) / σ_M(t) ]²")
code = code.replace("√Adm_obs(t)", "sqrt(Adm_obs(t))")
code = code.replace("(1/T_test) ∑ |Adm_sim(t) - Adm_obs(t)|", "(1/T_test) * Sum |Adm_sim(t) - Adm_obs(t)|")

# 6. Fix Page 6 tree characters and unrendered symbols
old_tree = (
    '    tree_text = (\n'
    '        "<b>Codebase Architecture</b>:<br/>"\n'
    '        "<code>behavioral-epidemic-project/</code><br/>"\n'
    '        "├── <code>data/raw/</code> (Cached raw API/GitHub feeds) &nbsp;|&nbsp; <code>data/processed/master_epidemic_behavior_panel.csv</code><br/>"\n'
    '        "├── <code>src/</code>: <code>data_ingestion.py</code> (APIs) | <code>preprocessing.py</code> (Splicing/Fusion) | <code>models.py</code> (Vectorized ODEs)<br/>"\n'
    '        "│ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <code>calibration.py</code> (DE+LBFGSB) | <code>analysis.py</code> (Sweeps/Bifurcations) | <code>simulator.py</code> (Interactive CLI/GUI)<br/>"\n'
    '        "├── <code>notebooks/</code>: 01 to 05 (Foundations), 06 (Awareness Model), 07 (Data Fusion), 08 (Calibration), 09 (Fatigue), 10 (SVIR)<br/>"\n'
    '        "├── <code>tests/</code>: <code>test_models.py</code> (Conservation, nonnegativity, limits) | <code>test_ingestion.py</code> (Schema, integrity)<br/>"\n'
    '        "└── <code>report/</code>: <code>research_workflow_blueprint.md</code> | <code>behavioral_epidemic_technical_workflow_blueprint.pdf</code>"\n'
    '    )\n'
    '    story.append(Paragraph(tree_text, body_style))\n'
    '    story.append(Spacer(1, 2))'
)

new_tree = (
    '    story.append(Paragraph("<b>Codebase Architecture & Modular Package Layout</b>", h2_style))\n'
    '    pkg_rows = [\n'
    '        [Paragraph("<b>Directory / Module</b>", table_header), Paragraph("<b>Key Files & Components</b>", table_header), Paragraph("<b>Engineering Role & Production Scope</b>", table_header)],\n'
    '        [Paragraph("<code>data/</code> (raw & proc)", table_cell_code), Paragraph("<code>data/raw/*.csv</code>, <code>data/processed/master_epidemic_behavior_panel.csv</code>", table_cell), Paragraph("Cached multi-modal raw downloads and fused 24-column 1,188-row panel.", table_cell)],\n'
    '        [Paragraph("<code>src/</code> (Engine)", table_cell_code), Paragraph("<code>data_ingestion.py</code>, <code>preprocessing.py</code>, <code>models.py</code>, <code>calibration.py</code>, <code>analysis.py</code>, <code>simulator.py</code>", table_cell), Paragraph("Vectorized ODEs, splicing/kernel fusion, two-stage optimizer (DE+LBFGSB), and CLI simulator.", table_cell)],\n'
    '        [Paragraph("<code>notebooks/</code> (01-10)", table_cell_code), Paragraph("<code>01-05</code> (Foundations), <code>06</code> (Awareness), <code>07</code> (Fusion), <code>08</code> (Track A), <code>09</code> (Track B), <code>10</code> (Track C)", table_cell), Paragraph("Interactive analysis, bifurcation phase maps, vaccine safety proofs, and publication figures.", table_cell)],\n'
    '        [Paragraph("<code>tests/</code> (CI Suite)", table_cell_code), Paragraph("<code>test_models.py</code>, <code>test_fusion.py</code>", table_cell), Paragraph("Automated unit verification for mass conservation, nonnegativity, and schema scaffolding.", table_cell)],\n'
    '        [Paragraph("<code>report/</code> (Deliverables)", table_cell_code), Paragraph("<code>research_workflow_blueprint.md</code>, <code>behavioral_epidemic_technical_workflow_blueprint.pdf</code>", table_cell), Paragraph("Peer-review grade technical specifications, standalone blueprint PDF, and LaTeX drafts.", table_cell)],\n'
    '    ]\n'
    '    t_pkg = Table(pkg_rows, colWidths=[110, 215, 215])\n'
    '    t_pkg.setStyle(TableStyle([\n'
    '        (\'BACKGROUND\', (0, 0), (-1, 0), c_primary),\n'
    '        (\'GRID\', (0, 0), (-1, -1), 0.35, c_border),\n'
    '        (\'ROWBACKGROUNDS\', (0, 1), (-1, -1), [colors.white, c_alt_row]),\n'
    '        (\'TOPPADDING\', (0, 0), (-1, -1), 1.4),\n'
    '        (\'BOTTOMPADDING\', (0, 0), (-1, -1), 1.4),\n'
    '        (\'LEFTPADDING\', (0, 0), (-1, -1), 3),\n'
    '        (\'RIGHTPADDING\', (0, 0), (-1, -1), 3),\n'
    '        (\'VALIGN\', (0, 0), (-1, -1), \'MIDDLE\'),\n'
    '    ]))\n'
    '    story.append(t_pkg)\n'
    '    story.append(Spacer(1, 2))'
)
assert old_tree in code, "Old tree block not found"
code = code.replace(old_tree, new_tree)

# 7. Fix Page 6 test table and header
code = code.replace("`tests/test_models.py`", "(tests/test_models.py)")
code = code.replace("|∑ Y(t) - N| ≤ 1e-3", "|Sum Y(t) - N| <= 1e-3")
code = code.replace("λ_V < λ_S ⟺ E > E*(M)", "λ_V < λ_S  <=>  E > E*(M)")

with open(script_path, 'w', encoding='utf-8') as f:
    f.write(code)

print("generate_technical_workflow_pdf.py updated successfully.")
