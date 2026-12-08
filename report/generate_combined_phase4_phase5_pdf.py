import os
import sys

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

# -------------------------------------------------------------------------
# 1. Font Registration & Setup (SegoeUI for clean Unicode + zero missing glyphs)
# -------------------------------------------------------------------------
MAIN_FONT = 'Helvetica'
MAIN_BOLD = 'Helvetica-Bold'
MAIN_ITALIC = 'Helvetica-Oblique'
MAIN_BOLD_ITALIC = 'Helvetica-Bold'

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
        MAIN_BOLD_ITALIC = 'SegoeUI-BoldItalic' if os.path.exists(windows_segoe_bi) else 'SegoeUI-Bold'
    except Exception as e:
        print(f"Font registration fallback: {e}")


# -------------------------------------------------------------------------
# 2. Two-Pass Canvas for 'Page X of Y' & Running Headers/Footers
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
        self.setFont(MAIN_FONT, 8.0)
        self.setFillColor(colors.HexColor("#64748B"))

        if self._pageNumber > 1:
            self.drawString(36, 756, "COMBINED PHASE 4 & PHASE 5 FINDINGS: SIMPLE PLAIN-ENGLISH GUIDE")
            self.drawRightString(576, 756, "BEHAVIORAL EPIDEMIC MODELING")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.6)
            self.line(36, 750, 576, 750)

        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(36, 38, 576, 38)

        self.drawString(36, 26, "Behavioral Epidemic Modeling | Phase 4 (Burnout Waves) & Phase 5 (Vaccine Seatbelt Effect)")
        self.drawRightString(576, 26, f"Page {self._pageNumber} of {page_count}")
        self.restoreState()


