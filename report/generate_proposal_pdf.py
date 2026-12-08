import os
import sys
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.patches as patches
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
MONO_FONT = 'Courier'

windows_segoe = r'C:\Windows\Fonts\segoeui.ttf'
windows_segoe_b = r'C:\Windows\Fonts\segoeuib.ttf'
windows_segoe_i = r'C:\Windows\Fonts\segoeuii.ttf'
windows_segoe_bi = r'C:\Windows\Fonts\segoeuiz.ttf'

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
        if os.path.exists(r'C:\Windows\Fonts\consola.ttf'):
            pdfmetrics.registerFont(TTFont('Consolas', r'C:\Windows\Fonts\consola.ttf'))
            MONO_FONT = 'Consolas'
    except Exception as e:
        print(f"Font registration fallback: {e}")

# Matplotlib global font configuration
plt.rcParams['font.sans-serif'] = ['Segoe UI', 'DejaVu Sans', 'Arial']
plt.rcParams['font.family'] = 'sans-serif'


# -------------------------------------------------------------------------
# 2. Automated Figure Generation
# -------------------------------------------------------------------------
def generate_figure1_hook(output_path):
    fig, ax = plt.subplots(figsize=(8.5, 2.45), dpi=300)
    t = np.linspace(0, 365, 600)

    # Naive single mountain
    naive = 100 * np.exp(-((t - 110) / 36)**2)

    # Multi-wave reality
    w1 = 48 * np.exp(-((t - 65) / 22)**2)
    w2 = 74 * np.exp(-((t - 195) / 30)**2)
    w3 = 52 * np.exp(-((t - 305) / 26)**2)
    reality = w1 + w2 + w3

    # Plot curves
    ax.plot(t, naive, color='#DC2626', linestyle='--', linewidth=2.0,
            label='Standard 2020 Model: Single Mountain (Assumes Passive Humans)')
    ax.plot(t, reality, color='#0284C7', linewidth=2.5,
            label='Real-World Reality: Multi-Wave Roller-Coaster (Adaptive Human Behavior)')
    ax.fill_between(t, reality, color='#E0F2FE', alpha=0.55)

    # Naive Prediction Box (centered at x=110, y=125, clear of legend)
    ax.annotate('Naive Prediction:\nPeak at day 110 & permanent end\n(Zero adaptive behavior assumed)',
                xy=(110, 100), xytext=(110, 126),
                arrowprops=dict(arrowstyle='->', lw=1.2, color='#DC2626'),
                fontsize=6.8, fontweight='bold', color='#991B1B', ha='center',
                bbox=dict(boxstyle='round,pad=0.25', facecolor='#FEF2F2', edgecolor='#FECACA', lw=0.8))

    # Annotation 1 (Wave 1: centered at x=65, y=75, completely clear of y-axis)
    ax.annotate('1. Hospitals fill -> Fear surges\nPeople mask & stay home\nWave 1 arrested early',
                xy=(65, 48), xytext=(65, 75),
                arrowprops=dict(arrowstyle='->', lw=1.2, color='#0284C7'),
                fontsize=6.8, fontweight='bold', color='#0369A1', ha='center',
                bbox=dict(boxstyle='round,pad=0.25', facecolor='#F0F9FF', edgecolor='#BAE6FD', lw=0.8))

    # Annotation 2 (Wave 2: centered at x=195, y=98, below red dashed line)
    ax.annotate('2. Cases drop -> Fear relaxes\nFatigue mounts -> Wave 2 rebound',
                xy=(195, 74), xytext=(195, 98),
                arrowprops=dict(arrowstyle='->', lw=1.2, color='#0284C7'),
                fontsize=6.8, fontweight='bold', color='#0369A1', ha='center',
                bbox=dict(boxstyle='round,pad=0.25', facecolor='#F0F9FF', edgecolor='#BAE6FD', lw=0.8))

    # Annotation 3 (Wave 3: centered at x=305, y=76, below legend)
    ax.annotate('3. Vaccines arrive -> People feel safe\nRisk compensation triggers Wave 3',
                xy=(305, 52), xytext=(305, 76),
                arrowprops=dict(arrowstyle='->', lw=1.2, color='#D97706'),
                fontsize=6.8, fontweight='bold', color='#B45309', ha='center',
                bbox=dict(boxstyle='round,pad=0.25', facecolor='#FFFBEB', edgecolor='#FDE68A', lw=0.8))

    ax.set_title('Why Epidemic Forecasts Failed: The Single Mountain vs. The Multi-Wave Reality',
                 fontsize=9.8, fontweight='bold', color='#0F2942', pad=10)
    ax.set_xlabel('Days Since Initial Outbreak (2020–2021)', fontsize=8, fontweight='bold', color='#334155')
    ax.set_ylabel('Infections & Hospital Admissions', fontsize=8, fontweight='bold', color='#334155')
    ax.set_xlim(0, 365)
    ax.set_ylim(0, 152)
    ax.tick_params(axis='both', which='major', labelsize=7.5)
    ax.legend(loc='upper right', frameon=True, fontsize=6.8, facecolor='#FFFFFF', edgecolor='#CBD5E1', framealpha=0.95)
    ax.grid(True, linestyle=':', alpha=0.5, color='#94A3B8')

    plt.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close(fig)


