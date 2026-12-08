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
# 2. Automated Publication-Grade Figure Generation
# -------------------------------------------------------------------------
def generate_figure1_hook(output_path):
    """Figure 1: The Hook - Single Mountain Forecast vs. Multi-Wave Reality."""
    fig, ax = plt.subplots(figsize=(8.5, 2.35), dpi=300)
    t = np.linspace(0, 365, 600)

    # Naive single mountain (standard SEIR assuming passive humans)
    naive = 100 * np.exp(-((t - 110) / 36)**2)

    # Multi-wave reality (behavioral feedback loops with realistic non-zero baseline)
    w1 = 48 * np.exp(-((t - 65) / 22)**2)
    w2 = 74 * np.exp(-((t - 195) / 30)**2)
    w3 = 52 * np.exp(-((t - 305) / 26)**2)
    baseline_floor = 8.0 * np.exp(-t / 300.0) + 4.0
    reality = baseline_floor + w1 + w2 + w3

    # Plot curves
    ax.plot(t, naive, color='#DC2626', linestyle='--', linewidth=2.0,
            label=r'Standard 2020 Model: Single Mountain (Passive Billiard Balls, $\beta = \mathrm{const}$)')
    ax.plot(t, reality, color='#0284C7', linewidth=2.5,
            label=r'Real-World Reality: Multi-Wave Roller-Coaster (Adaptive Behavioral Thermostat)')
    ax.fill_between(t, reality, color='#E0F2FE', alpha=0.55)

    # Clear callout annotations with non-overlapping geometry
    ax.annotate('1. Naive 2020 Model:\nPeak day 110 & permanent end\n(Billiard ball fallacy)',
                xy=(110, 100), xytext=(110, 124),
                arrowprops=dict(arrowstyle='->', lw=1.1, color='#DC2626'),
                fontsize=6.6, fontweight='bold', color='#991B1B', ha='center',
                bbox=dict(boxstyle='round,pad=0.25', facecolor='#FEF2F2', edgecolor='#FECACA', lw=0.8))

    ax.annotate('2. Wave 1 Arrested Early:\nICUs fill -> Risk surges\nPeople mask & stay home',
                xy=(65, 58), xytext=(65, 84),
                arrowprops=dict(arrowstyle='->', lw=1.1, color='#0284C7'),
                fontsize=6.6, fontweight='bold', color='#0369A1', ha='center',
                bbox=dict(boxstyle='round,pad=0.25', facecolor='#F0F9FF', edgecolor='#BAE6FD', lw=0.8))

    ax.annotate('3. Wave 2 Rebound:\nFear relaxes (delay τ)\nFatigue (F) mounts',
                xy=(195, 84), xytext=(180, 106),
                arrowprops=dict(arrowstyle='->', lw=1.1, color='#0284C7'),
                fontsize=6.6, fontweight='bold', color='#0369A1', ha='center',
                bbox=dict(boxstyle='round,pad=0.25', facecolor='#F0F9FF', edgecolor='#BAE6FD', lw=0.8))

    ax.annotate('4. Wave 3 Risk Compensation:\nVaccines arrive -> False security\nContacts jump before herd immunity',
                xy=(305, 60), xytext=(305, 88),
                arrowprops=dict(arrowstyle='->', lw=1.1, color='#D97706'),
                fontsize=6.6, fontweight='bold', color='#B45309', ha='center',
                bbox=dict(boxstyle='round,pad=0.25', facecolor='#FFFBEB', edgecolor='#FDE68A', lw=0.8))

    ax.set_title('Why Classical Epidemic Forecasts Failed: The Billiard Ball Fallacy vs. The Adaptive Human Thermostat',
                 fontsize=9.2, fontweight='bold', color='#0F2942', pad=8)
    ax.set_xlabel('Days Since Initial Outbreak (March 2020 – March 2021)', fontsize=7.8, fontweight='bold', color='#334155')
    ax.set_ylabel('Hospital Inflow & Infections', fontsize=7.8, fontweight='bold', color='#334155')
    ax.set_xlim(0, 365)
    ax.set_ylim(0, 160)
    ax.tick_params(axis='both', which='major', labelsize=7.2)
    ax.legend(loc='upper right', frameon=True, fontsize=6.2, facecolor='#FFFFFF', edgecolor='#CBD5E1', framealpha=0.95)
    ax.grid(True, linestyle=':', alpha=0.5, color='#94A3B8')

    plt.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close(fig)


def generate_figure2_pipeline(output_path):
    """Figure 2: The 3-Step Scientific Engine & Master Panel Architecture."""
    fig, ax = plt.subplots(figsize=(8.5, 1.95), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 25)
    ax.axis('off')

    def draw_stage(x, y, w, h, stage_num, title, subtitle, bullets, bg_col, border_col, title_col):
        box = patches.FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.2,rounding_size=1.2',
                                     facecolor=bg_col, edgecolor=border_col, linewidth=1.3)
        ax.add_patch(box)

        # Header banner
        header = patches.FancyBboxPatch((x + 1.2, y + h - 5.5), w - 2.4, 4.5,
                                        boxstyle='round,pad=0.1,rounding_size=0.8',
                                        facecolor=border_col, edgecolor='none')
        ax.add_patch(header)
        ax.text(x + w/2, y + h - 3.2, f'{stage_num}: {title}',
                ha='center', va='center', fontsize=7.5, fontweight='bold', color='white')

        cur_y = y + h - 7.8
        ax.text(x + w/2, cur_y, subtitle, ha='center', va='center', fontsize=6.7, fontstyle='italic', fontweight='bold', color=title_col)

        cur_y -= 4.0
        for b in bullets:
            ax.text(x + 2.0, cur_y, '• ' + b, ha='left', va='center', fontsize=6.2, color='#1E293B')
            cur_y -= 3.5

    # Stage 1: Data Fusion
    draw_stage(1, 1, 30, 23, 'STAGE 1', 'Clean & Match', 'Empirical Data Fusion (1,188 Rows)',
               ['Fuse 5 feeds: Delphi, YouGov, OxCGRT, Mobility, OWID',
                'Splice Delphi mask CTIS across Feb 2021 break',
                '14-day Gaussian kernel for YouGov MD sparsity'],
               '#F0F9FF', '#0284C7', '#0369A1')

    # Arrow 1 -> 2
    ax.annotate('', xy=(34.3, 12.5), xytext=(31.7, 12.5),
                arrowprops=dict(arrowstyle='->', lw=2.2, color='#0284C7'))

    # Stage 2: Calibration
    draw_stage(35, 1, 30, 23, 'STAGE 2', 'Tune the Dials', 'Optimization (DE + L-BFGS-B)',
               ['In-sample window (Mar–Sep 2020, 214 days)',
                'Calibrate Fear Sensitivity (k) & Memory Delay (τ)',
                'Joint loss: Hospital admissions + Mask survey link'],
               '#F5F3FF', '#7C3AED', '#5B21B6')

    # Arrow 2 -> 3
    ax.annotate('', xy=(68.3, 12.5), xytext=(65.7, 12.5),
                arrowprops=dict(arrowstyle='->', lw=2.2, color='#7C3AED'))

    # Stage 3: Out-of-Sample Test
    draw_stage(69, 1, 30, 23, 'STAGE 3', 'Blindfolded Exam', 'Holdout Forecasting (212 Days)',
               ['Conceal Winter 2020 surge (Oct 2020 – Apr 2021)',
                'Forecast wave peak timing (Δt) & amplitude error',
                'Benchmark AIC / BIC / MAE vs Google Mobility'],
               '#ECFDF5', '#059669', '#065F46')

    plt.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close(fig)


def generate_figure3_tracks(output_path):
    """Figure 3: Conceptual Architecture of the Three Core Research Tracks."""
    fig, ax = plt.subplots(figsize=(8.5, 1.75), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 24)
    ax.axis('off')

    def draw_track(x, y, w, h, track_id, title, math_core, key_focus, bg_col, border_col, title_col):
        box = patches.FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.2,rounding_size=1.2',
                                     facecolor=bg_col, edgecolor=border_col, linewidth=1.3)
        ax.add_patch(box)

        # Header tag
        tag = patches.FancyBboxPatch((x + 1.2, y + h - 5.2), w - 2.4, 4.2,
                                     boxstyle='round,pad=0.1,rounding_size=0.8',
                                     facecolor=border_col, edgecolor='none')
        ax.add_patch(tag)
        ax.text(x + w/2, y + h - 3.1, f'{track_id}: {title}',
                ha='center', va='center', fontsize=7.4, fontweight='bold', color='white')

        # Math formula banner
        f_box = patches.FancyBboxPatch((x + 2.0, y + h - 10.5), w - 4.0, 4.4,
                                       boxstyle='round,pad=0.1,rounding_size=0.6',
                                       facecolor='white', edgecolor=border_col, linewidth=0.7)
        ax.add_patch(f_box)
        ax.text(x + w/2, y + h - 8.3, math_core,
                ha='center', va='center', fontsize=6.6, fontweight='bold', color=title_col)

        # Bullet description
        cur_y = y + h - 13.5
        for b in key_focus:
            ax.text(x + 2.2, cur_y, '• ' + b, ha='left', va='center', fontsize=6.2, color='#1E293B')
            cur_y -= 3.6

    # Track A
    draw_track(1, 1, 30, 22, 'TRACK A', 'Thermostat vs. GPS',
               r'$\beta(M) = \beta_0 / (1 + k \cdot M)$',
               ['Endogenous fear-memory vs Mobility',
                'Flow admissions match (Adm = ργI)',
                'Proves decoupling of GPS foot-traffic'],
               '#F0F9FF', '#0284C7', '#0369A1')

    # Track B
    draw_track(35, 1, 30, 22, 'TRACK B', 'Fatigue & Bifurcations',
               r'$\beta(M, F) = \beta_0 / (1 + k M e^{-\lambda F})$',
               ['dF/dt = μM - θF (Pandemic Burnout)',
                'Transient rebounds in closed SEIR-H',
                'Hopf bifurcations in waning SIRS-H-F'],
               '#F5F3FF', '#7C3AED', '#5B21B6')

    # Track C
    draw_track(69, 1, 30, 22, 'TRACK C', 'Vaccine Risk Compensation',
               r'$\mathcal{E}^*(M) = \frac{(k_S - k_V) M}{1 + k_S M}$',
               ['The Seatbelt Effect (kV < kS)',
                'Analytical safety threshold ε*(M)',
                'Decision matrix for health officials'],
               '#FEF3C7', '#D97706', '#92400E')

    plt.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close(fig)


