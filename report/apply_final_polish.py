import os

script_path = r'C:\Users\neema\OneDrive\Documents\behavioral-epidemic-project\report\generate_technical_workflow_pdf.py'

with open(script_path, 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Fix line 971: k ∈ [1, 50]
code = code.replace("fear sensitivity parameter k ∈ [1, 50]", "fear sensitivity parameter k in [1, 50]")

# 2. Fix line 1296: double parentheses ((tests/test_models.py)) -> (tests/test_models.py)
code = code.replace("<b>7.1 Pytest Automated Verification Assertions ((tests/test_models.py))</b>",
                    "<b>7.1 Pytest Automated Verification Assertions (tests/test_models.py)</b>")

# 3. Fix line 1307: lim_{k→0} -> lim_{k -> 0}
code = code.replace("lim_{k→0}", "lim_{k -> 0}")

# 4. Enhance Page 1 layout: add t_summary below t_hypo
old_p1_end = (
    '    story.append(t_hypo)\n\n'
    '    # PAGE 1 END\n'
    '    story.append(PageBreak())'
)
new_p1_end = (
    '    story.append(t_hypo)\n'
    '    story.append(Spacer(1, 3.0))\n\n'
    '    core_summary = (\n'
    '        "<b>Core Architectural Assertions & Falsification Summary</b>: "\n'
    '        "<b>(1) Endogenous Thermostat</b>: Transmission throttles as ICU pressure mounts, holding R_eff ≈ 1.0 well before herd immunity; "\n'
    '        "<b>(2) Decoupling Principle</b>: Post-lockdown transmission decouples from commercial GPS mobility as citizens adopt personal masking; "\n'
    '        "<b>(3) Disinhibition Threshold</b>: Post-vaccination behavioral release requires vaccine efficacy to strictly exceed E*(M) to prevent perverse case surges."\n'
    '    )\n'
    '    t_p1_summary = Table([[Paragraph(core_summary, callout_body)]], colWidths=[540])\n'
    '    t_p1_summary.setStyle(TableStyle([\n'
    '        (\'BACKGROUND\', (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),\n'
    '        (\'BOX\', (0, 0), (-1, -1), 0.7, c_secondary),\n'
    '        (\'TOPPADDING\', (0, 0), (-1, -1), 3.0),\n'
    '        (\'BOTTOMPADDING\', (0, 0), (-1, -1), 3.0),\n'
    '        (\'LEFTPADDING\', (0, 0), (-1, -1), 6),\n'
    '        (\'RIGHTPADDING\', (0, 0), (-1, -1), 6),\n'
    '    ]))\n'
    '    story.append(t_p1_summary)\n\n'
    '    # PAGE 1 END\n'
    '    story.append(PageBreak())'
)
assert old_p1_end in code, "Page 1 end block not found"
code = code.replace(old_p1_end, new_p1_end)

# 5. Enhance Page 5 layout: expand Hopf bifurcation description
old_rh = 'satisfies \\\n        "Hurwitz determinants Δ₁ > 0, Δ₂ > 0, Δ₃ > 0, and Δ₄ = 0 precisely at μ = μ_c, confirming the existence of stable limit cycles."'
# Let's search by unique snippet
marker_rh = 'Hurwitz determinants Δ₁ > 0, Δ₂ > 0, Δ₃ > 0, and Δ₄ = 0 precisely at μ = μ_c, confirming the existence of stable limit cycles.'
assert marker_rh in code, "marker_rh not found"
code = code.replace(
    marker_rh,
    'Hurwitz determinants Δ₁ > 0, Δ₂ > 0, Δ₃ > 0, and Δ₄(μ) = 0 precisely at μ = μ_c. For μ > μ_c, the leading conjugate eigenvalue pair crosses the imaginary axis with positive transversal velocity (d Re(λ)/dμ > 0), confirming the bifurcation of stable limit cycles.'
)

with open(script_path, 'w', encoding='utf-8') as f:
    f.write(code)

print("Final polish patches applied successfully.")