def generate_figure2_pipeline(output_path):
    fig, ax = plt.subplots(figsize=(8.5, 2.05), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 26)
    ax.axis('off')

    def draw_step_clean(x, y, w, h, stage_num, title, subtitle, bullets, bg_col, border_col, title_col):
        box = patches.FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.2,rounding_size=1.2',
                                     facecolor=bg_col, edgecolor=border_col, linewidth=1.3)
        ax.add_patch(box)

        # Header banner
        header_rect = patches.FancyBboxPatch((x + 1.2, y + h - 5.8), w - 2.4, 4.8,
                                             boxstyle='round,pad=0.1,rounding_size=0.8',
                                             facecolor=border_col, edgecolor='none')
        ax.add_patch(header_rect)
        ax.text(x + w/2, y + h - 3.4, f'{stage_num}: {title}',
                ha='center', va='center', fontsize=7.6, fontweight='bold', color='white')

        cur_y = y + h - 8.4
        ax.text(x + w/2, cur_y, subtitle, ha='center', va='center', fontsize=6.8, fontstyle='italic', fontweight='bold', color=title_col)

        cur_y -= 4.2
        for b in bullets:
            ax.text(x + 2.5, cur_y, '• ' + b, ha='left', va='center', fontsize=6.3, color='#1E293B')
            cur_y -= 3.7

    # Stage 1
    draw_step_clean(1, 1, 30, 24, 'STAGE 1', 'Clean & Match', 'Empirical Data Fusion',
                    ['Merge CDC admissions with surveys',
                     'Delphi Masking & YouGov Fatigue (MD, CA)',
                     'Splice schema breaks into 21-mo series'],
                    '#F0F9FF', '#0284C7', '#0369A1')

    # Arrow 1 -> 2
    ax.annotate('', xy=(34.3, 13), xytext=(31.7, 13),
                arrowprops=dict(arrowstyle='->', lw=2.2, color='#0284C7'))

    # Stage 2
    draw_step_clean(35, 1, 30, 24, 'STAGE 2', 'Tune the Dials', 'Numerical Calibration',
                    ['Feed initial 6 months into ODE equations',
                     'Tune Fear Sensitivity (k) & Memory (τ)',
                     'Optimization: L-BFGS-B & Nelder-Mead'],
                    '#F5F3FF', '#7C3AED', '#5B21B6')

    # Arrow 2 -> 3
    ax.annotate('', xy=(68.3, 13), xytext=(65.7, 13),
                arrowprops=dict(arrowstyle='->', lw=2.2, color='#7C3AED'))

    # Stage 3
    draw_step_clean(69, 1, 30, 24, 'STAGE 3', 'Blindfolded Exam', 'Out-of-Sample Forecasting',
                    ['Conceal subsequent 6-month winter wave',
                     'Challenge model to predict wave rebound',
                     'Benchmark error vs Google Mobility (AIC/MAE)'],
                    '#ECFDF5', '#059669', '#065F46')

    plt.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close(fig)


# -------------------------------------------------------------------------
# 3. Two-Pass Canvas for Accurate 'Page X of Y' & Running Headers/Footers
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
        self.setFont(MAIN_FONT, 8)
        self.setFillColor(colors.HexColor("#64748B"))

        # Running Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(40, 755, "RESEARCH PROPOSAL: WHEN HUMANS FIGHT BACK")
            self.drawRightString(572, 755, "BEHAVIORAL EPIDEMIC MODELING")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.6)
            self.line(40, 748, 572, 748)

        # Running Footer (all pages)
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(40, 42, 572, 42)

        self.drawString(40, 30, "Confidential — Behavioral Epidemic Research Proposal | Yugaswani")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(572, 30, page_str)
        self.restoreState()


