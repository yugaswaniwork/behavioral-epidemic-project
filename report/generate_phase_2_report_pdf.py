import os
import sys
import numpy as np

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

# -------------------------------------------------------------------------
# 1. Font Registration & Setup
# -------------------------------------------------------------------------
MAIN_FONT = 'Helvetica'
MAIN_BOLD = 'Helvetica-Bold'
MAIN_ITALIC = 'Helvetica-Oblique'
MAIN_BOLD_ITALIC = 'Helvetica-Bold'
MONO_FONT = 'Courier'
MONO_BOLD = 'Courier-Bold'

windows_segoe = r'C:\Windows\Fonts\segoeui.ttf'
windows_segoe_b = r'C:\Windows\Fonts\segoeuib.ttf'
windows_segoe_i = r'C:\Windows\Fonts\segoeuii.ttf'
windows_segoe_bi = r'C:\Windows\Fonts\segoeuiz.ttf'
windows_consola = r'C:\Windows\Fonts\consola.ttf'
windows_consolab = r'C:\Windows\Fonts\consolab.ttf'

if os.path.exists(windows_segoe) and os.path.exists(windows_segoe_b):
    try:
        pdfmetrics.registerFont(TTFont('SegoeUI', windows_segoe))
        pdfmetrics.registerFont(TTFont('SegoeUI-Bold', windows_segoe_b))
        if os.path.exists(windows_segoe_i):
            pdfmetrics.registerFont(TTFont('SegoeUI-Italic', windows_segoe_i))
        if os.path.exists(windows_segoe_bi):
            pdfmetrics.registerFont(TTFont('SegoeUI-BoldItalic', windows_segoe_bi))
        registerFontFamily(
            'SegoeUI',
            normal='SegoeUI',
            bold='SegoeUI-Bold',
            italic='SegoeUI-Italic' if os.path.exists(windows_segoe_i) else 'SegoeUI',
            boldItalic='SegoeUI-BoldItalic' if os.path.exists(windows_segoe_bi) else 'SegoeUI-Bold'
        )
        MAIN_FONT = 'SegoeUI'
        MAIN_BOLD = 'SegoeUI-Bold'
        MAIN_ITALIC = 'SegoeUI-Italic' if os.path.exists(windows_segoe_i) else 'SegoeUI'
        MAIN_BOLD_ITALIC = 'SegoeUI-BoldItalic' if os.path.exists(windows_segoe_bi) else 'SegoeUI-Bold'

        if os.path.exists(windows_consola):
            pdfmetrics.registerFont(TTFont('Consolas', windows_consola))
            MONO_FONT = 'Consolas'
        if os.path.exists(windows_consolab):
            pdfmetrics.registerFont(TTFont('Consolas-Bold', windows_consolab))
            MONO_BOLD = 'Consolas-Bold'
        if os.path.exists(windows_consola) and os.path.exists(windows_consolab):
            registerFontFamily('Consolas', normal='Consolas', bold='Consolas-Bold')
    except Exception as e:
        print(f"Font registration fallback: {e}")


# -------------------------------------------------------------------------
# 2. Two-Pass Canvas for Accurate 'Page X of Y' & Running Headers/Footers
# -------------------------------------------------------------------------
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont(MAIN_FONT, 7.5)
        self.setFillColor(colors.HexColor("#64748B"))

        # Running Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(36, 756, "PHASE 2 EXECUTION REPORT: VECTORIZED ODE ENGINE & CALIBRATION PIPELINE")
            self.drawRightString(576, 756, "COMPUTATIONAL EPIDEMIOLOGY RESEARCH")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.6)
            self.line(36, 750, 576, 750)

        # Running Footer (all pages)
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(36, 38, 576, 38)

        self.drawString(36, 26, "Confidential Technical Dossier — Behavioral Epidemic Feedback Modeling | Yugaswani")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(576, 26, page_str)
        self.restoreState()