def generate_figure4_roadmap(output_path):
    """Figure 4: 6-Phase Execution Timeline & Milestone Schedule (Weeks 11-16)."""
    fig, ax = plt.subplots(figsize=(8.5, 1.85), dpi=300)
    ax.set_xlim(11.0, 16.0)
    ax.set_ylim(-0.6, 4.6)

    phases = [
        ('Ph 1 & 2: Ingestion & Core ODEs', 11.0, 12.0, '#0284C7', 'W11: Data & ODEs'),
        ('Ph 3: Calibration & Blind Exam', 12.0, 13.0, '#7C3AED', 'W12: Calibration'),
        ('Ph 4: Fatigue & Bifurcations', 13.0, 14.0, '#0D9488', 'W13: Fatigue Sweeps'),
        ('Ph 5: Vaccine Risk Safety ε*', 14.0, 15.0, '#D97706', 'W14: Vaccine Safety'),
        ('Ph 6: Simulator & Manuscript', 15.0, 16.0, '#059669', 'W15–16: Deliverables'),
    ]

    for idx, (label, start, end, col, badge) in enumerate(phases):
        y = 4 - idx
        ax.barh(y, end - start, left=start, height=0.52, color=col, alpha=0.92, edgecolor='#0F2942', linewidth=0.8)
        ax.text((start + end) / 2.0, y, badge, va='center', ha='center', fontsize=7.0, fontweight='bold', color='white')

    y_labels = [p[0] for p in reversed(phases)]
    ax.set_yticks(range(5))
    ax.set_yticklabels(y_labels, fontsize=7.2, fontweight='bold', color='#0F2942')

    ax.set_xticks([11.0, 12.0, 13.0, 14.0, 15.0, 16.0])
    ax.set_xticklabels(['Week 11\n(Data & ODEs)', 'Week 12\n(Calibration)', 'Week 13\n(Fatigue & Waves)',
                        'Week 14\n(Vaccine Safety)', 'Week 15\n(Simulator)', 'Week 16\n(Manuscript)'],
                       fontsize=7.0, fontweight='bold', color='#0F2942')
    ax.grid(axis='x', linestyle='--', alpha=0.5, color='#94A3B8')
    ax.set_title('Comprehensive 6-Phase Research Execution Schedule (Weeks 11–16)', fontsize=8.8, fontweight='bold', color='#0F2942', pad=8)

    for spine in ['top', 'left', 'right']:
        ax.spines[spine].set_visible(False)
    ax.spines['bottom'].set_color('#CBD5E1')

    plt.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close(fig)


# -------------------------------------------------------------------------
# 3. Two-Pass Canvas for Running Headers, Footers & "Page X of Y"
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
            self.drawString(40, 755, "RESEARCH EXECUTION GUIDE: BEHAVIORAL EPIDEMIC MODELING")
            self.drawRightString(572, 755, "MENTOR BRIEFING | DR. SERGEY LAPIN")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.6)
            self.line(40, 748, 572, 748)

        # Running Footer (all pages)
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(40, 42, 572, 42)

        self.drawString(40, 30, "Confidential Project Blueprint & Guide — Dept. of Mathematics & Statistics | Yugaswani")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(572, 30, page_str)
        self.restoreState()