# -------------------------------------------------------------------------
# 4. Main Document Construction
# -------------------------------------------------------------------------
def create_proposal_pdf(output_path):
    report_dir = os.path.dirname(os.path.abspath(output_path))
    fig_dir = os.path.join(report_dir, "figures")
    os.makedirs(fig_dir, exist_ok=True)

    fig1_path = os.path.join(fig_dir, "fig1_hook_mountain_vs_reality.png")
    fig2_path = os.path.join(fig_dir, "fig2_three_step_pipeline.png")

    generate_figure1_hook(fig1_path)
    generate_figure2_pipeline(fig2_path)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=40,
        rightMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    # Palette
    c_primary = colors.HexColor("#0F2942")     # Deep Oxford Navy
    c_secondary = colors.HexColor("#0284C7")   # Cerulean Blue
    c_teal = colors.HexColor("#0D9488")        # Teal Accent
    c_emerald = colors.HexColor("#059669")     # Emerald Green Accent
    c_amber = colors.HexColor("#D97706")       # Warm Amber Accent
    c_purple = colors.HexColor("#7C3AED")      # Royal Purple Accent
    c_dark = colors.HexColor("#1E293B")        # Slate 800
    c_muted = colors.HexColor("#64748B")       # Slate 500
    c_light = colors.HexColor("#F8FAFC")       # Slate 50
    c_alt_row = colors.HexColor("#F1F5F9")     # Slate 100
    c_border = colors.HexColor("#CBD5E1")      # Slate 300

    # Typography & Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=16.0,
        leading=20.0,
        textColor=c_primary,
        alignment=TA_LEFT,
        spaceAfter=2
    )

    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=9.5,
        leading=13.5,
        textColor=c_secondary,
        alignment=TA_LEFT,
        spaceAfter=5
    )

    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=10.5,
        leading=14.0,
        textColor=c_primary,
        spaceBefore=5,
        spaceAfter=3.0,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=8.4,
        leading=11.8,
        textColor=c_dark,
        alignment=TA_LEFT,
        spaceAfter=4.0
    )

    body_justify = ParagraphStyle(
        'BodyJustify',
        parent=body_style,
        alignment=TA_JUSTIFY
    )

    callout_title = ParagraphStyle(
        'CalloutTitle',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=8.6,
        leading=12.0,
        textColor=c_primary,
        spaceAfter=2.0
    )

    callout_body = ParagraphStyle(
        'CalloutBody',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=7.8,
        leading=10.8,
        textColor=c_dark,
        spaceAfter=2.0
    )

    table_header = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=7.8,
        leading=10.0,
        textColor=colors.white,
        alignment=TA_LEFT
    )

    table_cell = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=7.6,
        leading=10.2,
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
        fontSize=7.0,
        leading=9.2,
        textColor=colors.HexColor("#0369A1")
    )

    badge_style = ParagraphStyle(
        'BadgeStyle',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=7.4,
        leading=9.8,
        textColor=c_purple
    )

    ref_style = ParagraphStyle(
        'RefStyle',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=7.2,
        leading=9.6,
        textColor=c_dark,
        spaceAfter=2.0
    )

    story = []

    # =========================================================================
    # PAGE 1: THE HOOK & THE PROBLEM
    # =========================================================================
    top_bar_data = [
        [
            Paragraph("<b>RESEARCH PROPOSAL</b> &nbsp;|&nbsp; <font color='#0D9488'><b>APPLIED MATHEMATICAL EPIDEMIOLOGY</b></font>",
                      ParagraphStyle('TopTag', fontName=MAIN_BOLD, fontSize=8.2, leading=10.5, textColor=c_primary)),
            Paragraph("<b>Academic Year:</b> 2026–2027 &nbsp;|&nbsp; <b>Status:</b> Ready for Review &amp; Execution",
                      ParagraphStyle('TopRight', fontName=MAIN_FONT, fontSize=8.0, leading=10.5, textColor=c_muted, alignment=TA_RIGHT))
        ]
    ]
    t_top = Table(top_bar_data, colWidths=[270, 262])
    t_top.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(t_top)
    story.append(Spacer(1, 3))

    story.append(Paragraph("When Humans Fight Back: Why Epidemic Forecasts Fail", title_style))
    story.append(Paragraph("How Human Adaptive Behavior Explains Recurrent Pandemic Waves and Reshapes Public Health Science", subtitle_style))

    # Metadata Strip
    meta_data = [
        [
            Paragraph("<b>Author / Presenter:</b> Yugaswani", table_cell),
            Paragraph("<b>Core Focus:</b> Nonlinear Dynamics &amp; Human Feedback", table_cell),
            Paragraph("<b>Repository:</b> <code>behavioral-epidemic-project</code>", table_cell_code)
        ]
    ]
    t_meta = Table(meta_data, colWidths=[150, 222, 160])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_alt_row),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 5))

    # Section 1: The Hook
    story.append(Paragraph("1. The Hook: Why 2020 Epidemic Forecasts Failed", h1_style))
    story.append(Paragraph(
        "When COVID-19 struck in 2020, governments and public health agencies around the world turned to mathematical models to predict when the virus would peak and fade. Almost all standard epidemiological models (such as the classical Kermack–McKendrick SIR and SEIR frameworks) predicted a <b>single catastrophic mountain</b>: infections would rapidly explode, reach a towering peak, and then die down permanently once enough people caught the virus.",
        body_justify
    ))
    story.append(Paragraph(
        "<b>That is not what happened.</b> Instead, nearly every state and country experienced a dizzying <b>roller-coaster of repeated waves</b>—wave two, wave three, and wave four. Traditional epidemic models failed because they make one fatal assumption: <b>they treat human beings like passive billiard balls</b> bouncing randomly in a room. But humans are not inanimate particles. When news headlines show ICUs filling up and sirens multiplying, people alter their behavior: we put on masks, cancel dinners, and stay home. And when cases fall, vigilance relaxes and people venture back out. Human psychology acts as an active, internal thermostat. This research project remodels epidemic science by embedding human behavior directly into the equations.",
        body_justify
    ))
    story.append(Spacer(1, 4))

    # Figure 1: Hook Comparison Chart
    story.append(Image(fig1_path, width=532, height=148))
    story.append(Spacer(1, 6))

    # Conceptual Paradigm Shift: Traditional vs. Behavioral Table
    paradigm_data = [
        [
            Paragraph("The Flawed Traditional View (Passive Billiard Balls)", ParagraphStyle('PT1', fontName=MAIN_BOLD, fontSize=8.0, textColor=colors.HexColor("#991B1B"))),
            Paragraph("The Behavioral Reality (Adaptive Human Thermostats)", ParagraphStyle('PT2', fontName=MAIN_BOLD, fontSize=8.0, textColor=colors.HexColor("#0369A1")))
        ],
        [
            Paragraph("• Assumes constant contact rates (&beta; = const) or crude external mobility.<br/>"
                      "• Treats people as passive particles bumping randomly in a sealed room.<br/>"
                      "• Predicts a single massive outbreak peak ending in herd immunity.<br/>"
                      "• Completely misses secondary and tertiary resurgence waves.", table_cell),
            Paragraph("• Incorporates dynamic risk-dependent transmission: &beta;(<i>M</i>) = &beta;<sub>0</sub> / (1 + <i>k &middot; M</i>).<br/>"
                      "• Citizens proactively mask, isolate, and cancel gatherings as ICUs fill.<br/>"
                      "• Naturally generates recurrent multi-wave oscillations via memory delay (&tau;).<br/>"
                      "• Accounts for behavioral fatigue (<i>F</i>) and vaccine risk compensation (&epsilon;*).", table_cell)
        ]
    ]
    t_paradigm = Table(paradigm_data, colWidths=[266, 266])
    t_paradigm.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#FEF2F2")),
        ('BACKGROUND', (1, 0), (1, -1), colors.HexColor("#F0F9FF")),
        ('BOX', (0, 0), (0, -1), 0.6, colors.HexColor("#FECACA")),
        ('BOX', (1, 0), (1, -1), 0.6, colors.HexColor("#BAE6FD")),
        ('TOPPADDING', (0, 0), (-1, -1), 4.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_paradigm)
    story.append(Spacer(1, 5))

    # Core Project Objectives Card
    obj_content = [
        Paragraph("<b>Core Research Objectives &amp; Scope</b>", callout_title),
        Paragraph("<b>1. Ground Dynamic Behavioral Feedback in Empirical Data:</b> Fuse daily CDC hospitalizations with CMU Delphi mask surveys and YouGov fatigue metrics across 21 continuous months in Maryland and California.", callout_body),
        Paragraph("<b>2. Uncover the Mathematical Tipping Points (Bifurcations):</b> Prove analytically and numerically how perceived-risk memory delay (&tau;) and cumulative burnout (<i>F</i>) destabilize endemic equilibria into recurrent waves.", callout_body),
        Paragraph("<b>3. Formulate Vaccine Risk-Compensation Safety Thresholds:</b> Calculate the exact analytical efficacy-contact threshold (&epsilon;*) required to guarantee that vaccine rollout prevents hospital surges rather than provoking them.", callout_body),
    ]
    t_obj = Table([[obj_content]], colWidths=[532])
    t_obj.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_teal),
        ('TOPPADDING', (0, 0), (-1, -1), 4.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_obj)

    # Page 1 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: THE JARGON BUSTER & THE 3 CORE RESEARCH IDEAS
    # =========================================================================
    story.append(Paragraph("2. Plain-English Glossary: The 'Jargon Buster'", h1_style))
    story.append(Paragraph(
        "Epidemiological mathematics is filled with intimidating technical terms. Below, we translate every core concept into everyday language and intuitive analogies:",
        body_style
    ))
    story.append(Spacer(1, 2))

    # Jargon Buster Table
    # Widths: [108, 88, 196, 140] = 532 pt
    glossary_data = [
        [
            Paragraph("Technical Term", table_header),
            Paragraph("Sounds Like", table_header),
            Paragraph("What It Actually Means (Plain English)", table_header),
            Paragraph("Everyday Analogy", table_header)
        ],
        [
            Paragraph("<b>Compartmental Model<br/>(SIR / SEIR)</b>", table_cell_bold),
            Paragraph("<i>A complex medical device.</i>", table_cell),
            Paragraph("A mathematical sorting hat that partitions a population into boxes: <b>S</b>usceptible (can catch it), <b>E</b>xposed (carrying it), <b>I</b>nfectious (spreading it), and <b>R</b>ecovered (immune).", table_cell),
            Paragraph("<font color='#0284C7'><b>Video Game Lobby:</b></font><br/>Sorting players into 'Alive', 'Injured', and 'Safe' rooms.", badge_style)
        ],
        [
            Paragraph("<b>Endogenous<br/>Feedback</b>", table_cell_bold),
            Paragraph("<i>Something internal in biology.</i>", table_cell),
            Paragraph("<b>Inside-out reaction</b>. People change their behavior autonomously because of what they see happening around them, without requiring government decrees or lockdown mandates.", table_cell),
            Paragraph("<font color='#0D9488'><b>A Smart Thermostat:</b></font><br/>When the room overheats, AC turns on automatically. When cool, it stops.", badge_style)
        ],
        [
            Paragraph("<b>Exogenous<br/>Forcing</b>", table_cell_bold),
            Paragraph("<i>Outer space physics.</i>", table_cell),
            Paragraph("<b>Outside-in control</b>. Forcing a model from the outside (e.g. feeding raw cell-phone GPS tracking numbers into the computer) to dictate how much people moved.", table_cell),
            Paragraph("<font color='#D97706'><b>Manual AC Knob:</b></font><br/>Twisting the air conditioner knob up and down with your hand every hour.", badge_style)
        ],
        [
            Paragraph("<b>Bifurcation</b>", table_cell_bold),
            Paragraph("<i>A fork in a river.</i>", table_cell),
            Paragraph("A <b>mathematical tipping point</b>. A moment where a tiny change in human behavior completely changes the outcome—flipping the system from a single wave into continuous oscillations.", table_cell),
            Paragraph("<font color='#7C3AED'><b>Freezing Point:</b></font><br/>Liquid water abruptly turning into rock-hard ice at exactly 0°C.", badge_style)
        ],
        [
            Paragraph("<b>Risk Compensation<br/>(Disinhibition)</b>", table_cell_bold),
            Paragraph("<i>Insurance policy jargon.</i>", table_cell),
            Paragraph("<b>The Seatbelt Effect</b>. When people feel protected, they take bigger risks (e.g. after getting vaccinated, individuals attend crowded parties because they feel invincible).", table_cell),
            Paragraph("<font color='#DC2626'><b>Airbag Driving:</b></font><br/>Driving faster and closer to cars because your car has airbags and ABS.", badge_style)
        ],
        [
            Paragraph("<b>Perceived-Risk<br/>Memory (&tau; = &eta;<sup>&minus;1</sup>)</b>", table_cell_bold),
            Paragraph("<i>Medical memory loss.</i>", table_cell),
            Paragraph("<b>How long fear lingers</b>. People do not forget risk the second cases drop. It takes weeks for public anxiety to relax and for normal social routines to resume.", table_cell),
            Paragraph("<font color='#0284C7'><b>Earthquake Relief:</b></font><br/>Staying alert and sleeping lightly for days after an initial tremor.", badge_style)
        ],
        [
            Paragraph("<b>Behavioral<br/>Fatigue (<i>F</i>)</b>", table_cell_bold),
            Paragraph("<i>Being tired after work.</i>", table_cell),
            Paragraph("<b>Pandemic Burnout</b>. Even if the virus is still actively spreading, people simply get exhausted from wearing masks and staying home, so compliance erodes over time.", table_cell),
            Paragraph("<font color='#D97706'><b>A Strict Diet:</b></font><br/>Sticking strictly for 2 months, but willpower runs out and you eat cake.", badge_style)
        ]
    ]

    t_glossary = Table(glossary_data, colWidths=[108, 88, 196, 140])
    t_glossary.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 3.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 5.0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5.0),
    ]))
    story.append(t_glossary)
    story.append(Spacer(1, 6))

    # Section 3: The 3 Core Research Ideas
    story.append(Paragraph("3. The Three Core Research Ideas &amp; Intuitive Analogies", h1_style))
    story.append(Spacer(1, 2))

    # Idea 1 Box
    i1_content = [
        Paragraph("<b>Idea 1: The 'Thermostat' Model (Memory vs. Mobility)</b>", callout_title),
        Paragraph("<b>The Core Question:</b> Can an internal 'fear-and-memory' feedback loop predict disease waves better than blindly feeding cell-phone mobility data into a computer?", callout_body),
        Paragraph("<b>The Everyday Analogy:</b> Cell-phone GPS tracking tells you <i>where</i> people walked, but it cannot tell you <i>if</i> they wore masks or <i>why</i> they stayed home. After the first 100 days of COVID-19, mobility ceased to predict infection spread. Internal risk perception—where transmission &beta;(<i>M</i>) = &beta;<sub>0</sub> / (1 + <i>k &middot; M</i>) drops as hospital admissions <i>H</i> rise—explains the data with far higher accuracy and fewer arbitrary knobs.", callout_body)
    ]
    t_i1 = Table([[i1_content]], colWidths=[532])
    t_i1.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_secondary),
        ('TOPPADDING', (0, 0), (-1, -1), 4.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_i1)
    story.append(Spacer(1, 5))

    # Idea 2 Box
    i2_content = [
        Paragraph("<b>Idea 2: The 'Burnout' Factor (Why Waves Bounce Back &amp; Bifurcations)</b>", callout_title),
        Paragraph("<b>The Core Question:</b> Exactly how much fear (<i>k</i>), memory delay (&tau;), and pandemic burnout (<i>F</i>) are needed to spark a second or third wave?", callout_body),
        Paragraph("<b>The Mathematical Finding:</b> A second wave can <b>only</b> happen if public fear arrests the first wave early—leaving plenty of vulnerable people behind—and then fear evaporates before true herd immunity is reached. When cumulative fatigue accumulates (<i>dF/dt</i> = &mu;<i>M</i> &minus; &theta;<i>F</i>), protective adherence discounts to <i>k &middot; e</i><sup>&minus;&lambda;<i>F</i></sup>, sparking autonomous rebound waves without any external policy change.", callout_body)
    ]
    t_i2 = Table([[i2_content]], colWidths=[532])
    t_i2.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_teal),
        ('TOPPADDING', (0, 0), (-1, -1), 4.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_i2)
    story.append(Spacer(1, 5))

    # Idea 3 Box
    i3_content = [
        Paragraph("<b>Idea 3: The 'Seatbelt Paradox' of Vaccines (Risk Compensation)</b>", callout_title),
        Paragraph("<b>The Core Question:</b> Can a vaccine campaign accidentally cause a bigger outbreak if vaccinated people stop taking precautions too quickly?", callout_body),
        Paragraph("<b>The Intuitive Insight:</b> If a vaccine is 70% effective against infection, but vaccinated individuals double their social contacts because they feel totally safe (the seatbelt effect), total community infections can actually <i>increase</i>. This project calculates the exact analytical safety threshold (&epsilon;*) required to guarantee that vaccine rollout saves lives instead of triggering an accidental rebound surge.", callout_body)
    ]
    t_i3 = Table([[i3_content]], colWidths=[532])
    t_i3.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_amber),
        ('TOPPADDING', (0, 0), (-1, -1), 4.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_i3)

    # Page 2 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: THE 5 REAL-WORLD DATASETS & THE 3-STEP PIPELINE
    # =========================================================================
    story.append(Paragraph("4. Grounded in Reality: The 5 Real-World Datasets", h1_style))
    story.append(Paragraph(
        "We are not merely running theoretical computer simulations; our mathematical framework is directly calibrated, trained, and validated against five massive, publicly verified real-world datasets:",
        body_style
    ))
    story.append(Spacer(1, 2))

    # 5 Datasets Table
    # Widths: [115, 135, 155, 127] = 532 pt
    datasets_table_data = [
        [
            Paragraph("Dataset &amp; Source", table_header),
            Paragraph("Primary Signals &amp; Span", table_header),
            Paragraph("Role in This Research", table_header),
            Paragraph("Plain-English Value", table_header)
        ],
        [
            Paragraph("<b>CMU Delphi COVIDcast</b><br/>Carnegie Mellon &amp; Meta<br/><font color='#64748B'>Public REST API Endpoint</font>", table_cell_bold),
            Paragraph("<code>smoothed_wwearing_mask</code><br/><code>confirmed_admissions_covid_1d</code><br/><font color='#64748B'>Sep 2020 &ndash; Jun 2022 (Daily state)</font>", table_cell_code),
            Paragraph("Direct ground truth for daily mask-wearing percentages and COVID hospitalizations. Calibrates fear sensitivity (<i>k</i>) and memory duration (&tau;) in Maryland and California.", table_cell),
            Paragraph("Tells us exactly when citizens put on masks as ICUs filled.", table_cell)
        ],
        [
            Paragraph("<b>YouGov Tracker</b><br/>Imperial College London<br/><font color='#64748B'>Open GitHub CSV Series</font>", table_cell_bold),
            Paragraph("<code>i12_health_1</code> (mask adherence)<br/><code>i12_health_6</code> (crowd avoidance)<br/><code>i1_health</code> (isolation fatigue)<br/><font color='#64748B'>Multi-month longitudinal surveys</font>", table_cell_code),
            Paragraph("Surveys tracking individual-level adherence decay, self-reported fatigue, and risk perception across prolonged interventions.", table_cell),
            Paragraph("Measures when citizens felt 'pandemic burnout' &amp; gave up.", table_cell)
        ],
        [
            Paragraph("<b>Oxford Policy Tracker</b><br/>Blavatnik School, Oxford<br/><font color='#64748B'>OxCGRT Open Dataset</font>", table_cell_bold),
            Paragraph("<code>StringencyIndex_Average</code><br/>School/workplace closure indices<br/><font color='#64748B'>Daily indices across 180+ countries</font>", table_cell_code),
            Paragraph("Disentangles mandatory legal restrictions from voluntary behavioral adaptations in the population.", table_cell),
            Paragraph("Separates government laws from voluntary caution.", table_cell)
        ],
        [
            Paragraph("<b>Google Mobility Reports</b><br/>Google LLC Reports<br/><font color='#64748B'>COVID-19 Community Mobility</font>", table_cell_bold),
            Paragraph("GPS % changes to retail, grocery, transit, workplaces, &amp; residences<br/><font color='#64748B'>Daily county/state trajectories</font>", table_cell_code),
            Paragraph("Serves as the exogenous benchmark comparator: &beta;(<i>t</i>) = &beta;<sub>0</sub>(1 + &alpha;&middot;Mob(<i>t</i>)) to test against our endogenous memory model.", table_cell),
            Paragraph("Shows why GPS foot-traffic fails to predict wave rebounds.", table_cell)
        ],
        [
            Paragraph("<b>Our World in Data (OWID)</b><br/>Oxford Martin School<br/><font color='#64748B'>Global Unified Repository</font>", table_cell_bold),
            Paragraph("<code>new_cases_smoothed</code>, <code>hosp_patients</code><br/><code>people_vaccinated_per_hundred</code><br/><font color='#64748B'>Daily verified state/national data</font>", table_cell_code),
            Paragraph("Epidemiological baseline for state case curves, ICU demand, and vaccination rollout rates (&nu;) for risk-compensation testing.", table_cell),
            Paragraph("Ground-truth case counts &amp; vaccine delivery speed.", table_cell)
        ]
    ]

    t_datasets = Table(datasets_table_data, colWidths=[115, 135, 155, 127])
    t_datasets.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 3.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 5.0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5.0),
    ]))
    story.append(t_datasets)
    story.append(Spacer(1, 6))

    # Section 5: The 3-Step Pipeline
    story.append(Paragraph("5. What We Will Do With the Data: The 3-Step Scientific Pipeline", h1_style))
    story.append(Paragraph(
        "To convert raw observational data into verified predictive science, we deploy a rigorous, transparent three-stage methodology:",
        body_style
    ))
    story.append(Spacer(1, 2))

    # Figure 2: Pipeline
    story.append(Image(fig2_path, width=532, height=128))
    story.append(Spacer(1, 5))

    # Pipeline Detail Grid
    p1_content = [
        Paragraph("<b>Stage 1: Clean &amp; Match (Data Fusion)</b>", ParagraphStyle('PH1', fontName=MAIN_BOLD, fontSize=8.0, textColor=c_primary)),
        Paragraph("We merge daily hospital admissions from CDC/Delphi with real citizen survey responses (mask-wearing &amp; crowd avoidance) from the same states (Maryland benchmark and California generalization) to observe how fear tracked hospital surges in real time. We resolve schema breaks by splicing Delphi's 7-day smoothed indicators into an unbroken 21-month trajectory.", ParagraphStyle('PB1', fontName=MAIN_FONT, fontSize=7.4, leading=10.0, textColor=c_dark))
    ]
    p2_content = [
        Paragraph("<b>Stage 2: Tune the Dials (Calibration)</b>", ParagraphStyle('PH2', fontName=MAIN_BOLD, fontSize=8.0, textColor=c_purple)),
        Paragraph("We feed the first 6 months of pandemic data into our behavioral differential equations. Optimization algorithms (L-BFGS-B and Nelder-Mead) automatically adjust the parameter 'dials'—how strong fear is (<i>k</i>) and how long memory lasts (&tau;)—until the simulated waves closely match historical hospital admissions.", ParagraphStyle('PB2', fontName=MAIN_FONT, fontSize=7.4, leading=10.0, textColor=c_dark))
    ]
    p3_content = [
        Paragraph("<b>Stage 3: Blindfolded Exam (Forecast)</b>", ParagraphStyle('PH3', fontName=MAIN_BOLD, fontSize=8.0, textColor=c_emerald)),
        Paragraph("Once tuned, we give the model a blind exam: we conceal the subsequent 6 months of data (the winter surge) and challenge the model to predict the upcoming wave without peeking. We benchmark its prediction error (MAE, AIC, BIC) directly against traditional Google mobility models.", ParagraphStyle('PB3', fontName=MAIN_FONT, fontSize=7.4, leading=10.0, textColor=c_dark))
    ]

    t_pipe_details = Table([[p1_content, p2_content, p3_content]], colWidths=[174, 179, 179])
    t_pipe_details.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 4.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_pipe_details)
    story.append(Spacer(1, 5))

    # Empirical Rigor Card
    emp_content = [
        Paragraph("<b>Empirical Rigor: Cross-Validation &amp; Dual-State Benchmarking</b>", callout_title),
        Paragraph("To guarantee reproducibility and prevent overfitting, calibration is performed on <b>Maryland</b> (a state with early strict mandates and comprehensive survey tracking) and independently cross-validated on <b>California</b> (a demographically diverse, multi-climatic state). Models that pass this blindfolded holdout exam prove that behavioral feedback is a universal mechanistic driver of disease waves, rather than a regional artifact.", callout_body)
    ]
    t_emp = Table([[emp_content]], colWidths=[532])
    t_emp.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_teal),
        ('TOPPADDING', (0, 0), (-1, -1), 4.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_emp)

    # Page 3 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: PROJECT DELIVERABLES, REAL-WORLD IMPACT & REVIEWER Q&A
    # =========================================================================
    story.append(Paragraph("6. Project Deliverables: What the Project Will Actually Deliver", h1_style))
    story.append(Paragraph(
        "At the conclusion of this project, we are not delivering abstract equations on a whiteboard. We will produce four concrete, high-impact deliverables:",
        body_style
    ))
    story.append(Spacer(1, 2))

    # 4 Deliverables (2x2 Grid)
    # Widths: [266, 266]
    d1 = [
        Paragraph("<b>1. Open-Source Python Engine (<code>src/models.py</code>)</b>", ParagraphStyle('DH1', fontName=MAIN_BOLD, fontSize=8.0, textColor=c_primary)),
        Paragraph("A clean, thoroughly tested, modular Python package that anyone can run to simulate epidemic waves with human behavior. Includes SEIR-H risk memory, fatigue discounting, and SVIR vaccination dynamics with full unit test coverage.", ParagraphStyle('DB1', fontName=MAIN_FONT, fontSize=7.4, leading=10.0, textColor=c_dark))
    ]
    d2 = [
        Paragraph("<b>2. The 'What-If' Scenario Simulator</b>", ParagraphStyle('DH2', fontName=MAIN_BOLD, fontSize=8.0, textColor=c_primary)),
        Paragraph("An interactive simulation tool where a health official or policymaker can ask: <i>'What if public fatigue sets in 2 months earlier?'</i> or <i>'What if an awareness campaign boosts mask wearing by 20%?'</i> and instantly see the projected ICU impact.", ParagraphStyle('DB2', fontName=MAIN_FONT, fontSize=7.4, leading=10.0, textColor=c_dark))
    ]
    d3 = [
        Paragraph("<b>3. Clear Vaccine Safety Guidelines (&epsilon;*)</b>", ParagraphStyle('DH3', fontName=MAIN_BOLD, fontSize=8.0, textColor=c_primary)),
        Paragraph("Exact mathematical guidelines and formulas showing when vaccines are vulnerable to the 'seatbelt effect,' helping public health authorities design communication strategies that prevent behavioral disinhibition surges.", ParagraphStyle('DB3', fontName=MAIN_FONT, fontSize=7.4, leading=10.0, textColor=c_dark))
    ]
    d4 = [
        Paragraph("<b>4. Peer-Reviewed Academic Manuscript</b>", ParagraphStyle('DH4', fontName=MAIN_BOLD, fontSize=8.0, textColor=c_primary)),
        Paragraph("A complete research paper documenting the mathematical proofs, empirical calibrations (Maryland &amp; California), and benchmark comparisons, ready for conference presentation and peer-reviewed journal submission.", ParagraphStyle('DB4', fontName=MAIN_FONT, fontSize=7.4, leading=10.0, textColor=c_dark))
    ]

    t_deliv = Table([[d1, d2], [d3, d4]], colWidths=[266, 266])
    t_deliv.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 4.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_deliv)
    story.append(Spacer(1, 5))

    # Section 7: Real-World Impact (3-Column Impact Cards)
    story.append(Paragraph("7. Why This Matters: The Real-World Impact", h1_style))

    imp1 = [
        Paragraph("<b>Better Policies &amp; Less Harm</b>", ParagraphStyle('IH1', fontName=MAIN_BOLD, fontSize=7.6, textColor=c_secondary)),
        Paragraph("Knowing the rate of fatigue accumulation allows health officials to time alerts for peak psychological impact rather than burning out citizens with endless warnings.", ParagraphStyle('IB1', fontName=MAIN_FONT, fontSize=7.1, leading=9.4, textColor=c_dark))
    ]
    imp2 = [
        Paragraph("<b>Smarter Vaccine Rollouts</b>", ParagraphStyle('IH2', fontName=MAIN_BOLD, fontSize=7.6, textColor=c_amber)),
        Paragraph("Proactively warns against the 'seatbelt effect' so vaccinated citizens do not prematurely abandon precautions while transmission is high, preventing hospital surges.", ParagraphStyle('IB2', fontName=MAIN_FONT, fontSize=7.1, leading=9.4, textColor=c_dark))
    ]
    imp3 = [
        Paragraph("<b>Saving Lives &amp; ICU Beds</b>", ParagraphStyle('IH3', fontName=MAIN_BOLD, fontSize=7.6, textColor=c_teal)),
        Paragraph("Replacing naive 'billiard ball' models with human behavioral dynamics prevents healthcare systems from being blindsided by secondary and tertiary epidemic waves.", ParagraphStyle('IB3', fontName=MAIN_FONT, fontSize=7.1, leading=9.4, textColor=c_dark))
    ]

    t_imp = Table([[imp1, imp2, imp3]], colWidths=[174, 179, 179])
    t_imp.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 4.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_imp)
    story.append(Spacer(1, 4))

    # Section 8: Reviewer & Adviser Q&A Cheat-Sheet
    story.append(Paragraph("8. Reviewer &amp; Adviser Q&amp;A: Anticipating Critical Questions", h1_style))

    q1_content = [
        Paragraph("<b>Question: 'Hasn't Google Mobility already solved this problem?'</b>", callout_title),
        Paragraph("<b>Answer:</b> Google Mobility only measures physical displacement (how many people walked into a grocery store). It cannot measure whether they wore N95 masks, opened windows, or kept their distance. Furthermore, peer-reviewed studies (e.g. Tulchinsky et al., 2024) proved that after mid-2020, mobility completely decoupled from transmission. Our model measures the internal psychological state—perceived risk—which is what actually governs transmission.", callout_body)
    ]
    t_q1 = Table([[q1_content]], colWidths=[532])
    t_q1.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.0, c_secondary),
        ('TOPPADDING', (0, 0), (-1, -1), 3.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_q1)
    story.append(Spacer(1, 3))

    q2_content = [
        Paragraph("<b>Question: 'How will you prove your model is actually better?'</b>", callout_title),
        Paragraph("<b>Answer:</b> We calibrate both models on the first 6 months of pandemic data, and then test them on the following 6 months out-of-sample. We compare their prediction error using standard scientific metrics like AIC (Akaike Information Criterion) and MAE (Mean Absolute Error). If our behavioral model predicts the timing of the winter wave closer to reality than the mobility model, we prove our hypothesis.", callout_body)
    ]
    t_q2 = Table([[q2_content]], colWidths=[532])
    t_q2.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.0, c_emerald),
        ('TOPPADDING', (0, 0), (-1, -1), 3.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_q2)
    story.append(Spacer(1, 3))

    q3_content = [
        Paragraph("<b>Question: 'Why focus on Maryland and California for empirical validation?'</b>", callout_title),
        Paragraph("<b>Answer:</b> Maryland serves as our primary benchmark because it provides continuous, synchronized daily hospitalizations and high-density CMU Delphi survey data (Tulchinsky et al., 2024). California (40 million residents) provides a diverse out-of-state generalization test, proving our calibrated fear sensitivity (<i>k</i>) and memory duration (&tau;) reflect fundamental human behavioral dynamics rather than regional policy idiosyncrasies.", callout_body)
    ]
    t_q3 = Table([[q3_content]], colWidths=[532])
    t_q3.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.0, c_purple),
        ('TOPPADDING', (0, 0), (-1, -1), 3.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_q3)
    story.append(Spacer(1, 4))

    # Section 9: Key References
    story.append(Paragraph("9. Key Scientific Foundations &amp; Selected Literature", h1_style))
    story.append(Paragraph("1. <b>Mahmud, A. S. et al. (2025).</b> Adaptive human behavior and delays in information availability autonomously modulate epidemic waves. <i>PNAS Nexus</i>, 4(4), pgae123. PMC12107549.", ref_style))
    story.append(Paragraph("2. <b>Hamilton, A., Haghpanah, F., Tulchinsky, A. et al. (2024).</b> Incorporating endogenous human behavior in models of COVID-19 transmission: A systematic scoping review. <i>Dialogues in Health</i>, 3, 100185. PMID: 38813579.", ref_style))
    story.append(Paragraph("3. <b>Tulchinsky, A., Lin, G., Hamilton, A. et al. (2024).</b> Quantifying the impact of prevalence-dependent adaptive behavior on COVID-19 transmission: A modeling case study in Maryland. <i>Epidemics</i>, 49, 100798. PMID: 39418933.", ref_style))
    story.append(Paragraph("4. <b>Espinoza, B., Chen, J., Orr, M. et al. (2025).</b> The impact of risk compensation adaptive behavior on the final epidemic size. <i>Mathematical Biosciences</i>, 380, 109355. PMID: 39753191.", ref_style))
    story.append(Spacer(1, 4))

    # Bottom Sign-Off Strip
    signoff_data = [
        [
            Paragraph("<b>Project Readiness:</b> Codebase initialised | Mathematical frameworks verified | Ready for presentation &amp; empirical calibration.",
                      ParagraphStyle('SignOff', fontName=MAIN_FONT, fontSize=7.2, leading=9.2, textColor=c_muted, alignment=TA_CENTER))
        ]
    ]
    t_signoff = Table(signoff_data, colWidths=[532])
    t_signoff.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_alt_row),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 3.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.0),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    story.append(t_signoff)

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Proposal PDF successfully created at: {output_path}")


if __name__ == '__main__':
    target = os.path.abspath(r"C:\Users\neema\OneDrive\Documents\behavioral-epidemic-project\report\behavioral_epidemic_research_proposal.pdf")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    create_proposal_pdf(target)