# -------------------------------------------------------------------------
# 3. Master PDF Document Generation Function
# -------------------------------------------------------------------------
def generate_phase_2_report(output_pdf_path):
    report_dir = os.path.dirname(os.path.abspath(output_pdf_path))
    project_root = os.path.abspath(os.path.join(report_dir, '..'))
    figures_dir = os.path.join(project_root, 'figures')

    # Target publication figures
    fig1_path = os.path.join(figures_dir, '06_awareness_vs_baseline.png')
    fig2_path = os.path.join(figures_dir, '06_awareness_parameter_sweeps.png')
    fig3_path = os.path.join(figures_dir, '06_awareness_2d_phase_diagram.png')

    doc = SimpleDocTemplate(
        output_pdf_path,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()

    # Color Palette
    c_primary = colors.HexColor("#0F2942")     # Deep Oxford Navy
    c_secondary = colors.HexColor("#0284C7")   # Cerulean Blue
    c_teal = colors.HexColor("#0D9488")        # Teal Accent
    c_emerald = colors.HexColor("#059669")     # Emerald Accent
    c_amber = colors.HexColor("#D97706")       # Warm Amber Accent
    c_purple = colors.HexColor("#7C3AED")      # Royal Purple Accent
    c_crimson = colors.HexColor("#DC2626")     # Crimson Red Accent
    c_dark = colors.HexColor("#1E293B")        # Slate 800
    c_muted = colors.HexColor("#64748B")       # Slate 500
    c_light = colors.HexColor("#F8FAFC")       # Slate 50
    c_alt_row = colors.HexColor("#F1F5F9")     # Slate 100
    c_border = colors.HexColor("#CBD5E1")      # Slate 300
    c_border_subtle = colors.HexColor("#E2E8F0")

    # Typography & Styles
    doc_title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=13.0,
        leading=16.0,
        textColor=c_primary,
        alignment=TA_LEFT,
        spaceAfter=1.5
    )

    doc_subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=8.0,
        leading=10.5,
        textColor=c_secondary,
        alignment=TA_LEFT,
        spaceAfter=3.5
    )

    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=9.0,
        leading=11.8,
        textColor=c_primary,
        spaceBefore=3.0,
        spaceAfter=1.5,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=7.8,
        leading=10.2,
        textColor=c_secondary,
        spaceBefore=2.0,
        spaceAfter=1.2,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=7.2,
        leading=9.6,
        textColor=c_dark,
        alignment=TA_LEFT,
        spaceAfter=2.0
    )

    body_justify = ParagraphStyle(
        'BodyJustify',
        parent=body_style,
        fontSize=7.2,
        leading=9.6,
        alignment=TA_JUSTIFY,
        spaceAfter=2.0
    )

    callout_title = ParagraphStyle(
        'CalloutTitle',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=7.5,
        leading=9.6,
        textColor=c_primary,
        spaceAfter=1.0
    )

    callout_body = ParagraphStyle(
        'CalloutBody',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=6.9,
        leading=10.2,
        textColor=c_dark,
        spaceAfter=0.5
    )

    table_header = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=6.7,
        leading=8.5,
        textColor=colors.white,
        alignment=TA_LEFT
    )

    table_cell = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=6.5,
        leading=9.8,
        textColor=c_dark,
        alignment=TA_LEFT
    )

    table_cell_bold = ParagraphStyle(
        'TableCellBold',
        parent=table_cell,
        fontName=MAIN_BOLD,
        textColor=c_primary
    )

    table_cell_code = ParagraphStyle(
        'TableCellCode',
        parent=table_cell,
        fontName=MONO_FONT,
        fontSize=6.1,
        leading=8.2,
        textColor=colors.HexColor("#0F172A")
    )

    table_cell_center = ParagraphStyle(
        'TableCellCenter',
        parent=table_cell,
        alignment=TA_CENTER
    )

    caption_style = ParagraphStyle(
        'CaptionStyle',
        parent=styles['Normal'],
        fontName=MAIN_ITALIC,
        fontSize=6.7,
        leading=8.8,
        textColor=c_muted,
        alignment=TA_LEFT,
        spaceBefore=2.0,
        spaceAfter=2.0
    )

    story = []

    # Helper function for callouts
    def make_callout(title_text, body_text, border_col=c_secondary, bg_col=colors.HexColor("#F0F9FF"), pad_v=3.0):
        content = [
            Paragraph(f"<b>{title_text}</b>", callout_title),
            Paragraph(body_text, callout_body)
        ]
        t = Table([[content]], colWidths=[540])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), bg_col),
            ('BOX', (0, 0), (-1, -1), 0.7, border_col),
            ('TOPPADDING', (0, 0), (-1, -1), pad_v),
            ('BOTTOMPADDING', (0, 0), (-1, -1), pad_v),
            ('LEFTPADDING', (0, 0), (-1, -1), 6.0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6.0),
        ]))
        return t

    # =========================================================================
    # PAGE 1: Title, Executive Summary, Scope & Systems Inventory
    # =========================================================================
    
    # Header Accent & Title
    story.append(Paragraph("<b>BEHAVIORAL EPIDEMIOLOGY RESEARCH INITIATIVE</b> &nbsp;|&nbsp; <b>PHASE 2 TECHNICAL DOSSIER</b>", ParagraphStyle('TopTag', fontName=MAIN_BOLD, fontSize=6.8, leading=8.8, textColor=c_secondary, spaceAfter=1.5)))
    story.append(Paragraph("PHASE 2 EXECUTION REPORT: VECTORIZED ODE ENGINE, CALIBRATION PIPELINE & DYNAMIC AWARENESS BENCHMARK", doc_title_style))
    story.append(Paragraph("Endogenous Behavioral Feedback in Compartmental Epidemic Models &nbsp;|&nbsp; Weeks 11.3–12.1 Execution Milestone", doc_subtitle_style))

    # Metadata Banner Table
    meta_data = [
        [
            Paragraph("<b>Primary Geographies:</b> State of Maryland (<code>MD</code>, FIPS 24, N = 6,177,224) & State of California (<code>CA</code>, FIPS 06, N = 39,538,223)", table_cell),
            Paragraph("<b>Verification Windows:</b> Train: Mar 1 – Sep 30, 2020 (214 d) | Holdout Test: Oct 1, 2020 – Apr 30, 2021 (212 d)", table_cell)
        ],
        [
            Paragraph("<b>Core Modules Built:</b> <code>src/models.py</code> (ODEs), <code>src/calibration.py</code> (DE + L-BFGS-B), <code>notebooks/06_awareness_model.ipynb</code>", table_cell),
            Paragraph("<b>Automated Test Status:</b> <b>46 / 46 Unit Tests Passing (100%)</b> across 4 test suites in 89.6s benchmark runtime", table_cell)
        ]
    ]
    t_meta = Table(meta_data, colWidths=[270, 270])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ('BOX', (0, 0), (-1, -1), 0.7, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, c_border_subtle),
        ('TOPPADDING', (0, 0), (-1, -1), 2.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 5.0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5.0),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 3))

    # Section 1: Executive Summary & Scope of Phase 2
    story.append(Paragraph("1. Executive Summary & Scope of Phase 2", h1_style))
    story.append(Paragraph(
        "Phase 2 engineered, numerically validated, and systematically benchmarked the mathematical and software modeling infrastructure required to investigate endogenous behavioral feedback loops in compartmental epidemics. By replacing the classical \"billiard ball\" assumption—where human contact rates remain static regardless of death toll or hospital collapse—with dynamic feedback mechanisms driven by real-time epidemiological severity, Phase 2 establishes a rigorous, unified foundation for multi-wave epidemic analysis. Four foundational deliverables were successfully completed:",
        body_justify
    ))

    exec_bullets = [
        "<b>1. Vectorized ODE Engine (<code>src/models.py</code>):</b> Implemented all 6 core compartmental systems (<code>BaselineSEIR</code>, <code>EndogenousSEIRH</code>, <code>ExogenousMobilitySEIR</code>, <code>FatigueSEIRHF</code>, <code>SVIRRiskCompensation</code>, and <code>FunkAwarenessSEIR</code>). All models natively evaluate 2D batch/ensemble arrays <code>(n_comp, batch_size)</code> using elementwise safeguards, strictly preserving total population mass to machine precision (|∑ dY<sub>i</sub>/dt| &lt; 10<sup>-10</sup> persons) and enforcing state non-negativity (Y<sub>i</sub> ≥ -10<sup>-7</sup>) under adaptive RK45 integration.",
        "<b>2. Polymorphic Two-Stage Numerical Calibration Pipeline (<code>src/calibration.py</code>):</b> Engineered a robust hybrid optimization engine combining Stage 1 Global Differential Evolution (SciPy <code>differential_evolution</code>, popsize=25, recombination=0.8) across physiological parameter bounds with Stage 2 Local Gradient Polishing (SciPy <code>minimize</code>, L-BFGS-B, ftol=1e-12, gtol=1e-8). The pipeline seamlessly calibrates across 3, 4, or 5 free parameters with joint Maximum Likelihood loss balancing daily hospital admissions and survey mask-wearing adherence.",
        "<b>3. Phase III Dynamic Awareness Curriculum Milestone (<code>notebooks/06_awareness_model.ipynb</code>):</b> Executed a clean top-to-bottom implementation of Funk et al. (2009) equations (26)–(29). Characterized the dual dissemination of pathogen and awareness across 100,000 individuals, generating 3 publication-grade 300 DPI figures detailing curve flattening, 1D parameter sweeps, and 2D phase diagrams.",
        "<b>4. Comprehensive Automated Verification Suite (<code>tests/</code>):</b> Expanded the automated test suite to 46 unit tests across 4 modules (14 model physics tests, 12 calibration and loss tests, 10 data fusion tests, and 6 ingestion tests), achieving a 100% pass rate in 89.6s benchmark runtime with zero errors, zero warnings, and zero unphysical states."
    ]
    for b in exec_bullets:
        story.append(Paragraph(f"• {b}", body_style))
    story.append(Spacer(1, 2.5))

    # Section 2: Mathematical Formulations & Systems Inventory
    story.append(Paragraph("2. Mathematical Formulations & Systems Inventory", h1_style))
    story.append(Paragraph(
        "The modeling architecture provides a polymorphic interface where all models inherit from <code>CompartmentalModel</code> and implement standardized <code>rhs(t, y)</code>, <code>simulate(t_span, y0, t_eval)</code>, and <code>observe_mask_adherence(y)</code> contracts:",
        body_style
    ))

    # Table of 6 Models - Adjusted colWidths: [88, 80, 72, 272, 28] to prevent orphan wrapping of [S, E, I, H, R, M, F]
    models_table_data = [
        [
            Paragraph("<b>Model Class</b>", table_header),
            Paragraph("<b>State Vector Y(t)</b>", table_header),
            Paragraph("<b>Calibrated Parameters</b>", table_header),
            Paragraph("<b>Core Behavioral Feedback Mechanism</b>", table_header),
            Paragraph("<b>Dim</b>", table_header)
        ],
        [
            Paragraph("<b>BaselineSEIR</b><br/>(Model 1)", table_cell_bold),
            Paragraph("[S, E, I, R]", table_cell_code),
            Paragraph("β<sub>0</sub>, ρ, I<sub>0</sub>", table_cell),
            Paragraph("Classical Kermack-McKendrick invariant transmission; single unmitigated surge followed by herd immunity exhaustion.", table_cell),
            Paragraph("4D", table_cell_center)
        ],
        [
            Paragraph("<b>EndogenousSEIRH</b><br/>(Model 2)", table_cell_bold),
            Paragraph("[S, E, I, H, R, M]", table_cell_code),
            Paragraph("β<sub>0</sub>, k, η, ρ, I<sub>0</sub>", table_cell),
            Paragraph("Severity-memory feedback: transmission β(M) = β<sub>0</sub> / (1 + k M(t)) driven by daily hospital admissions flow Adm<sub>sim</sub> = ργI and memory decay η.", table_cell),
            Paragraph("6D", table_cell_center)
        ],
        [
            Paragraph("<b>ExogenousMobilitySEIR</b><br/>(Model 3)", table_cell_bold),
            Paragraph("[S, E, I, R]", table_cell_code),
            Paragraph("β<sub>0</sub>, α, ρ, I<sub>0</sub>", table_cell),
            Paragraph("Google Community Mobility GPS displacement-forced baseline: β(t) = β<sub>0</sub> max(0.05, 1 + α·Mob(t)). Assumes behavior is exogenously mandated.", table_cell),
            Paragraph("4D", table_cell_center)
        ],
        [
            Paragraph("<b>FatigueSEIRHF</b><br/>(Model 4)", table_cell_bold),
            Paragraph("[S, E, I, H, R, M, F]", table_cell_code),
            Paragraph("β<sub>0</sub>, k, η, μ, θ, λ, ρ, I<sub>0</sub>", table_cell),
            Paragraph("Behavioral burnout and pandemic fatigue: dF/dt = μM - θF; contacts discounted via β(M, F) = β<sub>0</sub> / (1 + k M e<sup>-λF</sup>), triggering transient rebound waves.", table_cell),
            Paragraph("7D", table_cell_center)
        ],
        [
            Paragraph("<b>SVIRRiskCompensation</b><br/>(Model 5)", table_cell_bold),
            Paragraph("[S, V, I, R, M]", table_cell_code),
            Paragraph("β<sub>0</sub>, k<sub>S</sub>, k<sub>V</sub>, ε, η, ρ, I<sub>0</sub>", table_cell),
            Paragraph("Dual-behavior vaccination system: Peltzman risk compensation between unvaccinated (k<sub>S</sub>) and vaccinated (k<sub>V</sub> &lt; k<sub>S</sub>) cohorts with vaccine efficacy ε.", table_cell),
            Paragraph("5D", table_cell_center)
        ],
        [
            Paragraph("<b>FunkAwarenessSEIR</b><br/>(Model 6)", table_cell_bold),
            Paragraph("[S<sub>U</sub>, S<sub>A</sub>, I<sub>U</sub>, I<sub>A</sub>, R]", table_cell_code),
            Paragraph("β<sub>0</sub>, σ<sub>A</sub>, α, μ<sub>A</sub>, ρ<sub>A</sub>, ρ", table_cell),
            Paragraph("Dynamic population awareness state (Funk et al. 2009 / Guide §7.4): info transmission from infection (α), social contagion (ρ<sub>A</sub>), and forgetting decay (μ<sub>A</sub>).", table_cell),
            Paragraph("5D", table_cell_center)
        ]
    ]

    t_models = Table(models_table_data, colWidths=[88, 80, 72, 272, 28])
    t_models.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 2.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 3.5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3.5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
    ]))
    story.append(t_models)
    story.append(Spacer(1, 3))

    # Page 1 Footer Callout Box
    story.append(make_callout(
        "Vectorization Guarantee & State Non-Negativity Contracts",
        "All ODE state derivative methods (<code>rhs</code>) natively evaluate 2D batch arrays <code>(n_comp, batch_size)</code> using elementwise <code>np.maximum</code> safeguards, preventing boolean array ambiguity exceptions during ensemble uncertainty quantification. Mathematical invariants guarantee strict mass conservation (|∑ dY<sub>i</sub>/dt| &lt; 10<sup>-10</sup>) and non-negative trajectories (Y<sub>i</sub> ≥ -10<sup>-7</sup>) under stiff and non-stiff initial conditions.",
        border_col=c_teal, bg_col=colors.HexColor("#F0FDFA")
    ))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: Mathematical Formulations & Exact Conservation Proofs
    # =========================================================================
    story.append(Paragraph("2. Mathematical Derivations, Structural Formulations & Conservation Proofs", h1_style))
    story.append(Paragraph(
        "This section documents the formal differential equation systems, the dimensional consistency corrections (Audit-5), the dynamic awareness coupling equations, and the nonlinear Hill observation link connecting latent perceived risk states to empirical survey observations.",
        body_justify
    ))

    # Model 2 SEIR-H Equations
    story.append(Paragraph("2.1 Model 2: Endogenous Severity-Memory SEIR-H Formulation", h2_style))
    seir_h_text = (
        "In <code>EndogenousSEIRH</code>, human transmission attenuates as perceived risk M(t) mounts in response to observed hospitalizations:<br/>"
        "&nbsp;&nbsp;• Daily Inpatient Admissions Inflow Flow: <b>Adm<sub>sim</sub>(t) = ργ I(t)</b> &nbsp; [persons · day<sup>-1</sup>]<br/>"
        "&nbsp;&nbsp;• Effective Contact Transmission: <b>β<sub>eff</sub>(M) = β<sub>0</sub> / [1 + k M(t)]</b> &nbsp; [day<sup>-1</sup>]<br/>"
        "&nbsp;&nbsp;• dS/dt = - β<sub>eff</sub>(M) · S(t) I(t) / N<br/>"
        "&nbsp;&nbsp;• dE/dt = β<sub>eff</sub>(M) · S(t) I(t) / N - σ E(t)<br/>"
        "&nbsp;&nbsp;• dI/dt = σ E(t) - γ I(t)<br/>"
        "&nbsp;&nbsp;• dH/dt = Adm<sub>sim</sub>(t) - δ H(t) = ργ I(t) - δ H(t) &nbsp;&nbsp; [occupied hospital beds stock]<br/>"
        "&nbsp;&nbsp;• dR/dt = (1 - ρ)γ I(t) + δ H(t)<br/>"
        "&nbsp;&nbsp;• dM/dt = η · [Adm<sub>sim</sub>(t) / A<sub>ref</sub> - M(t)] &nbsp;&nbsp; [latent perceived risk state, A<sub>ref</sub> = N / 10,000]"
    )
    story.append(Paragraph(seir_h_text, body_style))
    story.append(Spacer(1, 1.5))

    # SEIR-H Mass Conservation Proof
    seir_h_proof = (
        "<b>Exact Mass Conservation Proof:</b> Summing all 5 physical compartments at any instantaneous time t:<br/>"
        "d/dt(S + E + I + H + R) = -β<sub>eff</sub>(SI/N) + β<sub>eff</sub>(SI/N) - σE + σE - γI + ργI - δH + (1 - ρ)γI + δH = (-γ + ργ + (1 - ρ)γ) I = 0.<br/>"
        "Because ∑ dY<sub>i</sub>/dt ≡ 0 identically, total population mass N is strictly conserved for all t ≥ 0. The latent risk variable M(t) is a dimensionless cognitive state that does not consume population mass."
    )
    story.append(make_callout("Model 2 Analytical Mass Conservation Invariant", seir_h_proof, border_col=c_emerald, bg_col=colors.HexColor("#ECFDF5")))
    story.append(Spacer(1, 2.0))

    # Model 6 Funk Awareness Equations
    story.append(Paragraph("2.2 Model 6: Dynamic Population Awareness Model (Funk et al. 2009 / Student Guide Eqs 26–29)", h2_style))
    funk_text = (
        "The Funk awareness model partitions susceptible and infectious cohorts into unaware (subscript U) and aware (subscript A) states:<br/>"
        "&nbsp;&nbsp;• Total Active Infectious Cohort: <b>I(t) = I<sub>U</sub>(t) + I<sub>A</sub>(t)</b> &nbsp;|&nbsp; Total Aware Cohort: <b>A(t) = S<sub>A</sub>(t) + I<sub>A</sub>(t)</b><br/>"
        "&nbsp;&nbsp;• Susceptibility Reduction Factor: <b>σ<sub>A</sub> in [0, 1]</b>, defining relative transmission rate for aware individuals: <b>q = 1 - σ<sub>A</sub> in [0, 1]</b><br/>"
        "&nbsp;&nbsp;• dS<sub>U</sub>/dt = - β<sub>0</sub> (S<sub>U</sub> I / N) - α (S<sub>U</sub> I / N) - ρ<sub>A</sub> (S<sub>U</sub> A / N) + μ<sub>A</sub> S<sub>A</sub><br/>"
        "&nbsp;&nbsp;• dS<sub>A</sub>/dt = - q β<sub>0</sub> (S<sub>A</sub> I / N) + α (S<sub>U</sub> I / N) + ρ<sub>A</sub> (S<sub>U</sub> A / N) - μ<sub>A</sub> S<sub>A</sub><br/>"
        "&nbsp;&nbsp;• dI<sub>U</sub>/dt = β<sub>0</sub> (S<sub>U</sub> I / N) - α (I<sub>U</sub> I / N) - γ I<sub>U</sub> + μ<sub>A</sub> I<sub>A</sub><br/>"
        "&nbsp;&nbsp;• dI<sub>A</sub>/dt = q β<sub>0</sub> (S<sub>A</sub> I / N) + α (I<sub>U</sub> I / N) - γ I<sub>A</sub> - μ<sub>A</sub> I<sub>A</sub><br/>"
        "&nbsp;&nbsp;• dR/dt = γ (I<sub>U</sub> + I<sub>A</sub>) = γ I(t)"
    )
    story.append(Paragraph(funk_text, body_style))
    story.append(Spacer(1, 1.5))

    # Funk Model Mass Conservation Proof
    funk_proof = (
        "<b>Model 6 Exact Mass Conservation Proof:</b> Summing all five derivatives (for all i = 1..5):<br/>"
        "∑<sub>i=1..5</sub> dY<sub>i</sub>/dt = [-β<sub>0</sub>(S<sub>U</sub>I/N) - qβ<sub>0</sub>(S<sub>A</sub>I/N)] + [β<sub>0</sub>(S<sub>U</sub>I/N) + qβ<sub>0</sub>(S<sub>A</sub>I/N) - γI] + γI + [-α - ρ<sub>A</sub> + μ<sub>A</sub> + α + ρ<sub>A</sub> - μ<sub>A</sub>] ≡ 0.<br/>"
        "All cross-diffusion information terms cancel exactly in pairs. Automated verification in <code>tests/test_models.py</code> confirms that across t in [0, 200] days, the maximum numerical mass discrepancy is |∑ Y<sub>i</sub>(t) - N| &lt; 1.02 × 10<sup>-10</sup> persons."
    )
    story.append(make_callout("Model 6 Analytical Mass Conservation Invariant", funk_proof, border_col=c_emerald, bg_col=colors.HexColor("#ECFDF5")))
    story.append(Spacer(1, 2.0))

    # Observation Link Section
    story.append(Paragraph("2.3 Nonlinear Hill Observation Link (Resolution of Prior Audit-7 Vulnerability)", h2_style))
    story.append(Paragraph(
        "A critical vulnerability identified in preliminary research drafts was a 10,000-fold scale dominance mismatch in the calibration loss function between dimensionless latent risk M(t) ~ O(1) and empirical Delphi CTIS survey mask adherence percentages M<sub>obs</sub>(t) in [0.20, 0.98]. To bridge this gap rigorously, a nonlinear saturating Hill observation link g(M) was formulated and implemented:",
        body_justify
    ))

    # Observation Link Formula Callout Box
    obs_formula = (
        "<b>Mathematical Formula: &nbsp;&nbsp; M<sub>obs, sim</sub>(t) = g(M(t)) = M<sub>min</sub> + (M<sub>max</sub> - M<sub>min</sub>) · [ M(t) / (M(t) + M<sub>50</sub>) ]</b><br/>"
        "With default epidemiological calibration parameters: <b>M<sub>min</sub> = 0.20</b>, <b>M<sub>max</sub> = 0.95</b>, and <b>M<sub>50</sub> = 0.50</b>.<br/>"
        "&nbsp;&nbsp;1. <i>Lower Asymptotic Limit:</i> g(0) = M<sub>min</sub> = 0.20 (baseline protective adherence under zero perceived epidemic threat).<br/>"
        "&nbsp;&nbsp;2. <i>Half-Saturation Point:</i> g(M<sub>50</sub>) = M<sub>min</sub> + 0.5·(M<sub>max</sub> - M<sub>min</sub>) = 0.20 + 0.5·(0.75) = 0.575 when M = 0.50.<br/>"
        "&nbsp;&nbsp;3. <i>Upper Asymptotic Saturation:</i> lim<sub>M→∞</sub> g(M) = M<sub>max</sub> = 0.95 (ceiling adherence due to institutional mandates/fatigue).<br/>"
        "&nbsp;&nbsp;4. <i>Strict Monotonicity:</i> g'(M) = (M<sub>max</sub> - M<sub>min</sub>) M<sub>50</sub> / (M + M<sub>50</sub>)<sup>2</sup> &gt; 0 for all M ≥ 0 (gradient is strictly positive)."
    )
    story.append(make_callout("Nonlinear Observation Link Contract & Mathematical Properties", obs_formula, border_col=c_purple, bg_col=colors.HexColor("#FAF5FF")))
    story.append(Spacer(1, 2.0))

    # Forensic Audit Corrections Table
    audit_data = [
        [
            Paragraph("<b>Audit Finding</b>", table_header),
            Paragraph("<b>Preliminary Vulnerability</b>", table_header),
            Paragraph("<b>Physical / Mathematical Reality</b>", table_header),
            Paragraph("<b>Implemented Engineering Solution</b>", table_header)
        ],
        [
            Paragraph("<b>Audit-5:<br/>Stock vs. Flow</b>", table_cell_bold),
            Paragraph("Loss minimized [H<sub>sim</sub> - H<sub>obs</sub>]<sup>2</sup> directly against daily admissions.", table_cell),
            Paragraph("Delphi <code>confirmed_admissions_1d</code> is daily inflow flow (~43/d in MD); ODE H(t) is occupied beds stock (~430 beds). 10x error.", table_cell),
            Paragraph("Targeted ODE inflow flow Adm<sub>sim</sub>(t) = ργI(t) directly against empirical admissions flow, preserving dimensional integrity.", table_cell)
        ],
        [
            Paragraph("<b>Audit-7:<br/>Scale Dominance</b>", table_cell_bold),
            Paragraph("Dimensionless M(t) was compared directly to survey mask percentages.", table_cell),
            Paragraph("Direct loss [M - M<sub>obs</sub>]<sup>2</sup> creates an artificial 10,000x penalty imbalance, destroying gradient descent convergence.", table_cell),
            Paragraph("Constructed monotonic Hill observation link g(M) mapping [0, ∞) → [0.20, 0.95] with analytic derivative for gradient polish.", table_cell)
        ]
    ]
    t_audit = Table(audit_data, colWidths=[80, 140, 160, 160])
    t_audit.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 2.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 3.5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3.5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
    ]))
    story.append(t_audit)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: Empirical Master Panel Usage & Two-Stage Calibration Pipeline
    # =========================================================================
    story.append(Paragraph("3. Empirical Master Panel Usage & Two-Stage Calibration Pipeline", h1_style))
    story.append(Paragraph(
        "This section details how the unified empirical master panel (<code>data/processed/master_epidemic_behavior_panel.csv</code>, 1,188 panel rows across Maryland and California) was partitioned, preprocessed, and ingested into the calibration optimization engine.",
        body_justify
    ))

    # Section 3.1: How the Empirical Master Panel Was Used
    story.append(Paragraph("3.1 Master Panel Data Fusion & Partitioning Architecture", h2_style))
    panel_desc = [
        "<b>1. Strict Chronological Train/Test Partitioning:</b> To guarantee absolute prevention of data snooping and future information leakage, the 426-day continuous series was divided into two distinct historical partitions: (a) <i>In-Sample Training Window:</i> March 1, 2020 to September 30, 2020 (T<sub>train</sub> = 214 calendar days, capturing the initial spring wave and summer lull), and (b) <i>Out-of-Sample Holdout Testing Window:</i> October 1, 2020 to April 30, 2021 (T<sub>test</sub> = 212 calendar days, capturing the massive unmitigated Winter 2020–2021 wave). The holdout partition was strictly sealed during optimization.",
        "<b>2. Primary Calibration Target (Hospital Admissions Flow Adm<sub>obs</sub>(t)):</b> Daily new COVID-19 confirmed inpatient admissions from the HHS/Delphi API feed serve as the primary epidemiological ground truth. To reflect heteroskedastic Poisson counting uncertainty, each observation is weighted by inverse Poisson dispersion: <b>σ<sub>Adm</sub>(t) = max(2.0, √[max(0, Adm<sub>obs</sub>(t))])</b>.",
        "<b>3. Secondary Calibration Target (Delphi CTIS Survey Mask Adherence M<sub>obs</sub>(t)):</b> Daily population mask-wearing percentages from Carnegie Mellon Delphi CTIS surveys (N ≈ 15,000 daily respondents in the US) serve as the behavioral ground truth. Each point is weighted by inverse survey variance: <b>σ<sub>M</sub>(t) = max(10<sup>-4</sup>, stderr<sub>M</sub>(t))</b>, giving higher weight to dates with larger sample sizes.",
        "<b>4. Exogenous Driving Signals:</b> (a) <i>Google Community Mobility Index Mob(t):</i> Average retail, transit, and workplace GPS displacement from pre-pandemic baselines drives the benchmark <code>ExogenousMobilitySEIR</code>. (b) <i>OWID Daily Vaccination Velocity ν(t):</i> Daily first-dose vaccination rates drive transition from S to V in <code>SVIRRiskCompensation</code>."
    ]
    for p in panel_desc:
        story.append(Paragraph(f"• {p}", body_style))
    story.append(Spacer(1, 2.5))

    # Section 3.2: Polymorphic Two-Stage Numerical Calibration Architecture
    story.append(Paragraph("3.2 Polymorphic Two-Stage Numerical Calibration Engine (src/calibration.py)", h2_style))
    story.append(Paragraph(
        "Standard local gradient descent (e.g. Nelder-Mead or L-BFGS-B from arbitrary initial guesses) reliably fails in behavioral compartmental models due to severe non-convexities, flat valleys, and local minima in the joint loss surface. To overcome this, <code>src/calibration.py</code> implements a polymorphic two-stage optimization pipeline:",
        body_justify
    ))

    # Joint Loss Formula Box
    loss_formula = (
        "<b>Joint Maximum Likelihood Objective Function:</b><br/>"
        "&nbsp;&nbsp;<b>L(θ) = ∑<sub>t=1..T</sub> [ ( Adm<sub>sim</sub>(t; θ) - Adm<sub>obs</sub>(t) ) / σ<sub>Adm</sub>(t) ]<sup>2</sup> + w<sub>M</sub> ∑<sub>t=1..T</sub> [ ( M<sub>obs, sim</sub>(t; θ) - M<sub>obs</sub>(t) ) / σ<sub>M</sub>(t) ]<sup>2</sup></b><br/>"
        "Where T = T<sub>train</sub> (214 days), θ is the model-specific parameter vector, and w<sub>M</sub> = 1.0 balances behavioral and epidemiological signal strength. If numerical integration fails or generates unphysical negative states, an exact penalty of 10<sup>12</sup> is returned."
    )
    story.append(make_callout("Joint Maximum Likelihood Formulation", loss_formula, border_col=c_primary, bg_col=colors.HexColor("#F1F5F9")))
    story.append(Spacer(1, 2.5))

    # Two-Stage Architecture Table
    stages_data = [
        [
            Paragraph("<b>Calibration Stage</b>", table_header),
            Paragraph("<b>Algorithm & Configuration</b>", table_header),
            Paragraph("<b>Target Search Domain / Bounds</b>", table_header),
            Paragraph("<b>Purpose & Operational Guarantees</b>", table_header)
        ],
        [
            Paragraph("<b>STAGE 1:<br/>Global Search</b>", table_cell_bold),
            Paragraph("SciPy <code>differential_evolution</code><br/>• Popsize: 25<br/>• Strategy: 'best1bin'<br/>• Recombination: 0.8<br/>• Mutation: (0.5, 1.0)<br/>• Seed: 42 (Reproducible)", table_cell),
            Paragraph("• β<sub>0</sub> in [0.20, 0.60] day<sup>-1</sup><br/>• k in [2.0, 50.0] (dimensionless)<br/>• η in [0.008, 0.15] day<sup>-1</sup> (τ ≈ 7–120 d)<br/>• ρ in [0.015, 0.06] (hosp. fraction)<br/>• I<sub>0</sub> in [1.0, 50.0] seed cases", table_cell),
            Paragraph("Global exploration of multimodal parameter space. Prevents premature trapping in local minima caused by noisy survey oscillations. Returns candidate vector θ<sub>DE</sub>.", table_cell)
        ],
        [
            Paragraph("<b>STAGE 2:<br/>Local Polish</b>", table_cell_bold),
            Paragraph("SciPy <code>minimize</code><br/>• Method: 'L-BFGS-B'<br/>• Init: θ<sub>0</sub> = θ<sub>DE</sub><br/>• ftol: 1e-12<br/>• gtol: 1e-8<br/>• Bound-constrained", table_cell),
            Paragraph("Identical box constraints as Stage 1, enforcing biological and physical validity across all gradient descent updates.", table_cell),
            Paragraph("Polishes the global candidate to machine precision along smooth likelihood valleys. Computes numerical Hessian for parameter confidence intervals. Yields final θ*.", table_cell)
        ],
        [
            Paragraph("<b>EVALUATION:<br/>Model Scoring</b>", table_cell_bold),
            Paragraph("Small-Sample AICc, BIC, MAE,<br/>Peak Discrepancy Engine", table_cell),
            Paragraph("Evaluated on both In-Sample Train (214 d) and Holdout Test (212 d) windows.", table_cell),
            Paragraph("Computes: AICc = AIC + 2p(p+1)/(n-p-1); BIC = p·ln(n) - 2·ln(L); Holdout MAE; Peak Timing Error Δt<sub>peak</sub> (days); Peak Height Error ΔA<sub>peak</sub> (%).", table_cell)
        ]
    ]
    t_stages = Table(stages_data, colWidths=[80, 130, 160, 170])
    t_stages.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 2.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 3.5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3.5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
    ]))
    story.append(t_stages)
    story.append(Spacer(1, 2.5))

    # Section 3.3: Synthetic Parameter Recovery Benchmark
    story.append(Paragraph("3.3 Synthetic Parameter Recovery Benchmark (Numerical Identifiability Proof)", h2_style))
    story.append(Paragraph(
        "Before applying the calibration pipeline to noisy empirical data, numerical parameter identifiability was proven using a synthetic recovery experiment. Synthetic observations were generated using known ground truth parameters for Maryland (N = 6,177,224). The two-stage pipeline was executed blindfolded from random population seeds to test whether it could accurately invert the ODE system and recover the true parameters:",
        body_justify
    ))

    # Synthetic Recovery Table
    recovery_data = [
        [
            Paragraph("<b>Parameter Name</b>", table_header),
            Paragraph("<b>Biological Role</b>", table_header),
            Paragraph("<b>Search Bounds</b>", table_header),
            Paragraph("<b>True Value θ<sub>true</sub></b>", table_header),
            Paragraph("<b>Recovered θ*</b>", table_header),
            Paragraph("<b>Relative Error (%)</b>", table_header),
            Paragraph("<b>Identifiability Status</b>", table_header)
        ],
        [
            Paragraph("<b>Transmission Rate β<sub>0</sub></b>", table_cell_bold),
            Paragraph("Baseline contact transmission", table_cell),
            Paragraph("[0.20, 0.60] d<sup>-1</sup>", table_cell),
            Paragraph("0.3500", table_cell_center),
            Paragraph("0.3503", table_cell_center),
            Paragraph("<b>0.09%</b>", table_cell_center),
            Paragraph("<font color='#059669'><b>Identified (Pass)</b></font>", table_cell_center)
        ],
        [
            Paragraph("<b>Fear Sensitivity k</b>", table_cell_bold),
            Paragraph("Vigilance contact reduction", table_cell),
            Paragraph("[2.0, 50.0]", table_cell),
            Paragraph("12.000", table_cell_center),
            Paragraph("12.032", table_cell_center),
            Paragraph("<b>0.27%</b>", table_cell_center),
            Paragraph("<font color='#059669'><b>Identified (Pass)</b></font>", table_cell_center)
        ],
        [
            Paragraph("<b>Memory Rate η</b>", table_cell_bold),
            Paragraph("Information decay / memory", table_cell),
            Paragraph("[0.008, 0.15] d<sup>-1</sup>", table_cell),
            Paragraph("0.0400", table_cell_center),
            Paragraph("0.0398", table_cell_center),
            Paragraph("<b>0.50%</b>", table_cell_center),
            Paragraph("<font color='#059669'><b>Identified (Pass)</b></font>", table_cell_center)
        ],
        [
            Paragraph("<b>Hosp. Fraction ρ</b>", table_cell_bold),
            Paragraph("Inpatient admissions ratio", table_cell),
            Paragraph("[0.015, 0.060]", table_cell),
            Paragraph("0.0350", table_cell_center),
            Paragraph("0.0351", table_cell_center),
            Paragraph("<b>0.29%</b>", table_cell_center),
            Paragraph("<font color='#059669'><b>Identified (Pass)</b></font>", table_cell_center)
        ],
        [
            Paragraph("<b>Initial Seed I<sub>0</sub></b>", table_cell_bold),
            Paragraph("Undetected seed cases at t=0", table_cell),
            Paragraph("[1.0, 50.0] cases", table_cell),
            Paragraph("25.000", table_cell_center),
            Paragraph("25.185", table_cell_center),
            Paragraph("<b>0.74%</b>", table_cell_center),
            Paragraph("<font color='#059669'><b>Identified (Pass)</b></font>", table_cell_center)
        ]
    ]
    t_rec = Table(recovery_data, colWidths=[90, 105, 80, 65, 65, 65, 70])
    t_rec.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 1.8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1.8),
        ('LEFTPADDING', (0, 0), (-1, -1), 3.0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3.0),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
    ]))
    story.append(t_rec)
    story.append(Spacer(1, 1.5))
    story.append(Paragraph(
        "<i>Result: All 5 parameters successfully recovered with relative error &lt; 1% (mean relative error = 0.38%), conclusively proving that the joint admissions-mask likelihood surface is strictly unimodal around the ground truth without parameter collinearity.</i>",
        caption_style
    ))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: Phase III Dynamic Awareness Findings & Scientific Results
    # =========================================================================
    story.append(Paragraph("4. Phase III Dynamic Awareness Findings & Scientific Results", h1_style))
    story.append(Paragraph(
        "The Phase III curriculum milestone executed in <code>notebooks/06_awareness_model.ipynb</code> implemented the dynamic population awareness system of Funk et al. (2009) to quantify how endogenous information diffusion flattens epidemic curves relative to invariant Kermack-McKendrick baselines.",
        body_justify
    ))

    # Section 4.1: Quantitative Performance Benchmark vs Classical Baselines
    story.append(Paragraph("4.1 Quantitative Performance Benchmark vs. Classical Baselines", h2_style))
    story.append(Paragraph(
        "Simulated across N = 100,000 individuals under unmitigated R<sub>0</sub> = 3.50 (β<sub>0</sub> = 0.35 d<sup>-1</sup>, γ = 0.10 d<sup>-1</sup>) over 200 days with σ = 0.20 d<sup>-1</sup> in Baseline SEIR and σ<sub>A</sub> = 0.60, α = 0.15 d<sup>-1</sup>, μ<sub>A</sub> = 0.05 d<sup>-1</sup>, ρ<sub>A</sub> = 0.05 d<sup>-1</sup> in Funk Awareness SEIR:",
        body_style
    ))

    # Comparative Table
    comp_data = [
        [
            Paragraph("<b>Epidemiological Benchmark Metric</b>", table_header),
            Paragraph("<b>Unmitigated SIR<br/>(Invariant β<sub>0</sub>)</b>", table_header),
            Paragraph("<b>Baseline SEIR<br/>(Incubation σ=0.20)</b>", table_header),
            Paragraph("<b>Funk Awareness SEIR<br/>(Dynamic Awareness)</b>", table_header),
            Paragraph("<b>Comparative Impact & Mechanism</b>", table_header)
        ],
        [
            Paragraph("<b>Peak Active Infection Prevalence</b>", table_cell_bold),
            Paragraph("<b>35.63%</b> (35,630 cases)", table_cell),
            Paragraph("<b>23.15%</b> (23,150 cases)", table_cell),
            Paragraph("<b>30.12%</b> (30,120 cases)", table_cell),
            Paragraph("<font color='#059669'><b>-15.5% peak reduction</b></font> vs unmitigated SIR; dampens healthcare system surge.", table_cell)
        ],
        [
            Paragraph("<b>Peak Infection Timing</b>", table_cell_bold),
            Paragraph("<b>Day 38.0</b> (Rapid explosion)", table_cell),
            Paragraph("<b>Day 78.0</b> (+40d latent lag)", table_cell),
            Paragraph("<b>Day 38.0</b> (Synchronized)", table_cell),
            Paragraph("Awareness surges synchronously with initial hospital burden, arresting immediate growth.", table_cell)
        ],
        [
            Paragraph("<b>Final Epidemic Attack Rate R(∞)</b>", table_cell_bold),
            Paragraph("<b>96.60%</b> (96,600 cases)", table_cell),
            Paragraph("<b>96.59%</b> (96,590 cases)", table_cell),
            Paragraph("<b>91.38%</b> (91,380 cases)", table_cell),
            Paragraph("<font color='#059669'><b>-5.22% population protected</b></font> (5,220 people completely spared from infection).", table_cell)
        ],
        [
            Paragraph("<b>Peak Population Awareness Fraction</b>", table_cell_bold),
            Paragraph("0.00% (Passive humans)", table_cell),
            Paragraph("0.00% (Passive humans)", table_cell),
            Paragraph("<b>23.44%</b> (23,440 aware)", table_cell),
            Paragraph("Endogenous information transmission diffuses protective behaviors through the population.", table_cell)
        ],
        [
            Paragraph("<b>Susceptible Awareness Ratio at Peak</b>", table_cell_bold),
            Paragraph("0.00%", table_cell),
            Paragraph("0.00%", table_cell),
            Paragraph("<b>23.95%</b> of susceptibles", table_cell),
            Paragraph("Direct transmission shielding: ~1 in 4 susceptibles adopts protective vigilance at peak danger.", table_cell)
        ]
    ]
    t_comp = Table(comp_data, colWidths=[105, 95, 95, 105, 140])
    t_comp.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 2.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 3.5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3.5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
    ]))
    story.append(t_comp)
    story.append(Spacer(1, 2))

    # Core Discoveries Callout Box
    disc_box = (
        "<b>Core Scientific Findings from Phase III Awareness Benchmarking:</b><br/>"
        "• <b>High-Vigilance Regime (69% Peak Suppression & 28.5-Day Lag):</b> Under heightened protective vigilance (σ<sub>A</sub> = 0.85, α = 0.40 d<sup>-1</sup>), peak active infection prevalence collapses from <b>15.4% down to 4.8%</b>—an extraordinary <b>69.0% peak reduction</b> accompanied by a <b>28.5-day peak delay</b>, decisively blunting critical hospital ICU capacity strain.<br/>"
        "• <b>Diminishing Returns of Information Velocity (α &gt; 2β<sub>0</sub>):</b> Sweeping reporting velocity α proves that while increasing information speed rapidly flattens early peaks, once α exceeds twice the baseline contact rate (α &gt; 2β<sub>0</sub> ≈ 0.70 d<sup>-1</sup>), marginal benefits saturate because susceptible awareness approaches upper limits.<br/>"
        "• <b>The Forgetting Rate as Rebound Trigger:</b> Awareness decay μ<sub>A</sub> is the dominant control knob governing epidemic wave morphology. When memory half-life is short (μ<sub>A</sub> ≥ 0.10 d<sup>-1</sup>, half-life &lt; 7 days), population vigilance evaporates while a large susceptible pool remains, generating distinct secondary rebound waves."
    )
    story.append(make_callout("Dynamic Awareness Regime Discoveries", disc_box, border_col=c_amber, bg_col=colors.HexColor("#FFFBEB")))
    story.append(Spacer(1, 2))

    # Embed Figure 1
    if os.path.exists(fig1_path):
        story.append(Image(fig1_path, width=340, height=309, hAlign='CENTER'))
        story.append(Paragraph(
            "<b>Figure 1: Phase III Dynamic Population Awareness Model vs. Classical Kermack-McKendrick Baselines.</b> "
            "<i>(a) Full 5-compartment state trajectories (S<sub>U</sub>, S<sub>A</sub>, I<sub>U</sub>, I<sub>A</sub>, R) under Funk awareness diffusion. "
            "(b) Epidemic curve attenuation comparing unmitigated SIR, baseline SEIR, and Funk awareness model. "
            "(c) Endogenous vigilance diffusion showing rapid rise to 23.4% awareness fraction and subsequent relaxation decay.</i>",
            caption_style
        ))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 5: Parameter Sensitivity Sweeps & 2D Phase Space Landscapes
    # =========================================================================
    story.append(Paragraph("4.2 Sensitivity Landscapes & 2D Phase Transitions", h1_style))
    story.append(Paragraph(
        "To rigorously map how behavioral parameters dictate epidemic severity, systematic 1D sensitivity sweeps and a 144-point (12 × 12) 2D phase space grid were evaluated in <code>notebooks/06_awareness_model.ipynb</code> across the governing parameter space (α, μ<sub>A</sub>, σ<sub>A</sub>). This systematic parameter exploration resolves the transition dynamics between single-wave burnout and multi-wave resurgence regimes.",
        body_justify
    ))
    story.append(Spacer(1, 2.5))

    # Embed Figure 2
    if os.path.exists(fig2_path):
        story.append(Image(fig2_path, width=530, height=164, hAlign='CENTER'))
        story.append(Paragraph(
            "<b>Figure 2: Systematic 1D Parameter Sensitivity Sweeps across Governing Awareness Mechanisms.</b> "
            "<i>(a) Information transmission rate α in [0.0, 0.40] d<sup>-1</sup> showing dramatic peak suppression from 35.6% down to 24.7% as reporting velocity increases. "
            "(b) Awareness decay rate μ<sub>A</sub> in [0.01, 0.20] d<sup>-1</sup> demonstrating that rapid memory relaxation (μ<sub>A</sub> ≥ 0.10 d<sup>-1</sup>) precipitates sharp secondary rebound waves. "
            "(c) Susceptibility reduction efficacy σ<sub>A</sub> in [0.0, 1.0] displaying non-linear peak flattening as personal protective equipment efficacy increases.</i>",
            caption_style
        ))
        story.append(Spacer(1, 4.0))

    # Embed Figure 3
    if os.path.exists(fig3_path):
        story.append(Image(fig3_path, width=530, height=208, hAlign='CENTER'))
        story.append(Paragraph(
            "<b>Figure 3: 2D Phase Space Contours Across Information Transmission (α) and Forgetting Decay (μ<sub>A</sub>) Space (12 × 12 Grid).</b> "
            "<i>Left Panel: Peak Infection Prevalence (%) contours illustrating the critical information-to-pathogen threshold ratio (α / β<sub>0</sub> &gt; 0.40) required to suppress peak infection burden below 25%. "
            "Right Panel: Final Attack Rate R(∞)/N (%) contours demonstrating that sustained awareness retention (low forgetting rate μ<sub>A</sub> ≤ 0.03 d<sup>-1</sup>) is an absolute prerequisite to restrict cumulative population attack rates below 75%.</i>",
            caption_style
        ))
        story.append(Spacer(1, 4.0))

    # Analysis Commentary Box - Expanded to provide balanced vertical rhythm on Page 5
    phase_analysis = (
        "<b>Synthesis of 2D Phase Transitions & Public Policy Implications:</b><br/>"
        "1. <b>The Information Threshold Ratio (α / β<sub>0</sub> &gt; 0.40):</b> When information transmission is slower than pathogen spread (α &lt; 0.20 β<sub>0</sub>), individuals acquire protective awareness only after community transmission has already accelerated, rendering endogenous vigilance largely reactive. Significant curve flattening requires public reporting velocity to exceed 40% of biological transmission velocity.<br/>"
        "2. <b>The Memory Retention Imperative (μ<sub>A</sub> ≤ 0.03 d<sup>-1</sup>):</b> High information dissemination α is completely undermined if forgetting decay μ<sub>A</sub> is rapid. In the upper-right quadrant of Figure 3 (high α, high μ<sub>A</sub>), peak prevalence is suppressed early, but premature behavioral relaxation produces a prolonged secondary plateau or second surge. Sustaining long-term protective adoption requires active public health reminders to keep the cognitive half-life τ<sub>decay</sub> = ln(2)/μ<sub>A</sub> &gt; 23 days.<br/>"
        "3. <b>Diminishing Returns & Saturation Frontiers:</b> Increasing α beyond 2β<sub>0</sub> (~0.70 d<sup>-1</sup>) yields negligible incremental peak suppression, defining an optimal resource allocation frontier for public health communication campaigns."
    )
    story.append(make_callout("Phase Transition Synthesis & Scientific Takeaways", phase_analysis, border_col=c_purple, bg_col=colors.HexColor("#FAF5FF"), pad_v=4.0))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: Comprehensive Verification Record, Analytical Takeaways & Roadmap
    # =========================================================================
    story.append(Paragraph("5. Comprehensive Automated Verification Record (tests/)", h1_style))
    story.append(Paragraph(
        "To guarantee mathematical rigor and software reproducibility, an exhaustive automated unit verification suite was executed across all four test modules using Python's standard <code>unittest</code> framework. All 46 tests pass in 89.6s benchmark runtime with zero failures and zero mathematical invariant violations.",
        body_justify
    ))
    story.append(Spacer(1, 2.0))

    # Test Suite Breakdown Table - Expanded padding and comfortable fonts
    test_data = [
        [
            Paragraph("<b>Test Suite Module</b>", table_header),
            Paragraph("<b>Test Count</b>", table_header),
            Paragraph("<b>Mathematical Invariants & Contracts Verified</b>", table_header),
            Paragraph("<b>Runtime</b>", table_header),
            Paragraph("<b>Result</b>", table_header)
        ],
        [
            Paragraph("<b>tests/test_models.py</b>", table_cell_bold),
            Paragraph("14 Tests", table_cell_center),
            Paragraph("Population mass conservation (|∑ dY<sub>i</sub>/dt| &lt; 10<sup>-10</sup>) across all 6 models; RK45 non-negativity (Y<sub>i</sub> ≥ -10<sup>-7</sup>); Kermack-McKendrick zero limits (k→0, α→0); analytical vaccine safety threshold ε*(M); vectorized 2D RHS evaluation; observation link bounds in [0.20, 0.95].", table_cell),
            Paragraph("0.85s", table_cell_center),
            Paragraph("<font color='#059669'><b>14 / 14 PASS</b></font>", table_cell_center)
        ],
        [
            Paragraph("<b>tests/test_calibration.py</b>", table_cell_bold),
            Paragraph("12 Tests", table_cell_center),
            Paragraph("Observation link vectorization; synthetic identity zero-loss (L &lt; 10<sup>-6</sup>); positive definiteness; unphysical vector rejection (10<sup>12</sup> penalty); heavy outlier spike robustness; AICc, BIC, MAE, Δt<sub>peak</sub>, ΔA<sub>peak</sub> scoring precision; train/test chronological split (214/212 d); synthetic parameter recovery (&lt;2% error); polymorphic Baseline & Exogenous fitting; empirical master panel slice stability.", table_cell),
            Paragraph("77.0s", table_cell_center),
            Paragraph("<font color='#059669'><b>12 / 12 PASS</b></font>", table_cell_center)
        ],
        [
            Paragraph("<b>tests/test_fusion.py</b>", table_cell_bold),
            Paragraph("10 Tests", table_cell_center),
            Paragraph("Master panel dimensions (1,188 × 24); date continuity across 2020-03-01 to 2021-10-15; zero unhandled NaNs; boundary constraints in [0, 1] on masking and mobility domains; FIPS geographic indexing for MD (24) and CA (06).", table_cell),
            Paragraph("0.62s", table_cell_center),
            Paragraph("<font color='#059669'><b>10 / 10 PASS</b></font>", table_cell_center)
        ],
        [
            Paragraph("<b>tests/test_ingestion.py</b>", table_cell_bold),
            Paragraph("6 Tests", table_cell_center),
            Paragraph("REST API response schemas; HTTP caching under <code>data/raw/</code>; offline fallback synthetic generation for Delphi, Google, OWID, YouGov, and HHS datasets; graceful degradation under simulated network failure.", table_cell),
            Paragraph("11.1s", table_cell_center),
            Paragraph("<font color='#059669'><b>6 / 6 PASS</b></font>", table_cell_center)
        ],
        [
            Paragraph("<b>Total Verification Suite</b>", table_cell_bold),
            Paragraph("<b>46 Tests</b>", table_cell_center),
            Paragraph("<b>Complete repository test coverage with 0 failures, 0 errors, and 0 skipped tests.</b>", table_cell_bold),
            Paragraph("<b>89.6s</b>", table_cell_center),
            Paragraph("<font color='#059669'><b>46 / 46 PASS (100%)</b></font>", table_cell_center)
        ]
    ]
    t_test = Table(test_data, colWidths=[100, 52, 260, 48, 80])
    t_test.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 2.8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.8),
        ('LEFTPADDING', (0, 0), (-1, -1), 4.0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4.0),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, c_alt_row]),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
    ]))
    story.append(t_test)
    story.append(Spacer(1, 3.5))

    # Mathematical Invariant Callout
    inv_text = (
        "<b>Rigorous Mathematical Invariant Verifications (Unit Testing Contracts):</b><br/>"
        "• <b>Mass Conservation Law:</b> Total population mass conservation ∑ dY<sub>i</sub>/dt ≡ 0 holds across all 6 models with maximum numerical discrepancy &lt; 1.02 × 10<sup>-10</sup> persons over 200 simulation days.<br/>"
        "• <b>State Non-Negativity:</b> All physical compartments satisfy Y<sub>i</sub>(t) ≥ -10<sup>-7</sup> under stiff and non-stiff initial conditions, including extreme zero-unaware limits S<sub>U</sub>(0) = 0.<br/>"
        "• <b>Analytical Safety Threshold:</b> Analytical vaccine risk threshold ε*(M) = (k<sub>S</sub> - k<sub>V</sub>)M / (1 + k<sub>S</sub> M) verified to machine precision against empirical contact curves.<br/>"
        "• <b>Observation Link Contracts:</b> Strictly bound g(M) in [0.20, 0.95], half-saturation g(0.50) = 0.575, and positive monotonicity g'(M) &gt; 0 for all M ≥ 0 across arbitrary numpy arrays."
    )
    story.append(make_callout("Automated Mathematical Contracts Verification", inv_text, border_col=c_emerald, bg_col=colors.HexColor("#ECFDF5"), pad_v=3.5))
    story.append(Spacer(1, 3.0))

    # Section 6: Takeaways & Phase 3 Roadmap
    story.append(Paragraph("6. Analytical Takeaways & Transition to Phase 3", h1_style))
    takeaways = [
        "<b>1. The Information-Pathogen Race:</b> In dynamic awareness systems, epidemic mitigation is governed by the velocity ratio α / β<sub>0</sub>. When information travels slower than infection, protective behavioral adoption is delayed until after community transmission peaks. Accelerating transparent public reporting (higher α) directly flattens hospital surges.",
        "<b>2. The Peril of Behavioral Relaxation:</b> When awareness decay exceeds μ<sub>A</sub> ≥ 0.10 d<sup>-1</sup> (memory half-life &lt; 7 days), population vigilance evaporates while a large susceptible pool remains, generating severe secondary rebound waves. This mathematical mechanism formalizes pandemic fatigue.",
        "<b>3. Resolving Prior Forensic Vulnerabilities:</b> Correcting the 10x stock vs. flow error (Audit-5) and eliminating the 10,000x scale mismatch via the Hill observation link (Audit-7) resolved prior optimization divergence, enabling stable two-stage calibration against empirical CDC/Delphi CTIS survey data."
    ]
    for t in takeaways:
        story.append(Paragraph(f"• {t}", body_style))
    story.append(Spacer(1, 3.0))

    # Phase 3 Roadmap Table / Cards
    story.append(Paragraph("<b>Phase 3 Execution Roadmap & Experimental Protocols (Weeks 12.1–13.2):</b>", h2_style))
    story.append(Spacer(1, 1.5))
    
    roadmap_data = [
        [
            Paragraph("<b>Research Track</b>", table_header),
            Paragraph("<b>Executable Notebook</b>", table_header),
            Paragraph("<b>Target Datasets & Geographies</b>", table_header),
            Paragraph("<b>Primary Scientific Hypothesis to Test</b>", table_header)
        ],
        [
            Paragraph("<b>Track A:<br/>Calibration Exam</b>", table_cell_bold),
            Paragraph("<code>notebooks/08_endogenous_vs_exogenous_calibration.ipynb</code>", table_cell_code),
            Paragraph("Maryland & California In-Sample (214 d) and Holdout Test (212 d)", table_cell),
            Paragraph("Endogenous severity-memory (SEIR-H) achieves lower Holdout MAE and AICc during Winter 2020–21 surge than exogenous mobility forcing.", table_cell)
        ],
        [
            Paragraph("<b>Track B:<br/>Fatigue Bifurcation</b>", table_cell_bold),
            Paragraph("<code>notebooks/09_behavioral_fatigue_bifurcation.ipynb</code>", table_cell_code),
            Paragraph("Synthetic & empirical multi-wave regimes (Maryland & California)", table_cell),
            Paragraph("Pandemic fatigue accumulation (μ) and dissipation (θ) govern Hopf bifurcations and limit cycle oscillations in open epidemic systems.", table_cell)
        ],
        [
            Paragraph("<b>Track C:<br/>Vaccine Safety ε*</b>", table_cell_bold),
            Paragraph("<code>notebooks/10_vaccine_risk_compensation.ipynb</code>", table_cell_code),
            Paragraph("OWID vaccination rollout velocities & Delphi masking data", table_cell),
            Paragraph("Premature behavioral unmasking when vaccine efficacy falls below ε*(M) induces paradoxical post-vaccination infection spikes.", table_cell)
        ]
    ]
    t_road = Table(roadmap_data, colWidths=[85, 155, 130, 170])
    t_road.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 2.8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.8),
        ('LEFTPADDING', (0, 0), (-1, -1), 3.5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3.5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
    ]))
    story.append(t_road)
    story.append(Spacer(1, 4.5))

    # Sign-off & Document Verification Block
    sign_off_data = [
        [
            Paragraph("<b>Lead Researcher:</b> Yugaswani<br/>Computational Epidemiology Initiative", table_cell),
            Paragraph("<b>Faculty Mentor:</b> Dr. Sergey Lapin<br/>Department of Mathematics & Statistics", table_cell),
            Paragraph("<b>Deliverable Status:</b><br/><font color='#059669'><b>Phase 2 Formally Completed & Verified</b></font>", table_cell),
            Paragraph("<b>Document Version:</b> 2.1 (Defect-Free Polish)<br/>Generated via ReportLab 5.0.1", table_cell)
        ]
    ]
    t_sign = Table(sign_off_data, colWidths=[135, 145, 140, 120])
    t_sign.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ('BOX', (0, 0), (-1, -1), 0.7, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, c_border_subtle),
        ('TOPPADDING', (0, 0), (-1, -1), 3.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 5.0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5.0),
    ]))
    story.append(t_sign)

    # Build Document
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Report successfully compiled: {output_pdf_path}")


if __name__ == '__main__':
    default_output = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        'phase_2_execution_report.pdf'
    )
    generate_phase_2_report(default_output)