# -------------------------------------------------------------------------
# 4. Master Document Builder
# -------------------------------------------------------------------------
def create_workflow_guide_pdf(output_path):
    report_dir = os.path.dirname(os.path.abspath(output_path))
    fig_dir = os.path.join(report_dir, "figures")
    os.makedirs(fig_dir, exist_ok=True)

    fig1_path = os.path.join(fig_dir, "fig_guide_hook_mountain_vs_reality.png")
    fig2_path = os.path.join(fig_dir, "fig_guide_data_fusion_engine.png")
    fig3_path = os.path.join(fig_dir, "fig_guide_three_tracks_architecture.png")
    fig4_path = os.path.join(fig_dir, "fig_guide_roadmap_gantt.png")

    generate_figure1_hook(fig1_path)
    generate_figure2_pipeline(fig2_path)
    generate_figure3_tracks(fig3_path)
    generate_figure4_roadmap(fig4_path)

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
        fontSize=14.5,
        leading=18.0,
        textColor=c_primary,
        alignment=TA_LEFT,
        spaceAfter=2
    )

    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=9.0,
        leading=12.5,
        textColor=c_secondary,
        alignment=TA_LEFT,
        spaceAfter=4
    )

    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=9.8,
        leading=13.0,
        textColor=c_primary,
        spaceBefore=4,
        spaceAfter=2.5,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=8.2,
        leading=11.4,
        textColor=c_dark,
        alignment=TA_LEFT,
        spaceAfter=3.0
    )

    body_justify = ParagraphStyle(
        'BodyJustify',
        parent=body_style,
        fontSize=8.4,
        leading=11.6,
        alignment=TA_JUSTIFY,
        spaceAfter=3.2
    )

    callout_title = ParagraphStyle(
        'CalloutTitle',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=8.3,
        leading=11.2,
        textColor=c_primary,
        spaceAfter=1.5
    )

    callout_body = ParagraphStyle(
        'CalloutBody',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=7.5,
        leading=10.2,
        textColor=c_dark,
        spaceAfter=1.5
    )

    table_header = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=7.6,
        leading=9.8,
        textColor=colors.white,
        alignment=TA_LEFT
    )

    table_cell = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=7.3,
        leading=9.6,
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
        fontSize=6.7,
        leading=8.6,
        textColor=colors.HexColor("#0369A1")
    )

    badge_style = ParagraphStyle(
        'BadgeStyle',
        parent=styles['Normal'],
        fontName=MAIN_BOLD,
        fontSize=7.2,
        leading=9.4,
        textColor=c_purple
    )

    ref_style = ParagraphStyle(
        'RefStyle',
        parent=styles['Normal'],
        fontName=MAIN_FONT,
        fontSize=7.3,
        leading=9.6,
        textColor=c_dark,
        spaceAfter=2.0
    )

    story = []

    # =========================================================================
    # PAGE 1: EXECUTIVE SUMMARY & MENTOR BRIEFING
    # =========================================================================
    # Top Tag Bar (Single-line fit with colWidths=[315, 217])
    top_bar_data = [
        [
            Paragraph("<b>RESEARCH EXECUTION BLUEPRINT &amp; GUIDE</b> &nbsp;|&nbsp; <font color='#0D9488'><b>APPLIED MATHEMATICS &amp; STATISTICS</b></font>",
                      ParagraphStyle('TopTag', fontName=MAIN_BOLD, fontSize=7.5, leading=9.5, textColor=c_primary)),
            Paragraph("<b>Academic Year:</b> 2026–2027 &nbsp;|&nbsp; <b>Target:</b> Mentor Project Briefing",
                      ParagraphStyle('TopRight', fontName=MAIN_FONT, fontSize=7.5, leading=9.5, textColor=c_muted, alignment=TA_RIGHT))
        ]
    ]
    t_top = Table(top_bar_data, colWidths=[315, 217])
    t_top.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(t_top)
    story.append(Spacer(1, 2))

    story.append(Paragraph("Behavioral Epidemic Modeling: Project Workflow &amp; Execution Guide", title_style))
    story.append(Paragraph("A Methodological Blueprint &amp; Roadmap Prepared for <b>Dr. Sergey Lapin</b> (Dept. of Mathematics &amp; Statistics)", subtitle_style))

    # Metadata Strip
    meta_data = [
        [
            Paragraph("<b>Mentee / Lead:</b> Yugaswani", table_cell),
            Paragraph("<b>Faculty Mentor:</b> Dr. Sergey Lapin", table_cell),
            Paragraph("<b>Timeline:</b> Weeks 11–16 (Spring 2027)", table_cell),
            Paragraph("<b>Benchmarks:</b> Maryland (MD) &amp; California (CA)", table_cell)
        ]
    ]
    t_meta = Table(meta_data, colWidths=[120, 140, 132, 140])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_alt_row),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 3.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 4))

    # Section 1: Executive Summary & Mentor Briefing
    story.append(Paragraph("1. Executive Summary &amp; Mentor Briefing: Why Traditional Models Fail", h1_style))
    story.append(Paragraph(
        "<b>Dear Dr. Lapin:</b> Classical epidemiological modeling, rooted in the Kermack–McKendrick SIR/SEIR differential framework, assumes homogeneous population mixing and constant contact rates (&beta; = const). This formulation treats human beings as <b>passive billiard balls</b> colliding randomly in a fixed container. Under this passive assumption, an outbreak inevitably follows a <b>single catastrophic mountain</b> that can only subside when susceptible exhaustion pulls effective reproduction below unity (<i>S &lt; N/R<sub>0</sub></i>).",
        body_justify
    ))
    story.append(Paragraph(
        "<b>The Empirical Reality:</b> Across every US state during 2020–2022, epidemics manifested not as a single peak, but as an oscillating <b>roller-coaster of recurrent waves</b>. Humans are adaptive agents, not inert particles. When ICU beds fill and sirens multiply, perceived disease severity surges: citizens wear masks, cancel gatherings, and isolate autonomously. This internal negative feedback acts like a <b>societal thermostat</b>, arresting the first wave long before herd immunity is reached. However, as hospitalizations decline, perceived risk fades (&tau;), behavioral fatigue (<i>F</i>) mounts, and normal social activity resumes—igniting secondary and tertiary rebounds.",
        body_justify
    ))
    story.append(Paragraph(
        "<b>What This Research Accomplishes:</b> This project transforms this qualitative insight into rigorous, dimensionally sound mathematics. We bridge compartmental ODEs with <b>5 verified empirical datasets</b> across Maryland and California (1,188 panel observations), calibrate parameter vectors using global Differential Evolution, validate forecasting skill out-of-sample against traditional Google mobility models, prove bifurcation conditions for multi-wave oscillations, and derive the exact analytical threshold (&epsilon;*) to prevent vaccine risk compensation ('the seatbelt effect').",
        body_justify
    ))
    story.append(Spacer(1, 3))

    # Figure 1: Hook Comparison Chart
    story.append(Image(fig1_path, width=532, height=145))
    story.append(Spacer(1, 4))

    # Conceptual Paradigm Shift Table
    paradigm_data = [
        [
            Paragraph("The Flawed Traditional View (Passive Billiard Balls)", ParagraphStyle('PT1', fontName=MAIN_BOLD, fontSize=7.8, textColor=colors.HexColor("#991B1B"))),
            Paragraph("The Behavioral Reality (Adaptive Human Thermostats)", ParagraphStyle('PT2', fontName=MAIN_BOLD, fontSize=7.8, textColor=colors.HexColor("#0369A1")))
        ],
        [
            Paragraph("• Assumes constant contact rates (&beta; = const) or crude external mobility.<br/>"
                      "• Treats citizens as passive particles bumping blindly in a sealed room.<br/>"
                      "• Predicts a single massive outbreak peak ending in herd immunity.<br/>"
                      "• Fails out-of-sample; cannot explain secondary or tertiary resurgence.", table_cell),
            Paragraph("• Dynamic severity-dependent transmission: &beta;(<i>M</i>) = &beta;<sub>0</sub> / (1 + <i>k &middot; M</i>).<br/>"
                      "• Citizens proactively mask, isolate, and ventilate as ICUs fill.<br/>"
                      "• Naturally generates recurrent multi-wave oscillations via memory delay (&tau;).<br/>"
                      "• Formulates behavioral burnout (<i>F</i>) and vaccine risk compensation (&epsilon;*).", table_cell)
        ]
    ]
    t_paradigm = Table(paradigm_data, colWidths=[266, 266])
    t_paradigm.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#FEF2F2")),
        ('BACKGROUND', (1, 0), (1, -1), colors.HexColor("#F0F9FF")),
        ('BOX', (0, 0), (0, -1), 0.6, colors.HexColor("#FECACA")),
        ('BOX', (1, 0), (1, -1), 0.6, colors.HexColor("#BAE6FD")),
        ('TOPPADDING', (0, 0), (-1, -1), 3.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_paradigm)
    story.append(Spacer(1, 4))

    # Core Scope Callout
    scope_content = [
        Paragraph("<b>Project Scope &amp; Deliverables Summary for Dr. Lapin</b>", callout_title),
        Paragraph("This guide provides the complete blueprint for Weeks 11–16: <b>(1)</b> Data fusion pipeline unifying 5 empirical feeds into <code>master_epidemic_behavior_panel.csv</code> (1,188 observations); <b>(2)</b> Dimensionally corrected SEIR-H, Fatigue SEIR-F, and SVIR Risk Compensation models; <b>(3)</b> In-sample calibration (DE + L-BFGS-B) and holdout 'blindfolded exam' on Maryland &amp; California; <b>(4)</b> Interactive Scenario Simulator; and <b>(5)</b> Peer-reviewed manuscript for <i>Epidemics</i> / <i>Dialogues in Health</i>.", callout_body)
    ]
    t_scope = Table([[scope_content]], colWidths=[532])
    t_scope.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_teal),
        ('TOPPADDING', (0, 0), (-1, -1), 3.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_scope)
    story.append(Spacer(1, 4))

    # Three Guiding Research Questions Card (Fills Page 1 elegantly)
    rq_content = [
        Paragraph("<b>Three Guiding Research Questions for Dr. Lapin's Review</b>", callout_title),
        Paragraph("<b>RQ1 (Track A — Empirical Superiority):</b> Does an endogenous severity-memory model &beta;(<i>M</i>) achieve statistically superior out-of-sample forecasting skill (&Delta;AIC &lt; &minus;10, lower MAE) over traditional exogenous Google Mobility models during non-lockdown epidemic resurgences?<br/>"
                  "<b>RQ2 (Track B — Dynamical Bifurcations):</b> What are the precise analytical conditions under which behavioral fatigue <i>F(t)</i> triggers transient rebound waves in closed populations vs. supercritical Hopf limit cycles under waning immunity?<br/>"
                  "<b>RQ3 (Track C — Vaccine Safety Matrix):</b> What is the exact mathematical safety threshold &epsilon;*(<i>M</i>) for vaccine transmission efficacy required to prevent behavioral disinhibition ('the seatbelt effect') from triggering counter-intuitive hospital surges?", callout_body)
    ]
    t_rq = Table([[rq_content]], colWidths=[532])
    t_rq.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_purple),
        ('TOPPADDING', (0, 0), (-1, -1), 3.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_rq)

    # Page 1 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: THE JARGON BUSTER & CORE INTUITIVE ANALOGIES
    # =========================================================================
    story.append(Paragraph("2. Plain-English Glossary: The 'Jargon Buster'", h1_style))
    story.append(Paragraph(
        "Epidemiological mathematics often hides straightforward physical mechanisms behind dense technical vocabulary. Below, every core mathematical concept in this research is paired with an everyday analogy to ensure transparent communication across disciplines:",
        body_style
    ))
    story.append(Spacer(1, 2))

    # Jargon Buster Table
    glossary_data = [
        [
            Paragraph("Technical Term", table_header),
            Paragraph("Sounds Like", table_header),
            Paragraph("What It Actually Means (Plain English)", table_header),
            Paragraph("Everyday Analogy", table_header)
        ],
        [
            Paragraph("<b>Compartmental Model<br/>(SIR / SEIR / SVIR)</b>", table_cell_bold),
            Paragraph("<i>A complex medical device.</i>", table_cell),
            Paragraph("A mathematical sorting hat partitioning a population into boxes: <b>S</b>usceptible (can catch it), <b>E</b>xposed, <b>I</b>nfectious, <b>V</b>accinated, and <b>R</b>ecovered (immune).", table_cell),
            Paragraph("<font color='#0284C7'><b>Video Game Lobby:</b></font><br/>Sorting players into 'Healthy', 'Exposed', 'Sick', and 'Safe' rooms.", badge_style)
        ],
        [
            Paragraph("<b>Endogenous<br/>Feedback</b>", table_cell_bold),
            Paragraph("<i>Internal biological process.</i>", table_cell),
            Paragraph("<b>Inside-out reaction</b>. Citizens alter contact behavior autonomously because of what they see happening around them, without requiring mandatory legal decrees.", table_cell),
            Paragraph("<font color='#0D9488'><b>Smart Thermostat:</b></font><br/>When the room overheats, AC turns on automatically. When cool, it turns off.", badge_style)
        ],
        [
            Paragraph("<b>Exogenous<br/>Forcing</b>", table_cell_bold),
            Paragraph("<i>Outer space physics.</i>", table_cell),
            Paragraph("<b>Outside-in control</b>. Forcing a model from the outside (e.g. plugging in raw smartphone GPS foot-traffic numbers) to dictate how much individuals move.", table_cell),
            Paragraph("<font color='#D97706'><b>Manual AC Knob:</b></font><br/>Twisting the temperature knob up and down with your hand every single hour.", badge_style)
        ],
        [
            Paragraph("<b>Perceived-Risk<br/>Memory (&tau; = 1/&eta;)</b>", table_cell_bold),
            Paragraph("<i>Medical amnesia.</i>", table_cell),
            Paragraph("<b>How long fear lingers</b>. People do not discard masks the instant hospital admissions drop. It takes weeks for public anxiety to relax and normal routines to resume.", table_cell),
            Paragraph("<font color='#0284C7'><b>Earthquake Aftermath:</b></font><br/>Sleeping lightly and staying alert for days after an initial ground tremor.", badge_style)
        ],
        [
            Paragraph("<b>Behavioral<br/>Fatigue (<i>F</i>)</b>", table_cell_bold),
            Paragraph("<i>Feeling tired after work.</i>", table_cell),
            Paragraph("<b>Pandemic Burnout</b>. Even if disease transmission remains elevated, citizens exhaust their psychological and economic reserves, so protective adherence erodes.", table_cell),
            Paragraph("<font color='#D97706'><b>A Strict Diet:</b></font><br/>Strict discipline for 2 months, but willpower runs out and you eat cake.", badge_style)
        ],
        [
            Paragraph("<b>Bifurcation &amp;<br/>Tipping Points</b>", table_cell_bold),
            Paragraph("<i>A fork in a river.</i>", table_cell),
            Paragraph("A <b>mathematical tipping point</b>. A threshold where a tiny shift in human behavior flips the qualitative outcome—switching from a single wave to recurrent oscillations.", table_cell),
            Paragraph("<font color='#7C3AED'><b>Freezing Point:</b></font><br/>Liquid water abruptly turning into solid ice at exactly 0°C.", badge_style)
        ],
        [
            Paragraph("<b>Risk Compensation<br/>(Disinhibition)</b>", table_cell_bold),
            Paragraph("<i>Insurance policy jargon.</i>", table_cell),
            Paragraph("<b>The Seatbelt Effect</b>. When individuals feel protected (e.g. vaccinated), they increase risky behaviors (more contacts, no masks) because they feel invulnerable.", table_cell),
            Paragraph("<font color='#DC2626'><b>Airbag Driving:</b></font><br/>Driving faster and taking sharper turns because your car has airbags.", badge_style)
        ],
        [
            Paragraph("<b>Observation Link<br/>Equation</b>", table_cell_bold),
            Paragraph("<i>Laboratory microscope.</i>", table_cell),
            Paragraph("A calibrated mathematical bridge converting latent unobserved perceived risk <i>M(t)</i> into empirical survey percentages (e.g. Delphi CTIS mask adherence).", table_cell),
            Paragraph("<font color='#059669'><b>Mercury Thermometer:</b></font><br/>Mercury expansion is not heat itself, but provides a calibrated temperature scale.", badge_style)
        ]
    ]

    t_glossary = Table(glossary_data, colWidths=[108, 88, 196, 140])
    t_glossary.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 2.8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.8),
        ('LEFTPADDING', (0, 0), (-1, -1), 4.5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4.5),
    ]))
    story.append(t_glossary)
    story.append(Spacer(1, 4))

    # Section 3: The Three Core Intuitive Analogies
    story.append(Paragraph("3. The Three Core Intuitive Analogies Governing the Project", h1_style))
    story.append(Spacer(1, 1))

    # Card 1: Thermostat Model
    c1 = [
        Paragraph("<b>Analogy 1: The 'Thermostat' Model (Internal Risk Memory vs. External GPS Mobility)</b>", callout_title),
        Paragraph("<b>The Scientific Dilemma:</b> Standard policy models fed raw smartphone GPS mobility into computers. But cell phones only tell you <i>where</i> people walked—not <i>if</i> they wore N95 masks, opened windows, or kept distance. After May 2020, mobility completely decoupled from transmission (Tulchinsky et al., 2024).<br/>"
                  "<b>The Behavioral Mechanism:</b> Human behavior operates like a home thermostat. When daily hospital admissions cross a mental threshold, citizens dial down their contact rate &beta;(<i>M</i>) = &beta;<sub>0</sub> / (1 + <i>k &middot; M</i>). When hospital pressure cools, the thermostat shuts off. Capturing this internal feedback loop explains recurrent waves far better than GPS tracking.", callout_body)
    ]
    t_c1 = Table([[c1]], colWidths=[532])
    t_c1.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_secondary),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_c1)
    story.append(Spacer(1, 3.5))

    # Card 2: Burnout Factor
    c2 = [
        Paragraph("<b>Analogy 2: The 'Burnout' Factor (Why Pandemic Waves Bounce Back &amp; Bifurcations)</b>", callout_title),
        Paragraph("<b>The Mathematical Finding:</b> A secondary wave can <i>only</i> emerge if public fear arrests the initial outbreak prematurely—leaving a large reservoir of susceptible individuals (<i>S &gt; N/R<sub>0</sub></i>)—and fear subsequently evaporates before herd immunity is reached.<br/>"
                  "<b>The Fatigue Dynamic:</b> As vigilance persists, cumulative fatigue <i>F(t)</i> mounts (<i>dF/dt</i> = &mu;<i>M</i> &minus; &theta;<i>F</i>). This psychological burnout discounts fear responsiveness by <i>e<sup>&minus;&lambda;F</sup></i>. In closed systems, this produces transient rebound waves; in systems with waning immunity, it triggers a true <b>supercritical Hopf bifurcation</b> into perpetual limit cycles.", callout_body)
    ]
    t_c2 = Table([[c2]], colWidths=[532])
    t_c2.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_purple),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_c2)
    story.append(Spacer(1, 3.5))

    # Card 3: Seatbelt Paradox
    c3 = [
        Paragraph("<b>Analogy 3: The 'Seatbelt Paradox' of Vaccines (Risk Compensation &amp; Safety Thresholds)</b>", callout_title),
        Paragraph("<b>The Policy Danger:</b> When drivers buckle seatbelts, some drive faster and brake later because perceived personal safety increases. Similarly, vaccinated citizens feel protected and aggressively increase social contacts (disinhibition: <i>k<sub>V</sub> &lt; k<sub>S</sub></i>).<br/>"
                  "<b>The Analytical Solution:</b> If a vaccine is 70% effective against transmission, but vaccinated individuals double their contacts, net community transmission can paradoxically explode. We calculate the exact mathematical safety threshold &epsilon;*(<i>M</i>) required to guarantee that vaccine rollouts save lives rather than provoking an accidental surge.", callout_body)
    ]
    t_c3 = Table([[c3]], colWidths=[532])
    t_c3.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_amber),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_c3)

    # Page 2 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: EMPIRICAL GROUNDING & DATA FUSION PIPELINE
    # =========================================================================
    story.append(Paragraph("4. Grounded in Reality: The 5 Verified Empirical Datasets", h1_style))
    story.append(Paragraph(
        "To ensure our mathematical formulations are grounded in reality, we tested live API endpoints and raw data files across five massive public repositories, creating a rigorous data dictionary:",
        body_style
    ))
    story.append(Spacer(1, 1))

    # 5 Datasets Table
    datasets_table_data = [
        [
            Paragraph("Dataset &amp; Source", table_header),
            Paragraph("Raw Signals &amp; Coverage", table_header),
            Paragraph("Cleaning &amp; Preprocessing Protocol", table_header),
            Paragraph("Role in Behavioral Research", table_header)
        ],
        [
            Paragraph("<b>1. CMU Delphi CTIS</b><br/>Carnegie Mellon / Meta<br/><font color='#64748B'>Public REST API Endpoint</font>", table_cell_bold),
            Paragraph("<code>smoothed_wwearing_mask</code><br/><code>confirmed_admissions_covid_1d</code><br/><code>confirmed_7dav_incidence_num</code><br/><font color='#64748B'>2020-04-06 to 2022-06-25 (Daily)</font>", table_cell_code),
            Paragraph("Splices early daily CTIS mask signal with post-Feb 2021 7-day smoothed signal using 3-day moving average. Ingests HHS daily hospital admissions.", table_cell),
            Paragraph("<b>Ground truth for fear &amp; severity:</b> Calibrates fear sensitivity (<i>k</i>), memory delay (&tau;), and hospitalization fraction (&rho;).", table_cell)
        ],
        [
            Paragraph("<b>2. YouGov Tracker</b><br/>Imperial College London<br/><font color='#64748B'>Open GitHub CSV (33k rows)</font>", table_cell_bold),
            Paragraph("<code>i12_health_1</code> (masking)<br/><code>i12_health_6</code> (crowd avoid)<br/><code>i1_health</code> (self-isolate)<br/><font color='#64748B'>2020-04-02 to 2021-10-15 (Survey)</font>", table_cell_code),
            Paragraph("Resolves MD survey sparsity (523 respondents across 143 dates) using <b>14-day Gaussian kernel rolling mean</b> weighted by sampling weights: <i>F<sub>obs</sub> = 1 &minus; A<sub>crowd</sub></i>.", table_cell),
            Paragraph("<b>Empirical fatigue tracking:</b> Provides longitudinal quantification of behavioral burnout and adherence erosion.", table_cell)
        ],
        [
            Paragraph("<b>3. Oxford Policy Tracker</b><br/>Blavatnik School, Oxford<br/><font color='#64748B'>OxCGRT Open Dataset</font>", table_cell_bold),
            Paragraph("<code>StringencyIndex_Average</code><br/><code>H6M_Facial.Coverings</code> (0–3)<br/><code>C6M_Stay.at.home</code> (0–3)<br/><font color='#64748B'>2020-01-01 to 2022-12-31 (Daily)</font>", table_cell_code),
            Paragraph("Filters subnational state records (<code>US_MD</code>, <code>US_CA</code>) with <code>Jurisdiction == 'STATE_TOTAL'</code>. Converts integer dates to ISO calendar dates.", table_cell),
            Paragraph("<b>Disentangles mandates:</b> Separates mandatory legal lockdown orders from autonomous citizen precautions.", table_cell)
        ],
        [
            Paragraph("<b>4. Google Mobility</b><br/>Google LLC / Mirror<br/><font color='#64748B'>Community Mobility Archive</font>", table_cell_bold),
            Paragraph("Retail, grocery, parks, transit, workplaces, residential GPS %<br/><font color='#64748B'>2020-02-15 to 2022-02-01 (Daily)</font>", table_cell_code),
            Paragraph("Filters state-level aggregates (<code>county == 'Total'</code>). Computes 7-day rolling composite mobility: <i>Mob(t) = (retail + transit + work) / 300</i>.", table_cell),
            Paragraph("<b>Exogenous comparator:</b> Serves as benchmark model &beta;(<i>t</i>) = &beta;<sub>0</sub>(1 + &alpha;&middot;Mob) to prove superiority of endogenous memory.", table_cell)
        ],
        [
            Paragraph("<b>5. Our World in Data</b><br/>Oxford Martin School<br/><font color='#64748B'>OWID Dedicated State File</font>", table_cell_bold),
            Paragraph("<code>people_vaccinated_per_hundred</code><br/><code>daily_vaccinations</code> (7-day)<br/><font color='#64748B'>2021-01-12 to 2023-05-10 (Daily)</font>", table_cell_code),
            Paragraph("Uses dedicated subnational <code>us_state_vaccinations.csv</code> (Audit-4). Computes vaccination velocity &nu;(<i>t</i>) = <i>daily_vax / N</i>.", table_cell),
            Paragraph("<b>Vaccine rollout forcing:</b> Drives Model 5 (SVIR risk compensation) to test behavioral disinhibition in vaccinated cohorts.", table_cell)
        ]
    ]

    t_datasets = Table(datasets_table_data, colWidths=[112, 134, 156, 130])
    t_datasets.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 2.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 4.5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4.5),
    ]))
    story.append(t_datasets)
    story.append(Spacer(1, 3))

    # Section 5: The Data Fusion Pipeline & Master Panel Architecture
    story.append(Paragraph("5. The Data Fusion Pipeline &amp; Master Panel Architecture", h1_style))
    story.append(Paragraph(
        "All 5 empirical datasets are harmonized into a single production-grade panel: <code>data/processed/master_epidemic_behavior_panel.csv</code>. The dataset spans <b>594 consecutive calendar days</b> (March 1, 2020 – October 15, 2021) across two contrasting states: <b>Maryland</b> (<i>N</i> = 6,177,224; primary benchmark) and <b>California</b> (<i>N</i> = 39,538,223; generalization test), yielding exactly <b>1,188 observations</b> across 19 synchronized columns.",
        body_justify
    ))
    story.append(Spacer(1, 2))

    # Figure 2: The 3-Step Scientific Engine
    story.append(Image(fig2_path, width=532, height=118))
    story.append(Spacer(1, 3))

    # 3-Stage Pipeline Description Cards
    pipe1 = [
        Paragraph("<b>Stage 1: Clean &amp; Match</b>", ParagraphStyle('P1H', fontName=MAIN_BOLD, fontSize=7.6, textColor=c_primary)),
        Paragraph("Synchronizes HHS daily hospital admissions, Delphi spliced mask adherence, and YouGov Gaussian-smoothed crowd avoidance onto daily primary keys <code>(date, state_code)</code>.", ParagraphStyle('P1B', fontName=MAIN_FONT, fontSize=7.0, leading=9.0, textColor=c_dark))
    ]
    pipe2 = [
        Paragraph("<b>Stage 2: Tune the Dials</b>", ParagraphStyle('P2H', fontName=MAIN_BOLD, fontSize=7.6, textColor=c_purple)),
        Paragraph("Calibrates the 5-parameter vector &theta; = (&beta;<sub>0</sub>, <i>k</i>, &eta;, &rho;, <i>I</i><sub>0</sub>) on the 214-day training partition (Mar–Sep 2020) via Differential Evolution and L-BFGS-B gradient polishing.", ParagraphStyle('P2B', fontName=MAIN_FONT, fontSize=7.0, leading=9.0, textColor=c_dark))
    ]
    pipe3 = [
        Paragraph("<b>Stage 3: Blindfolded Exam</b>", ParagraphStyle('P3H', fontName=MAIN_BOLD, fontSize=7.6, textColor=c_emerald)),
        Paragraph("Conceals the 212-day Winter 2020 surge (Oct 2020 – Apr 2021). The model must predict peak timing (&Delta;<i>t</i><sub>peak</sub>) and amplitude out-of-sample, benchmarked against Google Mobility via AIC/BIC.", ParagraphStyle('P3B', fontName=MAIN_FONT, fontSize=7.0, leading=9.0, textColor=c_dark))
    ]

    t_pipe = Table([[pipe1, pipe2, pipe3]], colWidths=[174, 179, 179])
    t_pipe.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 3.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_pipe)
    story.append(Spacer(1, 3))

    # Master Panel Schema & 19-Column Architecture Table (Eliminates Page 3 blank void)
    schema_table_data = [
        [
            Paragraph("Signal Cluster", table_header),
            Paragraph("Synchronized Schema Columns (19 Total)", table_header),
            Paragraph("Data Type &amp; Scaling", table_header),
            Paragraph("Analytical Role in Engine", table_header)
        ],
        [
            Paragraph("<b>Primary Keys &amp; Pop.</b>", table_cell_bold),
            Paragraph("<code>date</code> (ISO 8601), <code>state_code</code> ('MD', 'CA'), <code>population_N</code>", table_cell_code),
            Paragraph("<code>DATE</code>, <code>VARCHAR(2)</code>, <code>INT64</code><br/>MD: 6,177,224; CA: 39,538,223", table_cell),
            Paragraph("Defines 1,188 panel primary keys and compartment normalizations (<i>S+E+I+H+R = N</i>).", table_cell)
        ],
        [
            Paragraph("<b>Epidemiological Feeds</b>", table_cell_bold),
            Paragraph("<code>daily_hosp_admissions_obs</code>, <code>hosp_admissions_per_100k</code>,<br/><code>daily_cases_smoothed_obs</code>, <code>cumulative_vax_pct_V</code>", table_cell_code),
            Paragraph("<code>FLOAT64</code><br/>HHS admissions, JHU cases,<br/>OWID state vaccine coverage", table_cell),
            Paragraph("Ground truth calibration target for admissions flow <i>Adm = &rho;&gamma;I</i> and SVIR forcing &nu;(<i>t</i>).", table_cell)
        ],
        [
            Paragraph("<b>Behavioral Ground Truth</b>", table_cell_bold),
            Paragraph("<code>mask_wearing_pct_raw</code>, <code>mask_adherence_norm</code> (0–1),<br/><code>yougov_crowd_avoidance</code>, <code>behavioral_fatigue_index_F</code>", table_cell_code),
            Paragraph("<code>FLOAT64</code> in [0, 1]<br/>Delphi spliced CTIS &amp;<br/>YouGov 14-day smoothed kernel", table_cell),
            Paragraph("Calibrates latent risk observation link <i>M<sub>obs</sub>(t)</i> and validates fatigue erosion <i>F(t) = 1 &minus; A<sub>crowd</sub></i>.", table_cell)
        ],
        [
            Paragraph("<b>Exogenous Controls</b>", table_cell_bold),
            Paragraph("<code>composite_mobility_mob</code> (retail + transit + work) / 300,<br/><code>oxcgrt_stringency_index</code>, <code>oxcgrt_mask_mandate</code>", table_cell_code),
            Paragraph("<code>FLOAT64</code> in [&minus;1.0, 0.5]<br/>Google Community Mobility &amp;<br/>OxCGRT legal orders (0–3)", table_cell),
            Paragraph("Drives baseline Model 3 (&beta;<sub>exo</sub>) and isolates autonomous behavior from legal lockdown mandates.", table_cell)
        ]
    ]

    t_schema = Table(schema_table_data, colWidths=[98, 172, 126, 136])
    t_schema.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_teal),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 2.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 4.5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4.5),
    ]))
    story.append(t_schema)

    # Page 3 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: THE THREE CORE RESEARCH TRACKS: FORMULATIONS & MATHEMATICS
    # =========================================================================
    story.append(Paragraph("6. The Three Core Research Tracks: Mathematical Formulations &amp; Proofs", h1_style))
    story.append(Paragraph(
        "To satisfy the rigorous standards of the Department of Mathematics &amp; Statistics, all models resolve the prior dimensional and physical inconsistencies discovered in our forensic audit:",
        body_style
    ))
    story.append(Spacer(1, 1))

    # Figure 3: Three Tracks Architecture Diagram
    story.append(Image(fig3_path, width=532, height=106))
    story.append(Spacer(1, 2.0))

    # Track A Details Card
    track_a_content = [
        Paragraph("<b>Track A: Endogenous Severity-Memory SEIR-H vs. Exogenous Mobility (Model 2 vs. Model 3)</b>", callout_title),
        Paragraph("<b>Dimensional Correction (Audit-5 &amp; 6):</b> Prior attempts equated hospital stock <i>H(t)</i> directly with daily admissions (a 10x dimensional error). We calibrate simulated daily admissions <i>Adm<sub>sim</sub>(t) = &rho;&gamma;I(t)</i> against Delphi HHS daily admissions, normalized by reference baseline <i>A<sub>ref</sub> = 10<sup>&minus;3</sup>N</i> (100 admissions/day per 100k):", callout_body),
        Paragraph("<b>The Governing System:</b><br/>"
                  "&bull; dS/dt = &minus;[&beta;<sub>0</sub> / (1 + k&middot;M(t))] &middot; (S&middot;I / N)<br/>"
                  "&bull; dE/dt = [&beta;<sub>0</sub> / (1 + k&middot;M(t))] &middot; (S&middot;I / N) &minus; &sigma;&middot;E<br/>"
                  "&bull; dI/dt = &sigma;&middot;E &minus; &gamma;&middot;I, &nbsp;&nbsp; dH/dt = &rho;&middot;&gamma;&middot;I &minus; &delta;&middot;H (bed stock), &nbsp;&nbsp; dR/dt = (1&minus;&rho;)&gamma;&middot;I + &delta;&middot;H<br/>"
                  "&bull; dM/dt = &eta; &middot; [Adm<sub>sim</sub>(t) / A<sub>ref</sub> &minus; M(t)], &nbsp;&nbsp; Adm<sub>sim</sub>(t) = &rho;&middot;&gamma;&middot;I(t) (daily flow admissions)",
                  ParagraphStyle('EqStyleA', fontName=MAIN_FONT, fontSize=7.0, leading=9.2, textColor=colors.HexColor("#0369A1"))),
        Paragraph("<b>Observation Link (Audit-7):</b> Maps latent perceived risk <i>M(t)</i> in [0, 2] to Delphi survey adherence <i>M<sub>obs</sub>(t)</i> in [0, 1] without scaling distortions: <i>M<sub>obs, sim</sub>(t) = 0.20 + 0.75 &middot; [M(t) / (M(t) + 0.50)]</i>.<br/>"
                  "<b>Exogenous Benchmark (Model 3):</b> <i>&beta;<sub>exo</sub>(t) = &beta;<sub>0</sub> max(0.05, 1 + &alpha;&middot;Mob(t))</i>. We test the hypothesis that endogenous feedback outperforms exogenous mobility because GPS foot-traffic fails to capture indoor masking and personal caution after mid-2020.", callout_body)
    ]
    t_track_a = Table([[track_a_content]], colWidths=[532])
    t_track_a.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_secondary),
        ('TOPPADDING', (0, 0), (-1, -1), 2.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_track_a)
    story.append(Spacer(1, 2.0))

    # Track B Details Card
    track_b_content = [
        Paragraph("<b>Track B: Behavioral Fatigue &amp; Rebound Bifurcations (SEIR-H-F &amp; SIRS-H-F, Model 4)</b>", callout_title),
        Paragraph("<b>Burnout Dynamics:</b> Vigilance cannot be sustained indefinitely. Cumulative fatigue <i>F(t)</i> erodes protective adherence:<br/>"
                  "&bull; dS/dt = &minus;[&beta;<sub>0</sub> / (1 + k&middot;M&middot;e<sup>&minus;&lambda;F</sup>)] &middot; (S&middot;I / N) &nbsp; [+ &omega;&middot;R in SIRS], &nbsp;&nbsp; dF/dt = &mu;&middot;M &minus; &theta;&middot;F",
                  ParagraphStyle('EqStyleB', fontName=MAIN_FONT, fontSize=7.0, leading=9.2, textColor=colors.HexColor("#5B21B6"))),
        Paragraph("<b>Mathematical Rigor: Transient Rebounds vs. Authentic Hopf Bifurcations (Audit-8):</b><br/>"
                  "1. <b>In Closed Systems (SEIR-H-F, <i>dS/dt &le; 0</i>):</b> No non-trivial endemic equilibrium exists. Waves are <b>transient damped bursts</b> occurring if and only if <i>S(t<sub>trough</sub>) &gt; N / R<sub>0</sub></i> and public fear discounts below the epidemic threshold: <i>k M e<sup>&minus;&lambda;F</sup> &lt; (R<sub>0</sub> S / N &minus; 1)</i>.<br/>"
                  "2. <b>In Waning Immunity Systems (SIRS-H-F, <i>dS/dt = &minus;&beta;SI/N + &omega;R</i>):</b> The system admits a non-trivial steady state (<i>S*, I*, M*, F*</i>) with <i>M* = &rho;&gamma;I*/A<sub>ref</sub></i> and <i>F* = (&mu;/&theta;)M*</i>. Linearizing the 5D Jacobian reveals complex conjugate eigenvalues crossing the imaginary axis at critical fatigue rate: <b>&mu;<sub>c</sub> = (&theta;/&lambda;) &middot; [(&gamma;(R<sub>0</sub> &minus; 1) + &eta;kM*) / (&eta;kM*)]</b>, proving an authentic <b>supercritical Hopf bifurcation</b> that generates stable limit-cycle oscillations.", callout_body)
    ]
    t_track_b = Table([[track_b_content]], colWidths=[532])
    t_track_b.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_purple),
        ('TOPPADDING', (0, 0), (-1, -1), 2.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_track_b)
    story.append(Spacer(1, 2.0))

    # Track C Details Card (Complete ODE System with S, V, I, R, M)
    track_c_content = [
        Paragraph("<b>Track C: Vaccine Risk Compensation &amp; Safety Thresholds &epsilon;* (Model 5)</b>", callout_title),
        Paragraph("<b>Behavioral Disinhibition (The Seatbelt Effect):</b> Vaccinated citizens feel protected and relax caution (<i>k<sub>V</sub> &lt; k<sub>S</sub></i>):<br/>"
                  "&bull; dS/dt = &minus;[&beta;<sub>0</sub> / (1 + k<sub>S</sub>&middot;M)] &middot; (S&middot;I / N) &minus; &nu;(t)&middot;S, &nbsp;&nbsp; dV/dt = &nu;(t)&middot;S &minus; (1 &minus; &epsilon;)[&beta;<sub>0</sub> / (1 + k<sub>V</sub>&middot;M)] &middot; (V&middot;I / N)<br/>"
                  "&bull; dI/dt = [&beta;<sub>0</sub> / (1 + k<sub>S</sub>&middot;M)] &middot; (S&middot;I / N) + (1 &minus; &epsilon;)[&beta;<sub>0</sub> / (1 + k<sub>V</sub>&middot;M)] &middot; (V&middot;I / N) &minus; &gamma;&middot;I<br/>"
                  "&bull; dR/dt = &gamma;&middot;I, &nbsp;&nbsp; dM/dt = &eta; &middot; [&rho;&middot;&gamma;&middot;I / A<sub>ref</sub> &minus; M], &nbsp;&nbsp; where &nu;(t) = daily_vax(t) / N is the empirical rollout rate.",
                  ParagraphStyle('EqStyleC', fontName=MAIN_FONT, fontSize=7.0, leading=9.2, textColor=colors.HexColor("#92400E"))),
        Paragraph("<b>Analytical Safety Threshold Derivation:</b> For vaccination to strictly decrease transmission per contact (&lambda;<sub>V</sub> &lt; &lambda;<sub>S</sub>):<br/>"
                  "<b>&epsilon; &gt; &epsilon;*(M) = [(k<sub>S</sub> &minus; k<sub>V</sub>) &middot; M] / [1 + k<sub>S</sub> &middot; M]</b>.<br/>"
                  "<b>Policy Rule:</b> If vaccine transmission efficacy &epsilon; is below &epsilon;*, premature abandonment of non-pharmaceutical precautions accelerates infection spread, resulting in higher peak hospitalizations than a slower rollout with maintained vigilance.", callout_body)
    ]
    t_track_c = Table([[track_c_content]], colWidths=[532])
    t_track_c.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_amber),
        ('TOPPADDING', (0, 0), (-1, -1), 2.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_track_c)
    story.append(Spacer(1, 2.0))

    # Mathematical Parameter Dictionary & Calibration Domain Table (Clean ASCII formatting)
    param_table_data = [
        [
            Paragraph("Symbol", table_header),
            Paragraph("Biological &amp; Behavioral Meaning", table_header),
            Paragraph("Dimensions &amp; Scaling", table_header),
            Paragraph("Calibration Range / Baseline", table_header),
            Paragraph("Empirical Constraint", table_header)
        ],
        [
            Paragraph("&beta;<sub>0</sub>", table_cell_bold),
            Paragraph("Baseline contact transmission rate", table_cell),
            Paragraph("day<sup>&minus;1</sup>", table_cell_code),
            Paragraph("[0.20, 0.60] (<i>R</i><sub>0</sub> = 2.0–6.0)", table_cell),
            Paragraph("Early March 2020 exponential slope", table_cell)
        ],
        [
            Paragraph("&sigma;, &gamma;", table_cell_bold),
            Paragraph("Latent incubation &amp; infectious recovery", table_cell),
            Paragraph("day<sup>&minus;1</sup>", table_cell_code),
            Paragraph("&sigma; = 0.20 (5d), &gamma; = 0.10 (10d)", table_cell),
            Paragraph("Clinical CDC/WHO consensus", table_cell)
        ],
        [
            Paragraph("&rho;, &delta;", table_cell_bold),
            Paragraph("Severe clinical fraction &amp; discharge rate", table_cell),
            Paragraph("dim-less, day<sup>&minus;1</sup>", table_cell_code),
            Paragraph("[0.015, 0.060], &delta; = 0.10", table_cell),
            Paragraph("HHS daily hospital admissions", table_cell)
        ],
        [
            Paragraph("<i>k, k<sub>S</sub>, k<sub>V</sub></i>", table_cell_bold),
            Paragraph("Fear sensitivity (unvaccinated vs vax)", table_cell),
            Paragraph("dimensionless", table_cell_code),
            Paragraph("[2.0, 50.0] (<i>k<sub>V</sub> &lt; k<sub>S</sub></i>)", table_cell),
            Paragraph("Joint fit: Admissions + CTIS masking", table_cell)
        ],
        [
            Paragraph("&eta; (&tau; = 1/&eta;)", table_cell_bold),
            Paragraph("Memory decay rate (memory horizon &tau;)", table_cell),
            Paragraph("day<sup>&minus;1</sup>, days", table_cell_code),
            Paragraph("[0.008, 0.150] (&tau; = 7–125d)", table_cell),
            Paragraph("Delphi CTIS mask adoption phase lag", table_cell)
        ],
        [
            Paragraph("<i>A</i><sub>ref</sub>", table_cell_bold),
            Paragraph("Admission reference scaling threshold", table_cell),
            Paragraph("persons / day", table_cell_code),
            Paragraph("10<sup>&minus;3</sup> <i>N</i> (100 / day per 100k)", table_cell),
            Paragraph("Normalizes perceived risk <i>M(t)</i> ~ O(1)", table_cell)
        ],
        [
            Paragraph("&mu;, &theta;, &lambda;", table_cell_bold),
            Paragraph("Fatigue accumulation, recovery, discount", table_cell),
            Paragraph("day<sup>&minus;1</sup>, day<sup>&minus;1</sup>, dim-less", table_cell_code),
            Paragraph("&mu;:[0.01, 0.05], &theta;:[0.005, 0.02], &lambda;:[0.5, 3]", table_cell),
            Paragraph("YouGov crowd avoidance decay", table_cell)
        ],
        [
            Paragraph("&epsilon;, &epsilon;*(<i>M</i>)", table_cell_bold),
            Paragraph("Vaccine transmission efficacy &amp; safety limit", table_cell),
            Paragraph("dimensionless [0, 1]", table_cell_code),
            Paragraph("[0.50, 0.95], &epsilon;* = (k<sub>S</sub>&minus;k<sub>V</sub>)M/(1+k<sub>S</sub>M)", table_cell),
            Paragraph("OWID vaccination rollout velocity &nu;(<i>t</i>)", table_cell)
        ]
    ]

    t_param = Table(param_table_data, colWidths=[68, 148, 102, 114, 100])
    t_param.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 1.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 4.0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4.0),
    ]))
    story.append(t_param)

    # Page 4 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 5: THE 6-PHASE EXECUTION ROADMAP (WEEKS 11-16)
    # =========================================================================
    story.append(Paragraph("7. The 6-Phase Research Execution Roadmap (Weeks 11 to 16)", h1_style))
    story.append(Paragraph(
        "The project is structured into six sequential, tightly coupled engineering and mathematical phases spanning the remaining six weeks of the academic term. Each phase has concrete code milestones, mathematical targets, and quantitative acceptance criteria:",
        body_style
    ))
    story.append(Spacer(1, 1))

    # Figure 4: Gantt Chart
    story.append(Image(fig4_path, width=532, height=115))
    story.append(Spacer(1, 3))

    # 6-Phase Detailed Table
    roadmap_data = [
        [
            Paragraph("Phase &amp; Timeline", table_header),
            Paragraph("Core Mathematical &amp; Software Milestones", table_header),
            Paragraph("Target Codebase Modules", table_header),
            Paragraph("Quantitative Deliverable", table_header)
        ],
        [
            Paragraph("<b>Phase 1 &amp; 2</b><br/>Weeks 11.1–11.2<br/><font color='#64748B'>Data Fusion &amp;<br/>Core Engine</font>", table_cell_bold),
            Paragraph("• Build automated connectors for Delphi, YouGov, OxCGRT, Mobility, OWID.<br/>"
                      "• Execute Delphi CTIS mask splicing across 2021-02-08 break.<br/>"
                      "• Apply 14-day Gaussian kernel to smooth Maryland YouGov survey sparsity.<br/>"
                      "• Implement all 5 ODE models with SciPy <code>solve_ivp</code> (DOP853/RK45).<br/>"
                      "• Implement Funk et al. awareness equations in <code>06_awareness_model.ipynb</code>.", table_cell),
            Paragraph("<code>src/data_ingestion.py</code><br/>"
                      "<code>src/preprocessing.py</code><br/>"
                      "<code>src/models.py</code><br/>"
                      "<code>tests/test_models.py</code>", table_cell_code),
            Paragraph("<b>Master Panel:</b> 1,188 rows.<br/>Unit tests passing for conservation: <i>d(S+E+I+H+R)/dt = 0</i>.", table_cell)
        ],
        [
            Paragraph("<b>Phase 3</b><br/>Weeks 12.1–12.2<br/><font color='#64748B'>Calibration &amp;<br/>Blind Exam</font>", table_cell_bold),
            Paragraph("• Build Differential Evolution + L-BFGS-B bounded two-stage optimizer.<br/>"
                      "• Calibrate parameter vector &theta; = (&beta;<sub>0</sub>, <i>k</i>, &eta;, &rho;, <i>I</i><sub>0</sub>) on MD training set.<br/>"
                      "• Execute <b>The Blindfolded Exam</b> on 212-day holdout set (Winter surge).<br/>"
                      "• Benchmark AIC, BIC, MAE, and peak timing error against Google Mobility.<br/>"
                      "• Test spatial generalization on California (<i>N</i> = 39.5M) to verify invariance.", table_cell),
            Paragraph("<code>src/calibration.py</code><br/>"
                      "<code>notebooks/08_endogenous_vs_exogenous_calibration.ipynb</code>", table_cell_code),
            Paragraph("<b>Validation Suite:</b> Proof that &beta;(<i>M</i>) achieves lower MAE and &Delta;AIC &lt; &minus;10 vs. exogenous mobility.", table_cell)
        ],
        [
            Paragraph("<b>Phase 4</b><br/>Weeks 13.1–13.2<br/><font color='#64748B'>Nonlinear Dynamics<br/>&amp; Bifurcations</font>", table_cell_bold),
            Paragraph("• Execute 2D/3D parameter sweeps across <i>k</i> in [2, 50] and &eta; in [0.008, 0.15].<br/>"
                      "• Detect wave peaks via <code>scipy.signal.find_peaks</code> to map wave count regimes.<br/>"
                      "• Compute analytical supercritical Hopf bifurcation boundaries in SIRS-H-F.<br/>"
                      "• Correlate simulated fatigue trajectories against YouGov burnout data.", table_cell),
            Paragraph("<code>src/analysis.py</code><br/>"
                      "<code>notebooks/09_behavioral_fatigue_bifurcation.ipynb</code>", table_cell_code),
            Paragraph("<b>Bifurcation Maps:</b> High-resolution phase portraits and limit-cycle proofs.", table_cell)
        ],
        [
            Paragraph("<b>Phase 5</b><br/>Weeks 14.1–14.2<br/><font color='#64748B'>Vaccine Risk<br/>Compensation</font>", table_cell_bold),
            Paragraph("• Simulate SVIR dynamics with behavioral disinhibition (<i>k<sub>V</sub> &lt; k<sub>S</sub></i>).<br/>"
                      "• Numerically verify the analytical safety threshold &epsilon;*(<i>M</i>).<br/>"
                      "• Construct 2D heatmap contour tables mapping critical vaccine efficacy vs. contact surges across varying baseline transmission intensities.", table_cell),
            Paragraph("<code>src/analysis.py</code><br/>"
                      "<code>notebooks/10_vaccine_risk_compensation.ipynb</code>", table_cell_code),
            Paragraph("<b>Safety Matrix:</b> Quantitative decision matrix preventing 'seatbelt effect' hospital surges.", table_cell)
        ],
        [
            Paragraph("<b>Phase 6</b><br/>Weeks 15–16<br/><font color='#64748B'>Synthesis &amp;<br/>Deliverables</font>", table_cell_bold),
            Paragraph("• Develop interactive Scenario Simulator CLI tool and Streamlit GUI.<br/>"
                      "• Author complete academic manuscript formatted for journal submission.<br/>"
                      "• Package automated ReportLab compilation pipeline for reproducible PDF builds.<br/>"
                      "• Finalize test coverage, docstrings, and comprehensive repository <code>README.md</code>.", table_cell),
            Paragraph("<code>src/simulator.py</code><br/>"
                      "<code>run_simulator.py</code><br/>"
                      "<code>report/manuscript.tex</code><br/>"
                      "<code>report/generate_final_report.py</code>", table_cell_code),
            Paragraph("<b>Final Package:</b> Tested open-source Python engine + Academic paper + Simulator.", table_cell)
        ]
    ]

    t_roadmap = Table(roadmap_data, colWidths=[90, 218, 114, 110])
    t_roadmap.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, c_alt_row]),
        ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ('TOPPADDING', (0, 0), (-1, -1), 2.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 4.5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4.5),
    ]))
    story.append(t_roadmap)
    story.append(Spacer(1, 4))

    # Rigorous Acceptance Criteria Card
    crit_content = [
        Paragraph("<b>Mathematical &amp; Numerical Acceptance Criteria for Dr. Lapin's Review</b>", callout_title),
        Paragraph("1. <b>Strict Conservation:</b> Numerical integration satisfies <i>|S(t) + E(t) + I(t) + H(t) + R(t) &minus; N| / N &lt; 10<sup>&minus;10</sup></i> across all <i>t</i>.<br/>"
                  "2. <b>Nonnegativity:</b> All state variables obey <i>y<sub>i</sub>(t) &ge; 0</i> for all <i>t &ge; 0</i> via projection guards.<br/>"
                  "3. <b>Asymptotic Convergence:</b> In the limit <i>k &rarr; 0</i>, trajectories converge to Kermack–McKendrick SIR solutions within <i>10<sup>&minus;6</sup></i> L2 error.<br/>"
                  "4. <b>Dimensional Integrity:</b> Simulated daily admissions <i>Adm<sub>sim</sub>(t) = &rho;&gamma;I(t)</i> match HHS daily inflow units (persons/day).", callout_body)
    ]
    t_crit = Table([[crit_content]], colWidths=[532])
    t_crit.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_emerald),
        ('TOPPADDING', (0, 0), (-1, -1), 3.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_crit)

    # Page 5 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: SOFTWARE ARCHITECTURE, DELIVERABLES & MENTOR DEFENSE CHEAT-SHEET
    # =========================================================================
    story.append(Paragraph("8. Software Engineering Architecture &amp; Production Layout", h1_style))
    story.append(Paragraph(
        "To ensure complete reproducibility and maintainability, the project transitions from experimental notebooks into a fully typed, documented Python package adhering to professional software engineering standards:",
        body_style
    ))
    story.append(Spacer(1, 1))

    # Software Tree & Deliverables 2-Column Table
    tree_text = (
        "<b>Repository Layout (<code>behavioral-epidemic-project</code>):</b><br/>"
        "&bull; <code>data/raw/</code>: Cached downloads (Delphi, YouGov, OxCGRT, Mobility, OWID)<br/>"
        "&bull; <code>data/processed/</code>: <code>master_epidemic_behavior_panel.csv</code> (1,188 rows)<br/>"
        "&bull; <code>src/data_ingestion.py</code>: Live REST/HTTP downloaders &amp; validators<br/>"
        "&bull; <code>src/preprocessing.py</code>: Splicing, Gaussian kernels &amp; master fusion<br/>"
        "&bull; <code>src/models.py</code>: Vectorized ODEs (SEIR, SEIR-H, Exogenous, Fatigue, SVIR)<br/>"
        "&bull; <code>src/calibration.py</code>: DE + L-BFGS-B pipelines &amp; AIC/BIC engines<br/>"
        "&bull; <code>src/analysis.py</code>: 2D parameter sweeps, find_peaks &amp; &epsilon;* thresholds<br/>"
        "&bull; <code>src/visualization.py</code>: Publication-grade 300 DPI Matplotlib templates<br/>"
        "&bull; <code>src/simulator.py</code>: Interactive scenario engine (CLI &amp; Streamlit)<br/>"
        "&bull; <code>tests/test_models.py</code>: Conservation, nonnegativity &amp; asymptotic unit tests<br/>"
        "&bull; <code>report/manuscript.tex</code>: LaTeX submission manuscript<br/>"
        "&bull; <code>report/generate_final_report.py</code>: ReportLab standalone PDF builder"
    )

    deliv_text = (
        "<b>The 4 Concrete Project Deliverables:</b><br/>"
        "<b>1. Open-Source Python Engine:</b> Modular, tested Python package in <code>src/</code> enabling researchers to simulate behavioral epidemic dynamics with verified conservation balance.<br/>"
        "<b>2. Interactive 'What-If' Scenario Simulator:</b> Dual-interface tool (zero-dependency CLI + Streamlit web app) letting decision-makers test policy interventions: <i>'What if public fatigue sets in 60 days earlier?'</i> or <i>'What if an awareness campaign boosts fear sensitivity k by 30%?'</i><br/>"
        "<b>3. Vaccine Risk Compensation Safety Brief:</b> Analytical tables and 2D heatmaps establishing critical efficacy thresholds &epsilon;*(<i>M</i>) to prevent the 'seatbelt effect' during vaccine rollouts.<br/>"
        "<b>4. Peer-Reviewed Academic Manuscript:</b> Complete paper formatted for <i>Epidemics</i> or <i>Dialogues in Health</i> detailing mathematical proofs, empirical calibrations, and benchmark comparisons."
    )

    t_arch = Table([
        [
            Paragraph(tree_text, ParagraphStyle('TreeStyle', fontName=MAIN_FONT, fontSize=7.0, leading=9.4, textColor=c_dark)),
            Paragraph(deliv_text, ParagraphStyle('DelivStyle', fontName=MAIN_FONT, fontSize=7.2, leading=9.6, textColor=c_dark))
        ]
    ], colWidths=[256, 276])
    t_arch.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), c_alt_row),
        ('BACKGROUND', (1, 0), (1, 0), colors.HexColor("#F0FDF4")),
        ('BOX', (0, 0), (0, 0), 0.5, c_border),
        ('BOX', (1, 0), (1, 0), 0.5, colors.HexColor("#BBF7D0")),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_arch)
    story.append(Spacer(1, 3.5))

    # Section 9: Mentor Review & Defense Preparation Cheat-Sheet
    story.append(Paragraph("9. Mentor Review &amp; Defense Preparation: Anticipating Critical Questions", h1_style))

    q1 = [
        Paragraph("<b>Q1 (Dimensional Rigor): 'How do you reconcile daily hospital admissions (a flow) with bed capacity (a stock)?'</b>", callout_title),
        Paragraph("<b>Defense:</b> Prior studies suffered a 10x dimensional error by fitting bed stock <i>H(t)</i> directly to admissions data. In our corrected system, daily admissions is strictly a flow variable: <i>Adm<sub>sim</sub>(t) = &rho;&gamma;I(t)</i> (persons/day). This flow drives risk accumulation via <i>dM/dt = &eta;[Adm<sub>sim</sub> / A<sub>ref</sub> &minus; M]</i>, scaled by state threshold <i>A<sub>ref</sub> = 10<sup>&minus;3</sup>N</i>. Bed stock <i>H(t)</i> evolves independently via <i>dH/dt = Adm<sub>sim</sub> &minus; &delta;H</i>.", callout_body)
    ]
    t_q1 = Table([[q1]], colWidths=[532])
    t_q1.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.0, c_secondary),
        ('TOPPADDING', (0, 0), (-1, -1), 2.8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.8),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_q1)
    story.append(Spacer(1, 2.5))

    q2 = [
        Paragraph("<b>Q2 (Identifiability): 'Can we uniquely identify fear sensitivity k and memory duration &tau; = 1/&eta; without colinearity?'</b>", callout_title),
        Paragraph("<b>Defense:</b> Calibrating solely against infections creates parameter unidentifiability. We break colinearity via a <b>joint objective function</b>: hospital admissions constrain peak amplitude attenuation (governed by <i>k</i>), while continuous CMU Delphi survey mask adherence constrains the phase lag between case surges and protective adoption (governed by &tau; = 1/&eta;). Both parameters have distinct physical signatures in phase space.", callout_body)
    ]
    t_q2 = Table([[q2]], colWidths=[532])
    t_q2.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.0, c_teal),
        ('TOPPADDING', (0, 0), (-1, -1), 2.8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.8),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_q2)
    story.append(Spacer(1, 2.5))

    q3 = [
        Paragraph("<b>Q3 (Dynamical Rigor): 'Can a closed SEIR system undergo a true Hopf bifurcation into limit cycles?'</b>", callout_title),
        Paragraph("<b>Defense:</b> In a closed compartmental system without birth/death or waning immunity, <i>dS/dt &le; 0</i> monotonically, so no non-trivial equilibrium exists; multi-wave peaks are <b>transient damped wave packets</b>. A true supercritical Hopf bifurcation requires waning immunity (SIRS-H-F) or vital dynamics, where the 5D Jacobian exhibits complex conjugate eigenvalues crossing the imaginary axis at &mu;<sub>c</sub>. We explicitly distinguish both regimes.", callout_body)
    ]
    t_q3 = Table([[q3]], colWidths=[532])
    t_q3.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.0, c_purple),
        ('TOPPADDING', (0, 0), (-1, -1), 2.8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.8),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_q3)
    story.append(Spacer(1, 2.5))

    q4 = [
        Paragraph("<b>Q4 (Benchmark Superiority): 'Why will endogenous feedback outperform exogenous Google mobility data?'</b>", callout_title),
        Paragraph("<b>Defense:</b> Smartphone GPS mobility measures physical displacement (how many people entered retail shops). It cannot measure whether they wore N95 masks, opened windows, or kept distance. Peer-reviewed findings (Tulchinsky et al., 2024) proved that after mid-2020, mobility completely decoupled from transmission. Our model measures the psychological state—perceived risk—which is the true driver of transmission modulation.", callout_body)
    ]
    t_q4 = Table([[q4]], colWidths=[532])
    t_q4.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), c_light),
        ('BOX', (0, 0), (-1, -1), 0.5, c_border),
        ('LINEBEFORE', (0, 0), (0, -1), 3.0, c_amber),
        ('TOPPADDING', (0, 0), (-1, -1), 2.8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.8),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_q4)
    story.append(Spacer(1, 3))

    # Section 10: Selected Literature
    story.append(Paragraph("10. Foundational Literature Grounding", h1_style))
    story.append(Paragraph("1. <b>Mahmud, A. S. et al. (2025).</b> Adaptive human behavior and delays in information availability autonomously modulate epidemic waves. <i>PNAS Nexus</i>, 4(4), pgae123. PMC12107549.", ref_style))
    story.append(Paragraph("2. <b>Tulchinsky, A., Lin, G., Hamilton, A. et al. (2024).</b> Quantifying the impact of prevalence-dependent adaptive behavior on COVID-19 transmission: A modeling case study in Maryland. <i>Epidemics</i>, 49, 100798. PMID: 39418933.", ref_style))
    story.append(Paragraph("3. <b>Hamilton, A., Haghpanah, F. et al. (2024).</b> Incorporating endogenous human behavior in models of COVID-19 transmission: A systematic review. <i>Dialogues in Health</i>, 3, 100185. PMID: 38813579.", ref_style))
    story.append(Paragraph("4. <b>Espinoza, B., Chen, J., Orr, M. et al. (2025).</b> The impact of risk compensation adaptive behavior on final epidemic size. <i>Math Biosci</i>, 380, 109355. PMID: 39753191.", ref_style))
    story.append(Spacer(1, 2.5))

    # Immediate Action Items Card (Fills Page 6 Void gracefully)
    actions_content = [
        Paragraph("<b>Immediate Action Items &amp; Mentor Checkpoint Schedule (Weeks 11–12 Kickoff)</b>", callout_title),
        Paragraph("• <b>Week 11 Milestone 1.1–1.3:</b> Deploy <code>src/data_ingestion.py</code> to pull raw feeds from Delphi, YouGov, OxCGRT, Mobility, and OWID; compile <code>data/processed/master_epidemic_behavior_panel.csv</code> (1,188 observations).<br/>"
                  "• <b>Week 11 Milestone 2.1–2.2:</b> Complete Phase III deliverable <code>notebooks/06_awareness_model.ipynb</code> (Funk et al. awareness ODEs); implement vectorized models in <code>src/models.py</code> with conservation unit tests in <code>tests/test_models.py</code>.<br/>"
                  "• <b>Week 12 Mentor Check-in:</b> Review Differential Evolution calibration loss surfaces and out-of-sample holdout forecasting metrics (&Delta;AIC &lt; &minus;10 vs. Google Mobility) on Maryland with Dr. Lapin.<br/>"
                  "• <b>Weeks 13–16 Checkpoints:</b> Parameter sweeps for Hopf limit cycles (W13), vaccine risk compensation &epsilon;* matrix (W14), interactive Scenario Simulator CLI/Streamlit (W15), and manuscript finalization (W16).", callout_body)
    ]
    t_actions = Table([[actions_content]], colWidths=[532])
    t_actions.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F0FDF4")),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#BBF7D0")),
        ('LINEBEFORE', (0, 0), (0, -1), 3.5, c_emerald),
        ('TOPPADDING', (0, 0), (-1, -1), 3.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_actions)
    story.append(Spacer(1, 3))

    # Bottom Sign-Off Strip
    signoff_data = [
        [
            Paragraph("<b>Project Status:</b> Blueprint &amp; Data Pipeline Verified &nbsp;|&nbsp; Mathematical Formulations Dimensionally Sound &nbsp;|&nbsp; Ready for Mentor Review",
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
    print(f"Workflow guide PDF successfully created at: {output_path}")


if __name__ == '__main__':
    target = os.path.abspath(r"C:\Users\neema\OneDrive\Documents\behavioral-epidemic-project\report\behavioral_epidemic_project_workflow_guide.pdf")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    create_workflow_guide_pdf(target)