# -------------------------------------------------------------------------
# 3. Document Builder
# -------------------------------------------------------------------------
def generate_combined_phase4_phase5_pdf(output_pdf_path):
    report_dir = os.path.dirname(os.path.abspath(output_pdf_path))
    project_root = os.path.abspath(os.path.join(report_dir, '..'))
    figures_dir = os.path.join(project_root, 'figures')

    fig_p4_closed = os.path.join(figures_dir, '09_closed_fatigue_transient_waves.png')
    fig_p4_loops = os.path.join(figures_dir, '09_sirs_limit_cycle_phase_portrait.png')
    fig_p4_yougov = os.path.join(figures_dir, '09_empirical_fatigue_validation.png')
    fig_p5_traj = os.path.join(figures_dir, '10_seatbelt_paradox_trajectories.png')
    fig_p5_map = os.path.join(figures_dir, '10_risk_compensation_2d_contours.png')
    fig_p5_owid = os.path.join(figures_dir, '10_empirical_owid_svir_counterfactuals.png')

    doc = SimpleDocTemplate(
        output_pdf_path,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=42,
        bottomMargin=44
    )

    styles = getSampleStyleSheet()

    # Palette
    c_primary = colors.HexColor("#0F2942")     # Oxford Navy
    c_secondary = colors.HexColor("#0284C7")   # Cerulean Blue
    c_teal = colors.HexColor("#0D9488")        # Teal
    c_emerald = colors.HexColor("#059669")     # Emerald
    c_amber = colors.HexColor("#D97706")       # Amber
    c_crimson = colors.HexColor("#DC2626")     # Crimson
    c_purple = colors.HexColor("#7C3AED")      # Purple
    c_dark = colors.HexColor("#1E293B")
    c_muted = colors.HexColor("#64748B")
    c_light = colors.HexColor("#F8FAFC")
    c_alt_row = colors.HexColor("#F1F5F9")
    c_border = colors.HexColor("#CBD5E1")

    doc_title_style = ParagraphStyle(
        'DocTitle', parent=styles['Normal'], fontName=MAIN_BOLD,
        fontSize=14.0, leading=17.5, textColor=c_primary, spaceAfter=3.0
    )
    doc_subtitle_style = ParagraphStyle(
        'DocSub', parent=styles['Normal'], fontName=MAIN_BOLD,
        fontSize=8.8, leading=11.5, textColor=c_secondary, spaceAfter=5.0
    )
    h1_style = ParagraphStyle(
        'H1', parent=styles['Normal'], fontName=MAIN_BOLD,
        fontSize=10.2, leading=13.0, textColor=c_primary,
        spaceBefore=5.0, spaceAfter=3.0, keepWithNext=True
    )
    body_style = ParagraphStyle(
        'Body', parent=styles['Normal'], fontName=MAIN_FONT,
        fontSize=8.4, leading=11.4, textColor=c_dark,
        alignment=TA_LEFT, spaceAfter=3.2
    )
    callout_title = ParagraphStyle(
        'CalloutTitle', parent=styles['Normal'], fontName=MAIN_BOLD,
        fontSize=8.6, leading=11.2, textColor=c_primary, spaceAfter=2.0
    )
    callout_body = ParagraphStyle(
        'CalloutBody', parent=styles['Normal'], fontName=MAIN_FONT,
        fontSize=8.0, leading=10.8, textColor=c_dark, spaceAfter=1.0
    )
    eq_display_style = ParagraphStyle(
        'EqDisplay', parent=styles['Normal'], fontName=MAIN_BOLD,
        fontSize=10.4, leading=13.5, textColor=c_primary,
        alignment=TA_CENTER, spaceAfter=2.0
    )
    table_header = ParagraphStyle(
        'TblHdr', parent=styles['Normal'], fontName=MAIN_BOLD,
        fontSize=7.6, leading=9.8, textColor=colors.white, alignment=TA_LEFT
    )
    table_cell = ParagraphStyle(
        'TblCell', parent=styles['Normal'], fontName=MAIN_FONT,
        fontSize=7.5, leading=9.8, textColor=c_dark, alignment=TA_LEFT
    )
    table_cell_bold = ParagraphStyle(
        'TblCellBold', parent=table_cell, fontName=MAIN_BOLD, textColor=c_primary
    )
    caption_style = ParagraphStyle(
        'Caption', parent=styles['Normal'], fontName=MAIN_ITALIC,
        fontSize=7.4, leading=9.8, textColor=c_muted,
        alignment=TA_LEFT, spaceBefore=2.5, spaceAfter=3.5
    )

    story = []

    def make_callout(title_text, body_html, border_col=c_secondary, bg_col=colors.HexColor("#F0F9FF"), pad_v=4.5):
        content = [
            Paragraph(f"<b>{title_text}</b>", callout_title),
            Paragraph(body_html, callout_body)
        ]
        t = Table([[content]], colWidths=[540])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), bg_col),
            ('BOX', (0, 0), (-1, -1), 0.8, border_col),
            ('TOPPADDING', (0, 0), (-1, -1), pad_v),
            ('BOTTOMPADDING', (0, 0), (-1, -1), pad_v),
            ('LEFTPADDING', (0, 0), (-1, -1), 7.0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 7.0),
        ]))
        return t

    def make_equation_card(eq_text, subtitle_text, explain_html, border_col=c_teal, bg_col=colors.HexColor("#F0FDFA")):
        content = [
            Paragraph(eq_text, eq_display_style),
            Paragraph(
                f"<font color='#0D9488'><b>{subtitle_text}</b></font>",
                ParagraphStyle('EqSub', parent=callout_title, alignment=TA_CENTER, fontSize=7.8, leading=10.0, spaceAfter=2.0)
            ),
            Paragraph(explain_html, callout_body)
        ]
        t = Table([[content]], colWidths=[540])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), bg_col),
            ('BOX', (0, 0), (-1, -1), 0.8, border_col),
            ('TOPPADDING', (0, 0), (-1, -1), 4.0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4.0),
            ('LEFTPADDING', (0, 0), (-1, -1), 7.0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 7.0),
        ]))
        return t

    def styled_table(data, col_widths, highlight_last=False, pad_v=3.2):
        tbl = Table(data, colWidths=col_widths)
        cmds = [
            ('BACKGROUND', (0, 0), (-1, 0), c_primary),
            ('GRID', (0, 0), (-1, -1), 0.5, c_border),
            ('TOPPADDING', (0, 0), (-1, -1), pad_v),
            ('BOTTOMPADDING', (0, 0), (-1, -1), pad_v),
            ('LEFTPADDING', (0, 0), (-1, -1), 5.0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5.0),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]
        for r in range(1, len(data)):
            if highlight_last and r == len(data) - 1:
                cmds.append(('BACKGROUND', (0, r), (-1, r), colors.HexColor("#FEF2F2")))
            elif r % 2 == 1:
                cmds.append(('BACKGROUND', (0, r), (-1, r), c_light))
            else:
                cmds.append(('BACKGROUND', (0, r), (-1, r), colors.white))
        tbl.setStyle(TableStyle(cmds))
        return tbl

    # =========================================================================
    # PAGE 1: BIG PICTURE & ALL KEY FINDINGS AT A GLANCE
    # =========================================================================
    story.append(Paragraph("Why Waves Come Back & When Vaccines Backfire", doc_title_style))
    story.append(Paragraph(
        "COMBINED PHASE 4 & PHASE 5 FINDINGS GUIDE  |  ONLY THE RESULTS, IN PLAIN ENGLISH  |  MARYLAND (6.2M) & CALIFORNIA (39.5M)",
        doc_subtitle_style
    ))

    story.append(make_callout(
        "The Big Idea Behind Phases 4 & 5",
        "Earlier (Phases 2–3), we discovered that humans behave like a <b>Living Thermostat</b>: when hospital admissions rise, people get scared, put on masks, and slow the virus down. "
        "That explained why COVID waves slowed down—but left <b>two huge real-world mysteries</b>:<br/>"
        "<b>• Phase 4 Question (Pandemic Burnout):</b> If fear stops a wave, why do huge second, third, and fourth waves keep coming back?<br/>"
        "<b>• Phase 5 Question (The Seatbelt Effect):</b> When vaccines roll out, what happens if vaccinated people stop wearing masks too soon?",
        border_col=c_primary, bg_col=colors.HexColor("#EFF6FF"), pad_v=5.0
    ))
    story.append(Spacer(1, 5))

    story.append(Paragraph("1. Plain-English Dictionary (Every Word You Need)", h1_style))
    gloss_data = [
        [Paragraph("<b>Term Used</b>", table_header), Paragraph("<b>Everyday Nickname</b>", table_header), Paragraph("<b>What It Actually Means</b>", table_header)],
        [Paragraph("<b>Behavioral Fatigue (<i>F</i>)</b>", table_cell_bold), Paragraph("Mask Burnout", table_cell), Paragraph("Getting mentally tired of isolating and wearing masks, so you gradually stop protecting yourself.", table_cell)],
        [Paragraph("<b>Closed System (SEIR-H-F)</b>", table_cell_bold), Paragraph("One-and-Done Immunity", table_cell), Paragraph("A world where getting sick once protects you forever—waves can bounce once or twice, then die out.", table_cell)],
        [Paragraph("<b>Open System (SIRS-H-F)</b>", table_cell_bold), Paragraph("Fading Immunity", table_cell), Paragraph("Real life where immunity fades after ~1 year, allowing people to get reinfected again and again.", table_cell)],
        [Paragraph("<b>Hopf Limit Cycle</b>", table_cell_bold), Paragraph("Endless Wave Clockwork", table_cell), Paragraph("A self-repeating boom-and-bust loop: fear rises -> wave drops -> burnout hits -> new wave erupts forever.", table_cell)],
        [Paragraph("<b>Risk Compensation (<i>k</i><sub>V</sub> &lt; <i>k</i><sub>S</sub>)</b>", table_cell_bold), Paragraph("The Seatbelt Effect", table_cell), Paragraph("Just like drivers speed up with seatbelts on, vaccinated people take off masks faster than unvaccinated people.", table_cell)],
        [Paragraph("<b>Safety Threshold (<i>E</i>*)</b>", table_cell_bold), Paragraph("Minimum Safe Block", table_cell), Paragraph("The exact vaccine strength required so that dropping masks after a shot does not make infections go UP.", table_cell)],
    ]
    story.append(styled_table(gloss_data, [120, 120, 300], pad_v=3.4))
    story.append(Spacer(1, 6))

    story.append(Paragraph("2. All 6 Major Findings in One Glance", h1_style))
    summary_data = [
        [Paragraph("<b>Phase</b>", table_header), Paragraph("<b>What We Tested</b>", table_header), Paragraph("<b>Headline Result Found</b>", table_header), Paragraph("<b>Simple Real-World Takeaway</b>", table_header)],
        [Paragraph("<b>Phase 4<br/>(Finding 1)</b>", table_cell_bold),
         Paragraph("Does burnout create second waves when immunity lasts forever?", table_cell),
         Paragraph("<b>Yes—temporary rebounds.</b> Wave 2 peaks at <b>868 adm/day</b> vs <b>312 adm/day</b> in Wave 1 (<b>2.8x larger</b>), then dies to 0.", table_cell),
         Paragraph("Burnout tricks people into relaxing while 89.5% are still unprotected, triggering a huge echo wave.", table_cell)],
        [Paragraph("<b>Phase 4<br/>(Finding 2)</b>", table_cell_bold),
         Paragraph("Does burnout + fading immunity create forever waves?", table_cell),
         Paragraph("<b>Yes—35.8% endless loops!</b> Inside burnout rates 0.037–0.061/d, <b>10.9%</b> of the state swings sick every ~2 yrs.", table_cell),
         Paragraph("When both fear tiredness and fading immunity happen together, COVID becomes a self-sustaining cycle.", table_cell)],
        [Paragraph("<b>Phase 4<br/>(Finding 3)</b>", table_cell_bold),
         Paragraph("Does our burnout equation match real YouGov U.S. surveys?", table_cell),
         Paragraph("<b>Positive match.</b> Correlates with Maryland (<b><i>r</i> = 0.76</b>) &amp; California (<b><i>r</i> = 0.75–0.78</b>) crowd avoidance.", table_cell),
         Paragraph("Real people grew steadily tired of avoiding crowds across 2020–2021 right alongside the math.", table_cell)],
        [Paragraph("<b>Phase 5<br/>(Finding 4)</b>", table_cell_bold),
         Paragraph("Can a leaky vaccine + dropping masks make cases WORSE?", table_cell),
         Paragraph("<b>Yes—Seatbelt Paradox.</b> At 45% block &amp; zero masks, infections jump from <b>15.4% to 52.7%</b>!", table_cell),
         Paragraph("If vaccinated people drop masks while immunity is only partial, they spread virus faster than careful people.", table_cell)],
        [Paragraph("<b>Phase 5<br/>(Finding 5)</b>", table_cell_bold),
         Paragraph("How common is this vaccine backfire zone?", table_cell),
         Paragraph("<b>22.2% danger zone</b> across 361 tests; faster rollout cuts peaks 4x above threshold, doubles them below.", table_cell),
         Paragraph("Strong vaccines (&gt;85% block) crush waves faster; weak blocking (&lt;50%) backfires if masks are dropped.", table_cell)],
        [Paragraph("<b>Phase 5<br/>(Finding 6)</b>", table_cell_bold),
         Paragraph("Did real 2021 states relax masks after getting vaccinated?", table_cell),
         Paragraph("<b>Yes.</b> Calibrated caution dropped <b>35% in MD</b> &amp; <b>65% in CA</b>; severe relaxation adds <b>+8.6%</b> excess cases.", table_cell),
         Paragraph("Keeping masks until high transmission blocking is proven prevents massive post-vaccine late-summer waves.", table_cell)],
    ]
    story.append(styled_table(summary_data, [58, 125, 165, 192], pad_v=3.5))

    # =========================================================================
    # PAGE 2: PHASE 4 FINDING 1 — BURNOUT MAKES WAVE 2 BIGGER THAN WAVE 1
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("Phase 4 — Finding 1: Mask Burnout Causes Giant Rebound Waves", doc_title_style))
    story.append(Paragraph(
        "HOW PUBLIC TIREDNESS TURNS A SMALL SPRING WAVE INTO A MASSIVE 2.8x LARGER SECOND WAVE",
        doc_subtitle_style
    ))

    story.append(make_equation_card(
        "Burnout Tank:  F_new = (mu * M) - (theta * F)      |      Shield Power = k * M * exp(-lambda * F)",
        "Plain-English Translation of Phase 4's Core Equation",
        "• <b>Fear Builds Burnout (+mu * M):</b> The longer hospital alerts keep people scared (<i>M</i>), the faster mental fatigue (<i>F</i>) fills up.<br/>"
        "• <b>Calm Lets You Rest (-theta * F):</b> When hospital panic cools off, people recover their patience slowly over weeks.<br/>"
        "• <b>Burnout Shrinks Caution exp(-lambda * F):</b> Even if hospitals start filling again, tired people only put half as much effort into masking—giving the virus an open doorway to surge back!",
        border_col=c_teal, bg_col=colors.HexColor("#F0FDFA")
    ))
    story.append(Spacer(1, 5))

    story.append(Paragraph("3. Why Wave 2 Exploded to 2.8x the Size of Wave 1 (One-and-Done Immunity Test)", h1_style))
    story.append(Paragraph(
        "We tested Maryland (6.2 million people) over 2,000 days across four burnout speeds (from zero burnout <i>mu</i> = 0 up to heavy burnout <i>mu</i> = 0.040/day). "
        "Notice the trick: when Wave 1 scares people early at Day 64 (~312 admissions/day), <b>89.5% of Marylanders have still never been infected</b>. "
        "If people stay patient (<i>mu</i> = 0), Wave 2 stays tiny (97/day). But when heavy burnout erases caution, Wave 2 erupts to <b>868 admissions/day</b> before finally running out of fresh people to infect!",
        body_style
    ))

    p4_t1_data = [
        [Paragraph("<b>Burnout Speed</b>", table_header), Paragraph("<b>Wave 1 Peak</b>", table_header), Paragraph("<b>Pause Between Waves</b>", table_header), Paragraph("<b>Wave 2 Rebound Peak</b>", table_header), Paragraph("<b>Total Population Ever Infected</b>", table_header)],
        [Paragraph("<b>Zero Burnout (0.000)</b>", table_cell_bold), Paragraph("299 adm/d (Day 62)", table_cell), Paragraph("Day 170 (91.3% safe)", table_cell), Paragraph("97 adm/d (Day 274 — small)", table_cell), Paragraph("50.3% (half protected)", table_cell)],
        [Paragraph("<b>Mild Burnout (0.015)</b>", table_cell_bold), Paragraph("303 adm/d (Day 63)", table_cell), Paragraph("Day 161 (90.4% safe)", table_cell), Paragraph("117 adm/d (Day 261 — rising)", table_cell), Paragraph("56.1%", table_cell)],
        [Paragraph("<b>Medium Burnout (0.025)</b>", table_cell_bold), Paragraph("306 adm/d (Day 63)", table_cell), Paragraph("Day 150 (89.8% safe)", table_cell), Paragraph("155 adm/d (Day 251 — notable)", table_cell), Paragraph("61.2%", table_cell)],
        [Paragraph("<b>Heavy Burnout (0.040)</b>", table_cell_bold), Paragraph("312 adm/d (Day 64)", table_cell), Paragraph("Day 130 (89.5% safe)", table_cell), Paragraph("<font color='#DC2626'><b>868 adm/d (Day 387 — 2.8x HUGE!)</b></font>", table_cell), Paragraph("<font color='#DC2626'><b>87.6%</b></font> (then drops to 0)", table_cell)],
    ]
    story.append(styled_table(p4_t1_data, [98, 95, 102, 138, 107], highlight_last=True, pad_v=3.0))
    story.append(Spacer(1, 5))

    if os.path.exists(fig_p4_closed):
        story.append(Image(fig_p4_closed, width=388, height=339, hAlign='CENTER'))
        story.append(Paragraph(
            "<b>Figure 1: How Burnout Sparks a Giant Second Wave (Closed System, Permanent Immunity).</b> "
            "<i>Top:</i> The red line (heavy burnout) slams the brakes at Day 130, then rebounds to 868 hospital admissions/day at Day 387 before hitting zero. "
            "<i>Middle:</i> As red tiredness climbs to 3.7, green shield retention drops nearly to zero. "
            "<i>Bottom:</i> The yellow dot proves contagious spread rises above 1.0 again because almost 90% of people were still vulnerable.",
            caption_style
        ))

    # =========================================================================
    # PAGE 3: PHASE 4 FINDING 2 — ENDLESS WAVE LOOPS WHEN IMMUNITY FADES
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("Phase 4 — Finding 2: Burnout + Fading Immunity = Forever Waves", doc_title_style))
    story.append(Paragraph(
        "TESTING 418 PERMANENT-IMMUNITY SCENARIOS VS. 81 FADING-IMMUNITY SCENARIOS",
        doc_subtitle_style
    ))

    story.append(make_callout(
        "Crucial Discovery: Why Permanent-Immunity Models Still Eventually Reach Zero",
        "Across <b>338 2D tests and 80 3D tests (418 scenarios total)</b> where catching the virus gives permanent immunity, we found <b>ZERO endless wave loops</b>! "
        "Even with giant Wave 2 rebounds, once enough people get sick, the virus runs out of hosts and fades toward zero.<br/>"
        "<b>What turns temporary waves into permanent forever-loops?</b> Adding natural <b>waning immunity (~333 days)</b>! When immunity wears off at the same time people get burnt out on masks, <b>35.8% (29 of 81) scenarios lock into permanent repeating clockwork waves</b>.",
        border_col=c_amber, bg_col=colors.HexColor("#FFFBEB"), pad_v=4.8
    ))
    story.append(Spacer(1, 5))

    story.append(Paragraph("4. The Three Burnout Worlds in a Fading-Immunity Population (6,000-Day Audit)", h1_style))
    p4_t2_data = [
        [Paragraph("<b>Burnout Speed (<i>mu</i>)</b>", table_header), Paragraph("<b>Behavior World</b>", table_header), Paragraph("<b>Sick Share (% Pop)</b>", table_header), Paragraph("<b>What Happens Over Time</b>", table_header)],
        [Paragraph("<b>Low: 0.015 – 0.033</b><br/>(Below 0.0371)", table_cell_bold),
         Paragraph("<font color='#059669'><b>1. Calm Steady State</b></font>", table_cell),
         Paragraph("Steady <b>0.5% – 0.8%</b>", table_cell),
         Paragraph("People keep enough patience with masks that small ripples quickly flatten into a low, calm trickle.", table_cell)],
        [Paragraph("<b>Middle: 0.0371 – 0.0607</b><br/>(Exact Hopf Danger Zone)", table_cell_bold),
         Paragraph("<font color='#DC2626'><b>2. Endless Wave Loop!</b></font>", table_cell),
         Paragraph("<font color='#DC2626'><b>Swings up to 10.9%!</b></font>", table_cell),
         Paragraph("Every ~2.2 years, masks get dropped -> massive hospital spike -> sudden panic -> lockdown fatigue resets -> repeat forever!", table_cell)],
        [Paragraph("<b>Extreme: Above 0.0607</b><br/>(Restabilized Burnout)", table_cell_bold),
         Paragraph("<font color='#D97706'><b>3. Permanent Give-Up</b></font>", table_cell),
         Paragraph("High steady <b>2.2%</b> always sick", table_cell),
         Paragraph("People are permanently numb to news alerts, so the wave cycle stops—leaving constant high disease every day.", table_cell)],
    ]
    story.append(styled_table(p4_t2_data, [110, 108, 92, 230], pad_v=3.5))
    story.append(Spacer(1, 5))

    if os.path.exists(fig_p4_loops):
        story.append(Image(fig_p4_loops, width=445, height=312, hAlign='CENTER'))
        story.append(Paragraph(
            "<b>Figure 2: Inside vs. Outside the Endless Loop Zone (Fading Immunity Over 6,000 Days).</b> "
            "<i>Top:</i> The teal line (low burnout, 0.020) settles quietly to a flat line below 1%. The orange line (danger-zone burnout, 0.045) spikes above 10% every ~800 days forever! "
            "<i>Bottom Left &amp; Right:</i> Plotting sick people vs. fear shows the orange system locked onto an endless closed racetrack loop.",
            caption_style
        ))
    story.append(Spacer(1, 4))

    story.append(make_callout(
        "Side Discovery: Even in Extreme Fear Regimes, Exact Boundaries Hold Cleanly",
        "Even when high fear sensitivity (<i>k</i> = 60) creates multiple overlapping steady states (fold tipping points), exact stability checks still cleanly pinpoint both edges of the wave-loop zone (<i>mu</i> = 0.0514 to 0.0528). "
        "Across all danger-zone loops tested, wave height stays bounded cleanly between <b>6.6% and 10.9%</b> of the population sick at each crest.",
        border_col=c_purple, bg_col=colors.HexColor("#F5F3FF"), pad_v=4.2
    ))

    # =========================================================================
    # PAGE 4: PHASE 4 FINDING 3 — DOES THIS MATCH REAL YOUGOV SURVEYS?
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("Phase 4 — Finding 3: Real-World Check With YouGov Surveys", doc_title_style))
    story.append(Paragraph(
        "COMPARING OUR BURNOUT EQUATION AGAINST 562 DAYS OF REAL CROWD-AVOIDANCE POLLS IN MD & CA",
        doc_subtitle_style
    ))

    story.append(Paragraph(
        "A model only matters if real human beings behave that way. We compared our simulated burnout curve <i>F</i><sub>sim</sub>(<i>t</i>) directly against "
        "<b>YouGov's real U.S. survey index</b> (the share of people reporting they stopped avoiding crowded public places) across <b>Maryland</b> and <b>California</b> from April 2, 2020 to October 15, 2021 (562 days).",
        body_style
    ))
    story.append(Spacer(1, 3))

    p4_t3_data = [
        [Paragraph("<b>State Tested</b>", table_header), Paragraph("<b>Burnout Match (Pearson <i>r</i>)</b>", table_header), Paragraph("<b>Simple Clock-Time Baseline</b>", table_header), Paragraph("<b>Winter Peak Predicted</b>", table_header), Paragraph("<b>Plain-English Meaning</b>", table_header)],
        [Paragraph("<b>Maryland (6.2M)</b>", table_cell_bold),
         Paragraph("<font color='#059669'><b><i>r</i> = 0.759</b></font> (min error fit: <b>0.759</b>)", table_cell),
         Paragraph("<i>r</i> = 0.704", table_cell),
         Paragraph("<b>179 adm/d</b> (MAE 45–71/d)", table_cell),
         Paragraph("Beats pure calendar time! Model fatigue tracks Maryland's growing crowd-return closely.", table_cell)],
        [Paragraph("<b>California (39.5M)</b>", table_cell_bold),
         Paragraph("<b><i>r</i> = 0.745</b> (min error fit: <b>0.780</b>)", table_cell),
         Paragraph("<i>r</i> = 0.785", table_cell),
         Paragraph("<b>1,148 adm/d</b> (MAE 357–569/d)", table_cell),
         Paragraph("Strong positive match (&gt;0.65 target), though straight calendar time slightly beats it in CA.", table_cell)],
    ]
    story.append(styled_table(p4_t3_data, [82, 115, 86, 105, 152], pad_v=3.5))
    story.append(Spacer(1, 5))

    if os.path.exists(fig_p4_yougov):
        story.append(Image(fig_p4_yougov, width=472, height=319, hAlign='CENTER'))
        story.append(Paragraph(
            "<b>Figure 3: Real YouGov Survey Burnout vs. Model Simulation (April 2020 – October 2021).</b> "
            "<i>Left Column:</i> The black solid curve is YouGov's actual survey response (how tired citizens were of avoiding crowds). The red dashed line is our burnout model climbing steadily right alongside reality. Notice the grey shaded box (Sep 29, 2020 – Feb 23, 2021): a 148-day hiatus when YouGov paused polling in the U.S. "
            "<i>Right Column:</i> The blue and dotted green model curves capture the Spring 2020 and Winter 2020–2021 surges.",
            caption_style
        ))
    story.append(Spacer(1, 5))

    story.append(make_callout(
        "Honest Reality Check: What Burnout Explains vs. What It Misses in 2021",
        "1. <b>Survey Gap Limitation:</b> YouGov paused U.S. polling for 148 days over winter 2020–2021 (grey region), so middle points are straight-line bridges.<br/>"
        "2. <b>Why Late-2021 Peaks Differed:</b> Our Phase 4 model tested pure human burnout using <b>one single virus version</b> and <b>no vaccines</b>. Real-world 2021 also had the more contagious Delta variant and massive vaccine rollouts—which is exactly why we moved into <b>Phase 5</b> next!",
        border_col=c_secondary, bg_col=colors.HexColor("#F8FAFC"), pad_v=4.5
    ))

    # =========================================================================
    # PAGE 5: PHASE 5 FINDING 1 — THE SEATBELT PARADOX & SAFETY THRESHOLD E*
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("Phase 5 — Finding 1: The Vaccine 'Seatbelt Paradox'", doc_title_style))
    story.append(Paragraph(
        "WHEN FEELING SAFE AFTER A VACCINE MAKES YOU DROP YOUR GUARD ENOUGH TO BACKFIRE",
        doc_subtitle_style
    ))

    story.append(Paragraph(
        "In traffic safety, engineers noticed that drivers with seatbelts sometimes drove slightly faster—offsetting part of the seatbelt's protection. "
        "In Phase 5, we tested this exact <b>Seatbelt Effect</b> for vaccines: unvaccinated people keep high mask caution (<i>k</i><sub>S</sub>), while vaccinated people relax masks and socializing (<i>k</i><sub>V</sub> &lt; <i>k</i><sub>S</sub>).",
        body_style
    ))

    story.append(make_equation_card(
        "Minimum Safe Vaccine Strength:   E*(M) = [ (k_S - k_V) * M ] / [ 1 + k_S * M ]",
        "The Golden Rule: When Does a Vaccine Help vs. Backfire?",
        "• <b><i>E</i> (Vaccine Block Power):</b> How well the shot stops you from catching and passing on the virus (e.g., 45% vs 88%).<br/>"
        "• <b>(<i>k</i><sub>S</sub> - <i>k</i><sub>V</sub>) (Mask Drop Gap):</b> How much LESS careful vaccinated people are compared to unvaccinated people.<br/>"
        "• <b><i>M</i> (Current Hospital Fear):</b> How dangerous things are outside right now. <b>Rule:</b> If your vaccine's true block <i>E</i> is GREATER than <i>E</i>*, vaccination saves lives. If <i>E</i> drops BELOW <i>E</i>*, vaccinated people mingle so much more without masks that they spread MORE disease than if no one got vaccinated!",
        border_col=c_crimson, bg_col=colors.HexColor("#FEF2F2")
    ))
    story.append(Spacer(1, 4))

    story.append(Paragraph("5. How Strong Does a Vaccine Need to Be? (Exact Policy Decision Table, <i>k</i><sub>S</sub> = 15)", h1_style))
    p5_dec_data = [
        [Paragraph("<b>How Vaccinated People Act</b>", table_header), Paragraph("<b>Calm Time (<i>M</i>=0.20)</b>", table_header), Paragraph("<b>Moderate Wave (<i>M</i>=0.50)</b>", table_header), Paragraph("<b>Severe Surge (<i>M</i>=1.00)</b>", table_header), Paragraph("<b>What It Means in Plain English</b>", table_header)],
        [Paragraph("<b>Keep Masks Same (100%)</b>", table_cell_bold), Paragraph("0.0%", table_cell), Paragraph("0.0%", table_cell), Paragraph("0.0%", table_cell), Paragraph("Any vaccine helps immediately. Zero risk of backfire.", table_cell)],
        [Paragraph("<b>Slightly Relaxed (75%)</b>", table_cell_bold), Paragraph("18.8%", table_cell), Paragraph("22.1%", table_cell), Paragraph("23.4%", table_cell), Paragraph("Very safe—nearly any real vaccine clears 24% easily.", table_cell)],
        [Paragraph("<b>Half as Careful (50%)</b>", table_cell_bold), Paragraph("37.5%", table_cell), Paragraph("44.1%", table_cell), Paragraph("46.9%", table_cell), Paragraph("Safe early on, but risky if a variant drops efficacy under 47%.", table_cell)],
        [Paragraph("<b>Mostly Unmasked (25%)</b>", table_cell_bold), Paragraph("56.3%", table_cell), Paragraph("66.2%", table_cell), Paragraph("70.3%", table_cell), Paragraph("Needs a strong &gt;70% transmission block during surges!", table_cell)],
        [Paragraph("<b>Total Abandonment (0%)</b>", table_cell_bold), Paragraph("<font color='#DC2626'><b>75.0%</b></font>", table_cell), Paragraph("<font color='#DC2626'><b>88.2%</b></font>", table_cell), Paragraph("<font color='#DC2626'><b>93.8%</b></font>", table_cell), Paragraph("<font color='#DC2626'><b>Paradox!</b> Even an 88% vaccine triggers extra waves during surges!</font>", table_cell)],
    ]
    story.append(styled_table(p5_dec_data, [110, 74, 80, 76, 200], highlight_last=True, pad_v=2.8))
    story.append(Spacer(1, 5))

    if os.path.exists(fig_p5_traj):
        story.append(Image(fig_p5_traj, width=420, height=289, hAlign='CENTER'))
        story.append(Paragraph(
            "<b>Figure 4: The Seatbelt Paradox in Action (Maryland Simulation, Total Mask Drop After Vaccination).</b> "
            "<i>Top Left &amp; Right:</i> Without vaccines (black dashed line), <b>15.4%</b> get infected and peak hospital burden is <b>183/day</b>. "
            "If vaccinated people throw away masks at only 45% blocking power (red line), cases EXPLODE to <b>52.7% infected (534 adm/day)</b>! With a strong 88% block (teal line), cases plummet to <b>7.0%</b>. "
            "<i>Bottom Left &amp; Right:</i> Red shading highlights where vaccinated spread exceeds unvaccinated spread; below threshold, faster shots make the peak WORSE!",
            caption_style
        ))

    # =========================================================================
    # PAGE 6: PHASE 5 FINDING 2 — THE DANGER MAP & VELOCITY POLARITY FLIP
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("Phase 5 — Finding 2: Mapping the Safe Zone vs. Danger Zone", doc_title_style))
    story.append(Paragraph(
        "TESTING 361 COMBINATIONS OF VACCINE STRENGTH (30%–95%) AND MASK RELAXATION (0%–100%)",
        doc_subtitle_style
    ))

    story.append(Paragraph(
        "To measure exactly how big the risk-compensation danger zone is, we ran <b>361 full outbreak comparisons</b> pairing rapid daily vaccination (0.5% of susceptible people per day) against zero vaccination, "
        "varying both <b>vaccine blocking strength (30% to 95%)</b> and <b>mask vigilance kept by vaccinees (0% to 100%)</b>.",
        body_style
    ))
    story.append(Spacer(1, 4))

    p5_t2_data = [
        [Paragraph("<b>Testing Condition</b>", table_header), Paragraph("<b>Share in Backfire Zone</b>", table_header), Paragraph("<b>Worst Backfire Surge</b>", table_header), Paragraph("<b>Best Vaccine Protection</b>", table_header), Paragraph("<b>Key Policy Discovery</b>", table_header)],
        [Paragraph("<b>Safe World (E=85%)</b><br/>Rollout 0 -> 1.5%/day", table_cell_bold),
         Paragraph("<font color='#059669'><b>0% Backfire</b></font>", table_cell),
         Paragraph("None", table_cell),
         Paragraph("Peak drops <b>183 -> 44 adm/d</b><br/>Cases drop <b>15.4% -> 1.9%</b>", table_cell),
         Paragraph("Above <i>E</i>*, rolling out vaccines faster strictly crushes EVERY wave metric.", table_cell)],
        [Paragraph("<b>Seatbelt World (E=45%)</b><br/>Rollout 0 -> 1.5%/day", table_cell_bold),
         Paragraph("<font color='#DC2626'><b>100% Backfire</b></font>", table_cell),
         Paragraph("Peak jumps <b>183 -> 386/d</b><br/>Cases jump <b>15.4% -> 38.1%</b>", table_cell),
         Paragraph("None (faster shots hurt!)", table_cell),
         Paragraph("Below <i>E</i>*, faster vaccination WITHOUT mask reminders accelerates the epidemic!", table_cell)],
        [Paragraph("<b>Full 361-Grid Atlas</b><br/>(Flow Scale 10/100k)", table_cell_bold),
         Paragraph("<font color='#DC2626'><b>22.2% Red Zone</b></font>", table_cell),
         Paragraph("<b>+43.9%</b> extra population infected", table_cell),
         Paragraph("<b>-11.0%</b> fewer infected", table_cell),
         Paragraph("Over 1 in 5 combinations backfire when hospital fear is strong and masks drop.", table_cell)],
        [Paragraph("<b>Full 361-Grid Atlas</b><br/>(High Scale 100/100k)", table_cell_bold),
         Paragraph("<b>6.9% Red Zone</b>", table_cell),
         Paragraph("+6.1% extra population infected", table_cell),
         Paragraph("<b>-42.9%</b> fewer infected", table_cell),
         Paragraph("When baseline fear <i>M</i> is smaller, unvaccinated people aren't masking much either, shrinking the paradox.", table_cell)],
    ]
    story.append(styled_table(p5_t2_data, [105, 80, 105, 105, 145], pad_v=3.4))
    story.append(Spacer(1, 6))

    if os.path.exists(fig_p5_map):
        story.append(Image(fig_p5_map, width=528, height=212, hAlign='CENTER'))
        story.append(Paragraph(
            "<b>Figure 5: The 361-Scenario Risk Compensation Atlas (Red = Backfire Surge, Blue = Net Protection).</b> "
            "<i>Bottom-left red triangle:</i> Low vaccine efficacy + heavy mask abandonment causes MORE total infections (<i>Panel A</i>) and HIGHER hospital peaks (<i>Panel B</i>) than zero vaccination. "
            "<i>Black dashed line:</i> Exact simulation break-even border. <i>Solid yellow line:</i> Our simple hand-formula <i>E</i>*(<i>M</i>), predicting the danger border accurately before running a single computer simulation!",
            caption_style
        ))
    story.append(Spacer(1, 5))

    story.append(make_callout(
        "Why Both Scales Agree on the Same Simple Lesson",
        "Notice why the yellow formula curve sits just to the right of the black dashed zero-line: early in a rollout, people only leave the cautious group slowly, while baseline transmission already infected some people. "
        "Still, our closed-form rule <b><i>E</i> &gt; <i>E</i>*(<i>M</i>)</b> acts as a reliable early-warning guardrail: as long as vaccinated mask retention stays above <b>65% of unvaccinated caution</b>, almost every modern vaccine stays safely in the blue protective region even against new variants!",
        border_col=c_emerald, bg_col=colors.HexColor("#ECFDF5"), pad_v=4.8
    ))

    # =========================================================================
    # PAGE 7: PHASE 5 FINDING 3 — REAL 2021 DATA & COMBINED FINAL TAKEAWAYS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("Phase 5 — Finding 3: Real 2021 Rollout Proof & Final Summary", doc_title_style))
    story.append(Paragraph(
        "WHAT HAPPENED IN MARYLAND & CALIFORNIA (JAN–OCT 2021) AND THE TWO GOLDEN LESSONS",
        doc_subtitle_style
    ))

    story.append(Paragraph(
        "Finally, we fed <b>actual 2021 daily OWID vaccination records</b> for Maryland and California (Jan 12 – Oct 15, 2021, 277 days) into our model. "
        "Converting raw population dose rates into true per-unvaccinated probabilities accurately tracked real coverage (reaching <b>71.8% in MD</b> and <b>73.1% in CA</b>). "
        "Fitting the model to real 2021 hospital admissions and Delphi mask polls showed clear real-world relaxation—especially under late-summer variant surges:",
        body_style
    ))

    p5_t3_data = [
        [Paragraph("<b>State (2021)</b>", table_header), Paragraph("<b>Real Vax Coverage</b>", table_header), Paragraph("<b>Estimated Mask Relaxation (<i>k</i><sub>V</sub> / <i>k</i><sub>S</sub>)</b>", table_header), Paragraph("<b>Estimated Block (<i>E</i>)</b>", table_header), Paragraph("<b>Seatbelt Counterfactual Cost</b>", table_header)],
        [Paragraph("<b>Maryland (MD)</b>", table_cell_bold),
         Paragraph("<b>71.8%</b> (&ge;1 dose)", table_cell),
         Paragraph("<b>0.649</b> (35% drop in fear response)", table_cell),
         Paragraph("51.3%", table_cell),
         Paragraph("<font color='#DC2626'><b>+8.57%</b></font> population extra sick (~530k people) if masks abandoned at 50% block!", table_cell)],
        [Paragraph("<b>California (CA)</b>", table_cell_bold),
         Paragraph("<b>73.1%</b> (&ge;1 dose)", table_cell),
         Paragraph("<b>0.348</b> (65% drop in fear response)", table_cell),
         Paragraph("72.1%", table_cell),
         Paragraph("<font color='#DC2626'><b>+8.57%</b></font> population extra sick (~3.39M people) if masks abandoned at 50% block!", table_cell)],
    ]
    story.append(styled_table(p5_t3_data, [78, 80, 128, 72, 182], pad_v=3.2))
    story.append(Spacer(1, 5))

    if os.path.exists(fig_p5_owid):
        story.append(Image(fig_p5_owid, width=445, height=300, hAlign='CENTER'))
        story.append(Paragraph(
            "<b>Figure 6: Real 2021 Maryland &amp; California Data vs. Behavioral Seatbelt Counterfactuals (Jan–Oct 2021).</b> "
            "<i>Top Row:</i> Grey dots show real hospital admissions (note the late-summer 2021 Delta resurgence). Green/orange dashed cautious scenarios crush admissions to zero, whereas the red 'Severe Seatbelt' line (dropping masks at 50% block) triggers a late-summer spike matching reality's timing! "
            "<i>Bottom Row:</i> Real vaccination uptake (black curve ~72–73%) vs. real Delphi mask wearing (purple line) plunging from ~95% down to ~50–65% as spring vaccines rolled out.",
            caption_style
        ))
    story.append(Spacer(1, 5))

    story.append(make_callout(
        "The Complete Phase 4 + Phase 5 Story: Two Human Laws Every Public Health Plan Needs",
        "<b>1. Phase 4 (Burnout Drives Repeating Waves):</b> Fear slows outbreaks, but mental tiredness (<i>F</i>) weakens masks until a big rebound hits—and when natural immunity fades too, waves repeat endlessly like clockwork (~36% of parameter space) and align with real YouGov fatigue polls (<i>r</i> = 0.75–0.78).<br/>"
        "<b>2. Phase 5 (Vaccines Need Caution Guardrails):</b> Rolling out vaccines does not automatically end outbreaks if vaccinated people immediately abandon masks. Whenever vaccine transmission blocking falls below our threshold <b><i>E</i>*(<i>M</i>)</b>, the 'Seatbelt Paradox' turns vaccines into an accelerator (+37% extra infections in test runs; +8.6% excess burden in 2021 counterfactuals). Public health messaging must keep cautious behavior paired with vaccination whenever variant escape is possible!",
        border_col=c_primary, bg_col=colors.HexColor("#EFF6FF"), pad_v=5.0
    ))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF generated successfully at: {output_pdf_path}")


if __name__ == '__main__':
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'combined_phase4_phase5_simple_findings.pdf')
    generate_combined_phase4_phase5_pdf(out_path)
