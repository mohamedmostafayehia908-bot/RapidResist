import json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

BASE_DIR = Path(r"C:\Users\Mo\.gemini\antigravity\scratch\rapid-resist-paper")
PNG_DIR = BASE_DIR / "figures" / "png"
OUT_DOCX = BASE_DIR / "RapidResist_Final_Formatted.docx"
RES = json.loads((BASE_DIR / "sim_results.json").read_text(encoding="utf-8"))

# Modern journal design palette
NAVY_HEX = "1E2A4A"
ACCENT_HEX = "2B4C7E"
CRIMSON_HEX = "C83E4D"
LIGHT_BG = "F4F6F9"
EQ_BG = "F8FAFC"
ZEBRA_BG = "F8FAFC"
BORDER_HEX = "CBD5E1"

NAVY_RGB = RGBColor(0x1E, 0x2A, 0x4A)
ACCENT_RGB = RGBColor(0x2B, 0x4C, 0x7E)
DARK_RGB = RGBColor(0x1A, 0x20, 0x2C)
MUTED_RGB = RGBColor(0x4A, 0x55, 0x68)
WHITE_RGB = RGBColor(0xFF, 0xFF, 0xFF)


def set_cell_shading(cell, fill_hex):
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top=80, bottom=80, left=105, right=105):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color=BORDER_HEX):
    table._tbl.tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
        f'<w:bottom w:val="single" w:sz="10" w:space="0" w:color="{NAVY_HEX}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))


def prevent_row_split(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def repeat_header_row(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def add_p_border(paragraph, side="bottom", color=NAVY_HEX, sz="8", space="4"):
    paragraph._p.get_or_add_pPr().append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:{side} w:val="single" w:sz="{sz}" w:space="{space}" w:color="{color}"/></w:pBdr>'
    ))


def add_field(run, field_name):
    for xml in [
        r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"),
        r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls("w"), field_name),
        r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"),
        r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"),
    ]:
        run._r.append(parse_xml(xml))


def add_section_heading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text.upper())
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(11.5)
    r.font.color.rgb = NAVY_RGB
    add_p_border(p, side="bottom", color=NAVY_HEX, sz="6", space="3")
    return p


def add_subsection_heading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(10.8)
    r.font.color.rgb = ACCENT_RGB
    return p


def add_body_p(doc, parts, space_after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.16
    p.paragraph_format.space_after = Pt(space_after)
    for item in parts:
        if isinstance(item, str):
            text, b, it = item, False, False
        else:
            text = item[0]
            b = item[1] if len(item) > 1 else False
            it = item[2] if len(item) > 2 else False
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(10.5)
        r.font.color.rgb = DARK_RGB
        r.bold = b
        r.italic = it
    return p


def add_equation_box(doc, eq_text, eq_num):
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    prevent_row_split(tbl.rows[0])
    c0, c1 = tbl.rows[0].cells
    c0.width = Inches(6.05)
    c1.width = Inches(0.75)
    for c in (c0, c1):
        set_cell_shading(c, EQ_BG)
        set_cell_margins(c, top=65, bottom=65, left=100, right=90)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    tbl._tbl.tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="12" w:space="0" w:color="{ACCENT_HEX}"/>'
        f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        f'<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_after = Pt(0)
    r0 = p0.add_run(eq_text)
    r0.font.name = "Cambria Math"
    r0.font.size = Pt(10.2)
    r0.italic = True
    r0.font.color.rgb = NAVY_RGB

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_after = Pt(0)
    r1 = p1.add_run(f"({eq_num})")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(9.8)
    r1.font.color.rgb = MUTED_RGB

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_photo_placeholder_box(doc):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    prevent_row_split(tbl.rows[0])
    c = tbl.rows[0].cells[0]
    c.width = Inches(6.8)
    set_cell_shading(c, LIGHT_BG)
    set_cell_margins(c, top=110, bottom=110, left=140, right=140)
    c._tc.get_or_add_tcPr().append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="dashed" w:sz="8" w:space="0" w:color="{ACCENT_HEX}"/>'
        f'<w:bottom w:val="dashed" w:sz="8" w:space="0" w:color="{ACCENT_HEX}"/>'
        f'<w:left w:val="dashed" w:sz="8" w:space="0" w:color="{ACCENT_HEX}"/>'
        f'<w:right w:val="dashed" w:sz="8" w:space="0" w:color="{ACCENT_HEX}"/>'
        f'</w:tcBorders>'
    ))
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(0)
    r1 = p.add_run("Prototype Photographs (Insert Before Final Submission)\n")
    r1.bold = True
    r1.font.name = "Calibri"
    r1.font.size = Pt(10)
    r1.font.color.rgb = NAVY_RGB
    r2 = p.add_run(
        "(a) Exterior and interior of the built 8-channel optically isolated enclosure  •  "
        "(b) LM358 TIA and ESP32 electronics assembly  •  "
        "(c) Real-time stabilized DC voltage / serial output readings from bench electrical testing"
    )
    r2.italic = True
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(9.3)
    r2.font.color.rgb = MUTED_RGB
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_figure(doc, png_filename, caption_text, width_in=6.35):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(PNG_DIR / png_filename), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.space_after = Pt(10)
    p_cap.paragraph_format.left_indent = Inches(0.18)
    p_cap.paragraph_format.right_indent = Inches(0.18)
    r = p_cap.add_run(caption_text)
    r.italic = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(9.3)
    r.font.color.rgb = MUTED_RGB


def add_styled_table(doc, title, headers, rows, col_widths=None, bold_rows=None):
    bold_rows = set(bold_rows or [])
    p_t = doc.add_paragraph()
    p_t.paragraph_format.space_before = Pt(8)
    p_t.paragraph_format.space_after = Pt(4)
    p_t.paragraph_format.keep_with_next = True
    rt = p_t.add_run(title)
    rt.bold = True
    rt.font.name = "Calibri"
    rt.font.size = Pt(9.8)
    rt.font.color.rgb = NAVY_RGB

    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)

    hdr_row = table.rows[0]
    repeat_header_row(hdr_row)
    prevent_row_split(hdr_row)
    for j, h in enumerate(headers):
        cell = hdr_row.cells[j]
        set_cell_shading(cell, NAVY_HEX)
        set_cell_margins(cell, top=80, bottom=80, left=85, right=85)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(9.2)
        r.font.color.rgb = WHITE_RGB

    for i, row_data in enumerate(rows):
        row = table.rows[i + 1]
        prevent_row_split(row)
        is_bold = i in bold_rows
        for j, val in enumerate(row_data):
            cell = row.cells[j]
            if i % 2 == 1:
                set_cell_shading(cell, ZEBRA_BG)
            set_cell_margins(cell, top=62, bottom=62, left=85, right=85)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(val))
            r.bold = is_bold
            r.font.name = "Times New Roman"
            r.font.size = Pt(9.1)
            r.font.color.rgb = DARK_RGB

    if col_widths:
        for row in table.rows:
            for j, w in enumerate(col_widths):
                row.cells[j].width = Inches(w)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def build_final_docx():
    doc = Document()

    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
        section.top_margin = Inches(0.82)
        section.bottom_margin = Inches(0.82)
        section.left_margin = Inches(0.82)
        section.right_margin = Inches(0.82)
        section.different_first_page_header_footer = True

        # Running Header (pages 2+)
        hp = section.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hp.add_run("RapidResist: Low-Cost 8-Channel Optical Sensing Prototype & ML Framework for Early AST  |  M. M. Y. Ahmed")
        hr.font.name = "Calibri"
        hr.font.size = Pt(8.5)
        hr.italic = True
        hr.font.color.rgb = MUTED_RGB
        add_p_border(hp, side="bottom", color=BORDER_HEX, sz="4", space="2")

        # Footer: Page X of Y
        fp = section.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for txt, fld in [("Page ", None), (None, "PAGE"), (" of ", None), (None, "NUMPAGES")]:
            r = fp.add_run(txt if txt else "")
            r.font.name = "Calibri"
            r.font.size = Pt(8.8)
            r.font.color.rgb = MUTED_RGB
            if fld:
                add_field(r, fld)

    # ---------------- TOP ACCENT BAR & TITLE BLOCK ----------------
    p_bar = doc.add_paragraph()
    p_bar.paragraph_format.space_before = Pt(0)
    p_bar.paragraph_format.space_after = Pt(10)
    add_p_border(p_bar, side="top", color=NAVY_HEX, sz="18", space="1")

    p_tag = doc.add_paragraph()
    p_tag.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tag.paragraph_format.space_after = Pt(4)
    r_tag = p_tag.add_run("RESEARCH ARTICLE  •  BIOMEDICAL INSTRUMENTATION & MACHINE LEARNING")
    r_tag.bold = True
    r_tag.font.name = "Calibri"
    r_tag.font.size = Pt(8.5)
    r_tag.font.color.rgb = ACCENT_RGB

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(2)
    p_title.paragraph_format.space_after = Pt(8)
    rt = p_title.add_run(
        "RapidResist: A Low-Cost 8-Channel Optical Sensing Prototype and Machine Learning Framework for Early Antimicrobial Susceptibility Assessment"
    )
    rt.bold = True
    rt.font.name = "Calibri"
    rt.font.size = Pt(16)
    rt.font.color.rgb = NAVY_RGB

    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_after = Pt(2)
    ra = p_auth.add_run("Mohamed Mostafa Yehia Ahmed")
    ra.bold = True
    ra.font.name = "Times New Roman"
    ra.font.size = Pt(11.5)
    ra.font.color.rgb = DARK_RGB

    p_aff = doc.add_paragraph()
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.space_after = Pt(12)
    raff = p_aff.add_run("STEM School for Science and Technology – Sharqia, Egypt\nmohamed.stemsharkya.2028@gmail.com")
    raff.italic = True
    raff.font.name = "Times New Roman"
    raff.font.size = Pt(9.8)
    raff.font.color.rgb = MUTED_RGB

    # ---------------- ABSTRACT CARD ----------------
    abs_tbl = doc.add_table(rows=1, cols=1)
    abs_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = abs_tbl.rows[0].cells[0]
    cell.width = Inches(6.86)
    set_cell_shading(cell, LIGHT_BG)
    set_cell_margins(cell, top=125, bottom=125, left=160, right=160)
    cell._tc.get_or_add_tcPr().append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{NAVY_HEX}"/>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'</w:tcBorders>'
    ))

    pa = cell.paragraphs[0]
    pa.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pa.paragraph_format.line_spacing = 1.14
    pa.paragraph_format.space_after = Pt(6)
    r_al = pa.add_run("Abstract— ")
    r_al.bold = True
    r_al.font.name = "Calibri"
    r_al.font.size = Pt(10)
    r_al.font.color.rgb = NAVY_RGB

    r_ab = pa.add_run(
        "Antimicrobial resistance (AMR) poses significant health risks and current antimicrobial susceptibility tests (ASTs) take 24–48 hours to produce results. "
        "Commercialised ‘fast’ AST systems also require dedicated and expensive equipment. Here we introduce RapidResist – an affordable 8-channel system incorporating a machine learning approach to provide early AST information. "
        "An optically isolated RapidResist system continuously tracks 8 sample wells (one sterile blank, one untreated growth control, and six antibiotic-containing samples) using 525 nm light emitting diodes and BPW34 light detectors. "
        "Signals are amplified using LM358 transimpedance amplifiers (Rf = 1 MΩ, Cf ≈ 22 pF, fc ≈ 7.2 kHz) and processed by an ESP32 micro-controller programmed in MicroPython. "
        "Environmental temperature and relative humidity are also recorded using DS18B20 and DHT22 sensors. As experimental testing with bacteria has not yet taken place, a bespoke logistic growth model was used to simulate Escherichia coli responses to Ampicillin at a clinically relevant cut-off test concentration (32 µg/mL) for 834 separate experiments (with 5,004 antibiotic-containing samples analysed at 1-minute intervals for 2 hours). "
        "Five initial variables were derived from data within the first 60 minutes. An 80/20 run-level stratified division (667 train, 167 test; 1,002 tubes) was then made to facilitate optimisation of the machine learning models using 5-fold StratifiedGroupKFold cross-validation. "
        "95% confidence intervals were calculated using run-based cluster bootstrapping (B = 2,000). At 60 minutes, Random Forest provided strong tube-level (88.1%; 95% CI: 84.1–91.7%) and run-level (91.6%; 95% CI: 87.1–95.2%) accuracies (AUCs = 0.955 and 0.970 respectively), while Logistic Regression provided even higher tube-level (90.4%) and run-level (92.8%) accuracies (AUC = 0.971) – both markedly better than a simple operational criterion (SI ≤ 0.2), which achieved only 63.5% at 60 minutes and required ~105 minutes to exceed 90% accuracy. "
        "Permutation analysis of test data further identified that the OD slope during the latter part of the early window (40–60 min) is the key non-redundant variable (causing a 27.0 percentage-point drop in model accuracy across 15 permutations) for predicting AST. "
        "As noted above, these results provide an idealized computational benchmark prior to both optical metrology calibration and experimental (bacterial) verification."
    )
    r_ab.font.name = "Times New Roman"
    r_ab.font.size = Pt(9.7)
    r_ab.font.color.rgb = DARK_RGB

    pk = cell.add_paragraph()
    pk.paragraph_format.space_after = Pt(0)
    rk1 = pk.add_run("Keywords— ")
    rk1.bold = True
    rk1.italic = True
    rk1.font.name = "Calibri"
    rk1.font.size = Pt(9.3)
    rk1.font.color.rgb = NAVY_RGB
    rk2 = pk.add_run(
        "Antimicrobial Resistance, Antimicrobial Susceptibility Testing, Optical Density, Transimpedance Amplifier, ESP32, Machine Learning, Cluster Bootstrap, Permutation Importance, Open-Source Hardware."
    )
    rk2.italic = True
    rk2.font.name = "Times New Roman"
    rk2.font.size = Pt(9.3)
    rk2.font.color.rgb = MUTED_RGB

    # ---------------- SECTION I ----------------
    add_section_heading(doc, "I. Introduction")
    add_body_p(doc, [
        "Bacterial antimicrobial resistance (AMR) poses a serious threat to worldwide health. An analysis estimated that 1.27 million people died as a result of bacterial AMR in 2019 [1], and further models predict around 39 million will die from AMR between 2025 and 2050 [2]. Prompt provision of suitable antibiotics is key to successfully treating serious conditions including septic shock – each hour that effective antibiotics are delayed, patient survival reduces by ~7.6% [3]. As such, guidelines such as those from the Surviving Sepsis Campaign aim to provide antibiotics to patients within one hour of presentation [4]. However, up to 19% of patients with bloodstream infections were found to receive inappropriate initial empirical antibiotics (not effective against infecting bacteria) [5]."
    ])
    add_body_p(doc, [
        "Standard antimicrobial susceptibility testing (AST) methods (broth microdilution and disk diffusion) are used to assess whether bacteria are inhibited by specific antibiotics and remain the ‘gold standard’ for AST. However, these require 24–48 (or up to 72) hours [6], [7] to produce results. Alternative rapid AST approaches such as laser speckle [9], cantilever nanomotion [10], and microfluidic single-cell [11] technologies provide results within <30 minutes to 4 hours. However, these approaches require costly equipment such as lasers and atomic force microscopes (AFM) and thus are not widely applicable, particularly in lower-resource environments [6], [8]. By contrast, open-source optical density (OD) instruments [12]–[15] demonstrate that inexpensive microcontroller-controlled LED and photodiode devices can be used to track bacterial growth in real time. However, few studies have explored the use of leakage-free machine learning approaches to analyse low-cost OD data for early detection of antimicrobial susceptibility."
    ])
    add_body_p(doc, [
        "Here we describe ", ("RapidResist", True),
        " – a low-cost multi-channel optical system and corresponding machine learning methodology to explore early detection of antimicrobial susceptibility for ",
        ("Escherichia coli", False, True),
        " when challenged with Ampicillin. We achieve: (1) fabrication of an optically isolated 8-channel 525 nm LED/BPW34 photodiode system coupled to ESP32 MicroPython for data logging; (2) a well-defined and repeatable Monte Carlo simulation (834 runs; 5,004 treated tubes) utilising run-level stratified partitioning, 5-fold StratifiedGroupKFold cross-validation, and run-wise cluster-bootstrapped confidence intervals to assess simulated data; and (3) comparison of four different classifiers – Random Forest, Support Vector Machine (RBF), Logistic Regression, and a working Susceptibility Index (SI ≤ 0.2) rule – at both run and tube levels. All classification analyses were conducted computationally; subsequent practical optical calibration and biological experiments will validate the system using real bacteria."
    ])

    # ---------------- SECTION II ----------------
    add_section_heading(doc, "II. Background and Related Work")
    add_body_p(doc, [
        "Fast AST methods face a key balance between speed, precision, and expense [6]–[8]. A dynamic laser-based imaging approach coupled to an artificial neural network (DyRAST) was used to determine Ampicillin and Gentamicin MICs for ",
        ("Escherichia coli", False, True),
        " in ~60 minutes [9]. Functionalised atomic force microscopy probes and machine learning were used to achieve strong (>89.5%) prediction accuracy for antibiotic susceptibility of independent clinical bacteria in 2–4 hours [10]. Single-cell microfluidic analysis also provided antibiotic susceptibility information in less than 30 minutes [11]. Optical density has also been shown to provide a low-cost measure of microbial cell density [12] and has led to the development of low-cost open-source devices including a ~$60 hand-held optical density meter [13], ClampOD/TubeOD [14], and the ",
        ("Erlenmeter", False, True),
        " [15]. Combining low-cost multi-channel optical density measurements with suitable classification algorithms [16], [17] provides a potential route to implement affordable early AST testing."
    ])

    # ---------------- SECTION III ----------------
    add_section_heading(doc, "III. System Design and Methodology")
    add_subsection_heading(doc, "A. 8-Channel Optical Sensing Prototype & Analog Debugging")
    add_body_p(doc, [
        "An 8-cuvette RapidResist system maintains a uniform temperature and light environment for each sample (Fig. 1). A 525 nm green light emitting diode (LED) is directed through each cuvette to illuminate a BPW34 photodiode. As microbes proliferate, the liquid in which they grow becomes more turbid and less light is transmitted. Correspondingly, optical density follows the Beer–Lambert law:"
    ])
    add_equation_box(doc, "OD(t) = −log₁₀ [ (V_out(t) − V_dark) / (V_ref − V_dark) ]", 1)
    add_body_p(doc, [
        "Each photodiode is connected to its own LM358 transimpedance amplifier (TIA), which converts the photodiode current (I_ph) to a voltage signal of V_out = I_ph × R_f (where R_f = 1 MΩ, so 1.0 V is produced by 1 µA). Once per minute, an ESP32 microcontroller acquires signals from all 8 channels and sends them via USB serial along with readings from both a DS18B20 temperature probe (to compensate for temperature-induced variation) and a DHT22 sensor (external to the light path) to measure environmental humidity. Internal matte-black shields within a hot-glued, matte-black-lined wooden box prevent ambient light from entering and avoid cross-talk between channels."
    ])
    add_body_p(doc, [
        "Whilst testing the system, output signals from the LM358 TIAs were found to oscillate (‘ring’) rather than remain constant. Three problems were identified and rectified (Table I): substituting a 10 kΩ resistor with a 1 MΩ resistor in the LM358 feedback circuit; repositioning a misrouted LM358 supply connection; and inserting a ~22 pF ceramic capacitor (C_f) across R_f to stop the oscillation and establish a low-pass filter with cut-off frequency f_c = 1 / (2π R_f C_f) ≈ 7.2 kHz – well above the 0.0167 Hz rate at which data is sampled. The cost of components required for this system was estimated to be around $30.10 (Table II, based on typical prices from online and local component retailers including DigiKey and Mouser)."
    ])

    add_figure(
        doc, "fig1.png",
        "Fig. 1. (A) Architecture of the 8-channel light-isolated RapidResist optical density reader showing 525 nm green LEDs, standardized cuvettes (Ch 1 blank, Ch 2 growth control, Ch 3–8 technical replicates), matte-black isolation barriers, BPW34 photodiodes, LM358 TIAs, ESP32 MicroPython controller, and DS18B20/DHT22 sensors. (B) Stabilized single-channel LM358 TIA schematic (Rf = 1 MΩ, Cf ≈ 22 pF, fc ≈ 7.2 kHz).",
        width_in=6.45,
    )

    add_styled_table(
        doc,
        "TABLE I. Analog Front-End Debugging and Stabilization Summary",
        ["Issue Observed", "Root Cause Identified", "Corrective Action", "Verified Electrical Result"],
        [
            ["Low gain / weak signal swing", "Feedback resistor was 10 kΩ", "Replaced with Rf = 1 MΩ", "Scaled gain to 1.0 V/µA"],
            ["Output instability / rail error", "Power wire on wrong LM358 pin", "Re-routed power to correct V+ pin", "Restored proper op-amp biasing"],
            ["High-frequency oscillation", "Uncompensated diode capacitance", "Added Cf ≈ 22 pF across Rf", "Stable DC output; fc ≈ 7.2 kHz"],
        ],
        col_widths=[1.5, 1.75, 1.75, 1.75],
    )

    add_styled_table(
        doc,
        "TABLE II. Estimated Bill of Materials (BOM) — Indicative Distributor Pricing",
        ["Component", "Specification", "Qty", "Est. Unit (USD)", "Subtotal (USD)"],
        [
            ["Microcontroller", "ESP32 DevKit (MicroPython)", "1", "$6.00", "$6.00"],
            ["Photodiodes", "BPW34 Silicon Photodiode", "8", "$0.60", "$4.80"],
            ["Light Sources", "525 nm Green LED (5 mm)", "8", "$0.15", "$1.20"],
            ["Op-Amps (TIA)", "LM358 Dual Op-Amp (4 ICs = 8 ch)", "4", "$0.35", "$1.40"],
            ["Passive Components", "1 MΩ resistors, 22 pF caps, LED resistors", "1 set", "$2.00", "$2.00"],
            ["Temperature Sensor", "DS18B20 Digital Probe", "1", "$2.50", "$2.50"],
            ["Humidity Sensor", "DHT22 Digital Sensor", "1", "$3.00", "$3.00"],
            ["Cuvettes", "Standardized disposable plastic cuvettes", "8", "$0.15", "$1.20"],
            ["Enclosure & Isolation", "Wooden housing, matte-black lining, barriers", "1 set", "$8.00", "$8.00"],
            ["Total Estimated Cost", "Approximate retail estimate (not audited invoice)", "—", "—", "~$30.10"],
        ],
        col_widths=[1.45, 2.65, 0.55, 1.05, 1.05],
        bold_rows=[9],
    )

    add_body_p(doc, [
        ("Electrical Verification vs. Optical Metrology Calibration: ", True),
        "To date, physical testing has verified the electrical and acquisition subsystems of our 8-channel system – namely LM358 TIA gain scaling (1.0 V/µA), suppression of high-frequency oscillation using the ~22 pF capacitor, and ESP32 microcontroller serial data recording. However, the Beer–Lambert law alone does not establish quantitative optical accuracy. Subsequent benchtop calibration tests will therefore be undertaken to determine: (1) the linear response (R²) of turbidity versus commercial McFarland standards (0.5–4.0); (2) channel-to-channel variability (CV%) for all 8 channels; (3) 120-minute temperature-induced drift and background optical noise (σ_OD); (4) repeatability following multiple cuvette insertions; and (5) optical cross-talk between adjacent channels (<1% target)."
    ])

    add_subsection_heading(doc, "B. Experimental Scenario & Operational Susceptibility Index")
    add_body_p(doc, [
        "For each 120-minute test period at 37 °C (1 reading per minute; 121 points/channel), Channel 1 is assigned to a sterilised medium ‘blank’ and Channel 2 to an untreated ",
        ("E. coli", False, True),
        " ‘growth control’. Channels 3–8 contain six replicate samples of ",
        ("E. coli", False, True),
        " treated with Ampicillin at a working binary screening concentration of ",
        ("32 µg/mL", True),
        ". According to CLSI M100 (34th edition, 2024) for ",
        ("Enterobacterales", False, True),
        " [18], Ampicillin MICs are categorized as Susceptible (≤8 µg/mL), Intermediate (=16 µg/mL), and Resistant (≥32 µg/mL). Thus, the 32 µg/mL situation investigated here constitutes a working binary experimental screening test to detect resistant ",
        ("E. coli", False, True),
        " growth and does not address the Intermediate range. On the host computer, original data are corrected for temperature variation (DS18B20), smoothed, and blank-subtracted (Fig. 2A). As a simple non-ML approach, a Susceptibility Index (SI) is given by:"
    ])
    add_equation_box(doc, "SI(t) = [ OD_sample(t) − OD_blank(t) ] / [ OD_growth(t) − OD_blank(t) ]", 2)
    add_body_p(doc, [
        "A working research-level threshold of SI ≤ 0.2 (i.e., ≥80% growth inhibition) is used solely as an operational criterion to classify samples for initial comparison purposes (SI ≤ 0.2 denoting Susceptible and SI > 0.2 indicating Resistant). It is not suggested as a clinically recognised decision point for determining antibiotic susceptibility – which in clinical AST requires defined starting bacterial concentrations together with specific MIC cut-off values for different bacteria and antibiotics, and comparison with gold-standard broth microdilution or antibiotic disk diffusion."
    ])

    add_subsection_heading(doc, "C. Reproducible Monte Carlo Simulation Model")
    add_body_p(doc, [
        "All 834 simulated runs (5,004 treated curves) were produced using a deterministic Python programme (rapid_resist_sim.py) with a pre-defined random number seed (42). Simulations included run-specific biological and environmental stochasticity together with multiplicative and additive electronic (photodiode) noise. Clean and measured optical density were modelled as:"
    ])
    add_equation_box(doc, "OD_clean(t) = OD₀ + (K − OD₀) / [ 1 + exp(−μ · (t − t_mid)) ] − Δ₀", 3)
    add_equation_box(doc, "OD_meas(t) = OD_clean(t) · (1 + ε_mult(t)) + ε_add(t) + α_T · (T_run − 37.0) · t − ε_blank(t)", 4)
    add_body_p(doc, [
        "where Δ₀ adjusts for t = 0 to give an initial optical density of OD₀, K represents maximum population size (carrying capacity), and μ is the growth rate. The t_mid value provides the inflection point where the lag period transitions to exponential growth. Run-specific temperature (T_run) was used to define temperature-dependent residual drift (α_T = 1.2 × 10⁻⁴ a.u.·°C⁻¹·min⁻¹). As indicated in Table III, N(mean, SD) represents normal distributions defined by their means and standard deviations (rather than variances). Explicit physiological clipping bounds were implemented within rapid_resist_sim.py: K_ctrl ∈ [0.42, 0.95], K_res ∈ [0.14, 0.85], K_susc ∈ [0.052, 0.22], μ_ctrl ∈ [0.020, 0.055], μ_res ∈ [0.012, 0.052], μ_susc ∈ [0.018, 0.080] min⁻¹, and OD_meas ≥ 0. Distinctions between growth patterns reported in the literature [9], [12]–[15] and design assumptions in the simulation are highlighted in Table III."
    ])

    add_styled_table(
        doc,
        "TABLE III. Monte Carlo Simulation Parameters — N(Mean, SD) with Explicit Clipping Bounds (Seed = 42)",
        ["Parameter", "Control (Ch 2)", "Resistant (Ch 3–8)", "Susceptible (Ch 3–8)", "Basis / Role"],
        [
            ["Runs / Replicates", "834 runs (1/run)", "334 runs × 6 reps", "500 runs × 6 reps", "8-channel device protocol"],
            ["Initial OD₀ (a.u.)", "N(0.045, 0.004)", "Shared per run", "Shared per run", "Standardized inoculum baseline"],
            ["Run vitality factor", "N(1.00, 0.10)", "Shared per run", "Shared per run", "Run-level biological correlation"],
            ["Carrying cap. K (a.u.)", "N(0.68, 0.08)", "N(0.47, 0.13)", "N(0.095, 0.026)", "Literature trend + overlap [9], [12]"],
            ["Growth rate μ (min⁻¹)", "N(0.036, 0.005)", "N(0.031, 0.007)", "N(0.045, 0.012)", "Logistic kinetics (design param.)"],
            ["Midpoint t_mid (min)", "N(96.0, 9.0)", "N(100.0, 14.0)", "N(42.0, 12.0)", "Lag & early flattening (~40 min)"],
            ["Replicate SD (K, μ, t_mid)", "—", "0.018, 0.0025, 4.0", "0.007, 0.0025, 4.0", "Within-run technical variance"],
            ["Sensor noise (mult / add)", "1.5% / 0.004 a.u.", "1.8% / 0.005 a.u.", "1.8% / 0.005 a.u.", "Low-cost photodiode noise [13]–[15]"],
            ["Temp. T_run & blank noise", "N(37.0, 0.35) °C", "Blank N(0, 0.0025)", "α_T = 1.2×10⁻⁴", "Incubator & TIA drift assumption"],
        ],
        col_widths=[1.48, 1.28, 1.33, 1.33, 1.33],
    )

    add_subsection_heading(doc, "D. Feature Extraction, Leakage-Free Splitting & Cluster Bootstrap")
    add_body_p(doc, [
        "Five key features were extracted strictly from the initial 60 minutes of each 120-minute curve: (1) linear OD slope between minutes 40 and 60; (2) SI(60); (3) total OD increase between 0 and 60 minutes; (4) time to reach OD ≥ 0.075 a.u.; and (5) average temperature. Because scikit-learn’s standard GroupShuffleSplit method does not perform class-stratified splits, we carried out stratified splits directly on the 834 unique run identifiers and mapped all six technical replicates of each run to their respective split. This resulted in 667 training runs (4,002 tubes) and 167 independent test runs (1,002 tubes: 600 Susceptible and 402 Resistant) (Fig. 2B)."
    ])
    add_body_p(doc, [
        "Random Forest [16] hyperparameters were optimised based on the training runs using 5-fold StratifiedGroupKFold (with ROC-AUC as the evaluation metric) across values of n_estimators ∈ {50, 100}, max_depth ∈ {4, 6}, and min_samples_leaf ∈ {1, 3}. The best-performing parameters were n_estimators = 100, max_depth = 6, and min_samples_leaf = 1 (mean 5-fold cross-validated ROC-AUC = 0.955). As additional reference points, we also tested standardized Support Vector Machine (RBF kernel, C = 1.0) and Logistic Regression (C = 1.0) classifiers together with the fixed decision rule (SI ≤ 0.2). Given that the six technical replicates within each run are clustered (rather than 1,002 independent data points), all 95% confidence intervals were estimated using run-level Cluster Bootstrapping (B = 2,000 resampled groups of the 167 test runs). Model performance was analysed both for individual tubes (n = 1,002) and at the run level (n = 167), using the average predicted probability across the six replicates. Both training-set Mean Decrease in Impurity (MDI – feature_importances_) and test-set Permutation Importance (15 repeats measuring absolute accuracy drop) were used to assess feature relevance."
    ])

    add_figure(
        doc, "fig2.png",
        "Fig. 2. (A) Modular separation between on-device ESP32 acquisition and host-side Python preprocessing and classification. (B) Run-level stratified 80/20 split (667 training runs / 167 independent test runs) with 5-fold StratifiedGroupKFold CV and run-level Cluster Bootstrap 95% confidence intervals.",
        width_in=6.45,
    )

    # ---------------- SECTION IV ----------------
    add_section_heading(doc, "IV. Results")
    add_subsection_heading(doc, "A. Simulated Optical Growth Dynamics & Early-Window Ablation")
    add_body_p(doc, [
        "Across 834 simulated experiments, blank-corrected optical density at 120 minutes reached 0.47 ± 0.08 a.u., 0.31 ± 0.10 a.u., and 0.09 ± 0.02 a.u. for untreated control, Ampicillin-resistant, and Ampicillin-susceptible tubes respectively (Fig. 3). Susceptible responses levelled off from ~40 minutes onwards and visible divergence appeared from ~45 minutes. Between 15 and 120 minutes (Fig. 4), ML methods achieved steadily increasing accuracy – from ~69–71% at 15 minutes up to ~84–85% at 45 minutes, ~88–90% at 60 minutes, and >95% at 75 minutes. In comparison, the fixed criterion of SI ≤ 0.2 achieved just 63.5% accuracy at 60 minutes and took until 105 minutes to reach 90.5%. Thus, ML methods provided a ~35–45 minute earlier detection advantage over this fixed rule."
    ])

    add_figure(
        doc, "fig3.png",
        "Fig. 3. Simulated blank-subtracted optical growth curves over 120 minutes (834 runs; mean ± SD). Endpoints at 120 min: Control 0.47 a.u., Resistant 0.31 a.u., Susceptible 0.09 a.u. Only the shaded first 60-minute window is used as ML input.",
        width_in=6.15,
    )

    add_figure(
        doc, "fig4.png",
        "Fig. 4. Held-out tube-level test accuracy across observation windows from 15 to 120 minutes (167 independent test runs; n = 1,002 tubes). ML models reach ~88–90% by 60 minutes and >95% by 75 minutes, whereas the static SI ≤ 0.2 rule requires 105 minutes to exceed 90%.",
        width_in=6.15,
    )

    add_subsection_heading(doc, "B. Tube-Level vs. Run-Level Performance at 60 Minutes")
    add_body_p(doc, [
        "As shown in Table IV, all three machine learning methods produced highly comparable results at the tube level (n = 1,002) – Logistic Regression: 90.4% (AUC 0.960), SVM-RBF: 89.8% (AUC 0.947), and Random Forest: 88.1% (AUC 0.955) – indicating that the five early time-course variables can be effectively separated by all three classifiers. Combining the six technical replicate tubes to generate one run-level prediction (n = 167) further enhanced performance across every ML model, boosting Random Forest and Logistic Regression accuracies to 91.6% (AUC 0.970) and 92.8% (AUC 0.971) respectively, while lowering false-positive rates to 3–4% (Table V). Across 30 separate Monte Carlo simulations, Random Forest maintained consistent stability (88.4% ± 2.1% at tube level and 90.2% ± 2.2% at run level)."
    ])

    add_styled_table(
        doc,
        "TABLE IV. Held-Out Performance at 60 Min (Cluster-Bootstrapped 95% CIs Across 167 Independent Runs)",
        ["Model (Level)", "Accuracy (95% CI)", "Sensitivity", "Specificity", "F1", "ROC-AUC"],
        [
            ["Random Forest (Tube, n=1,002)", "88.1% (84.1–91.7%)", "83.6%", "91.2%", "0.850", "0.955"],
            ["Random Forest (Run, n=167)", "91.6% (87.1–95.2%)", "85.1%", "96.0%", "0.891", "0.970"],
            ["SVM-RBF (Tube, n=1,002)", "89.8% (85.8–93.4%)", "82.8%", "94.5%", "0.867", "0.947"],
            ["SVM-RBF (Run, n=167)", "91.6% (87.4–95.2%)", "83.6%", "97.0%", "0.889", "0.968"],
            ["Logistic Reg. (Tube, n=1,002)", "90.4% (86.4–93.6%)", "84.8%", "94.2%", "0.877", "0.960"],
            ["Logistic Reg. (Run, n=167)", "92.8% (88.6–96.4%)", "86.6%", "97.0%", "0.906", "0.971"],
            ["SI ≤ 0.2 Rule (Tube, n=1,002)", "63.5% (56.7–69.5%)", "96.0%", "41.7%", "0.678", "—"],
            ["SI ≤ 0.2 Rule (Run, n=167)", "62.3% (54.5–69.5%)", "98.5%", "38.0%", "0.677", "—"],
        ],
        col_widths=[1.9, 1.65, 0.82, 0.82, 0.72, 0.84],
        bold_rows=[1, 5],
    )

    add_styled_table(
        doc,
        "TABLE V. Held-Out Confusion Matrix Breakdown at 60 Minutes (Resistant = Positive Class)",
        ["Model (Evaluation Unit)", "True Negatives (Susceptible)", "False Positives (False Alarm)", "False Negatives (Missed Resistant)", "True Positives (Resistant)"],
        [
            ["Random Forest (Tube, n=1,002)", "547", "53", "66", "336"],
            ["Random Forest (Run, n=167)", "96", "4", "10", "57"],
            ["SVM-RBF (Tube, n=1,002)", "567", "33", "69", "333"],
            ["Logistic Reg. (Tube, n=1,002)", "565", "35", "61", "341"],
            ["Logistic Reg. (Run, n=167)", "97", "3", "9", "58"],
        ],
        col_widths=[1.8, 1.28, 1.17, 1.33, 1.17],
        bold_rows=[1, 4],
    )

    add_subsection_heading(doc, "C. Feature Importance: MDI vs. Test-Set Permutation Importance")
    add_body_p(doc, [
        "Figure 5D and Table VI compare Mean Decrease in Impurity (MDI) values obtained from training data against Permutation Importance (averaged across 15 separate permutations on the held-out test set – n = 1,002 tubes, 167 runs) for Random Forest. MDI distributes impurity decrease across related growth variables including OD slope (49.2%), Net OD rise (24.9%), and SI(t) (17.9%). However, permuting OD slope (final 20 minutes) resulted in a 27.0 ± 1.6 percentage-point (pp) absolute drop in model accuracy (from 88.1% down to ~61.1%). By contrast, permuting related variables (Net OD rise, SI(t), and time-to-threshold) had minimal impact on model accuracy provided OD slope remained unaltered. Mean temperature also proved unimportant (2.1% MDI; −0.9 pp permutation change). This confirms that the classifier relies on late-window growth rates rather than temperature drift, and illustrates why MDI alone should not be interpreted as direct causal contribution when features are correlated."
    ])

    add_styled_table(
        doc,
        "TABLE VI. Random Forest Feature Importance at 60 Minutes (MDI vs. 15-Repeat Test-Set Permutation Importance)",
        ["Feature", "MDI (Training, %)", "Permutation ΔAcc (pp, Test)", "Interpretation"],
        [
            ["OD slope (last 20 min)", "49.2%", "+27.0 ± 1.6 pp", "Primary non-redundant kinetic predictor"],
            ["Net OD rise (0–60 min)", "24.9%", "-0.3 ± 0.5 pp", "Correlated growth descriptor"],
            ["Susceptibility Index, SI(t)", "17.9%", "+0.3 ± 0.6 pp", "Correlated growth descriptor"],
            ["Time-to-threshold", "5.9%", "-0.5 ± 0.2 pp", "Correlated growth descriptor"],
            ["Mean temperature", "2.1%", "-0.9 ± 0.3 pp", "Environmental drift check (negligible)"],
        ],
        col_widths=[1.88, 1.17, 1.63, 2.07],
        bold_rows=[0],
    )

    add_figure(
        doc, "fig5.png",
        "Fig. 5. (A–C) Tube-level confusion matrices on the held-out test set (n = 1,002 tubes; 600 Susceptible, 402 Resistant) at 60 minutes, with both tube-level and run-level accuracies noted. (D) Comparison of Random Forest training-set MDI (%) and held-out test-set Permutation Importance (absolute accuracy drop in percentage points, averaged over 15 permutations).",
        width_in=6.5,
    )

    add_subsection_heading(doc, "D. Simulation Sensitivity Analysis Across Harder Regimes")
    add_body_p(doc, [
        "To assess whether models were overly dependent on one simulated data distribution, we ran a four-regime sensitivity analysis (sensitivity_check.py) modifying simulated sensor noise, biological variability, and class overlap (Table VII). Doubling simulated sensor noise decreased run-level accuracy by just 1.2 pp (RF: 91.6% to 90.4%, AUC = 0.957; LR: 92.8% to 91.6%, AUC = 0.959), indicating strong resilience to low-cost photodiode noise. Increasing biological standard deviations by +30% also resulted in mild accuracy loss (RF: 87.4%; LR: 89.2%). However, bringing classes closer together alongside 1.5× sensor noise and +20% SDs reduced run-level accuracy to 76.0–76.6% (AUC 0.836–0.838) – honestly defining the regime where slowly growing resistant bacteria become difficult to separate within 60 minutes."
    ])

    add_styled_table(
        doc,
        "TABLE VII. Sensitivity Analysis Across Perturbed Simulation Regimes at 60 Minutes (sensitivity_check.py)",
        ["Simulation Regime", "RF Tube Acc", "RF Run Acc (AUC)", "LR Tube Acc", "LR Run Acc (AUC)"],
        [
            ["Baseline (Table III)", "88.6%", "91.6% (0.970)", "90.4%", "92.8% (0.971)"],
            ["2× Sensor Noise", "86.5%", "90.4% (0.957)", "86.6%", "91.6% (0.959)"],
            ["Higher Biological Variance (+30% SD)", "84.8%", "87.4% (0.942)", "86.6%", "89.2% (0.943)"],
            ["Closer Class Overlap (Harder Regime)", "73.6%", "76.6% (0.836)", "73.8%", "76.0% (0.838)"],
        ],
        col_widths=[2.3, 0.92, 1.3, 0.92, 1.31],
        bold_rows=[0],
    )

    # ---------------- SECTION V ----------------
    add_section_heading(doc, "V. Discussion")
    add_body_p(doc, [
        "Unlike DyRAST [9], nanomotion [10], and single-cell imaging methods [11] which have been tested against real and clinical bacteria, RapidResist uses simulated data to evaluate its machine learning pipeline. As such, Table VIII provides a conceptual comparison between RapidResist and existing AST / rapid-AST platforms. Firstly, pooling six technical replicates per run enhanced accuracy by ~2.4–3.5 percentage points and reduced false positives, confirming the practical value of the 8-channel instrument design. Secondly, Logistic Regression performed as well as (and slightly better than) Random Forest (92.8% vs. 91.6% run-level accuracy), indicating that well-engineered early kinetic features – particularly late-window optical density slope – carry the primary discriminative signal."
    ])

    add_styled_table(
        doc,
        "TABLE VIII. Qualitative Comparison of RapidResist with Existing AST Approaches",
        ["Method", "Time", "Core Hardware", "Reported Performance", "Cost / Validation Status"],
        [
            ["Conventional AST [6], [7]", "24–48 h", "Incubators, agar/broth", "Clinical gold standard", "Low equip. / Clinical"],
            ["DyRAST (Speckle + ANN) [9]", "~60 min", "Laser, camera, PC", "MIC comparable to 6 h ref.", "Moderate / Real bacteria"],
            ["Nanomotion + ML [10]", "2–4 h", "AFM cantilever, optics", "89.5–98.9% clinical test", "High / Clinical isolates"],
            ["Single-Cell Imaging [11]", "<30 min", "Microfluidics, microscope", "High qualitative accuracy", "High / Real bacteria"],
            ["RapidResist (This Study)", "~60 min", "8× LED/BPW34/LM358, ESP32", "91.6–92.8% run acc. (sim.)", "~$30 BOM / HW built, ML sim."],
        ],
        col_widths=[1.48, 0.72, 1.58, 1.52, 1.45],
        bold_rows=[4],
    )

    add_body_p(doc, [
        ("Limitations and Further Work: ", True),
        "All classification outputs are based on simulated data. While overlapping growth distributions and run-level variation were explicitly modelled (Table III), real experiments also introduce cell sedimentation, air bubbles, cuvette condensation, heteroresistance, and strain-to-strain lag-time variability that cannot all be captured in simulation. Furthermore, only one experimental binary scenario (",
        ("E. coli", False, True),
        " and 32 µg/mL Ampicillin) was analysed rather than multiple antibiotic concentrations to establish complete MIC profiles. Finally, optical metrology calibration of our physical system has not yet been performed. Subsequent work will: (1) perform optical system characterisation including McFarland standardisation, channel coefficient-of-variation (CV%), 120-minute thermal stability, repeatability, and cross-talk analysis; and (2) conduct controlled BSL-1/BSL-2 laboratory testing using well-characterised ",
        ("E. coli", False, True),
        " susceptible and resistant strains compared against conventional broth microdilution and disk diffusion."
    ])

    # ---------------- SECTION VI ----------------
    add_section_heading(doc, "VI. Conclusion")
    add_body_p(doc, [
        "RapidResist combines a custom-built, electronically stabilised 8-channel photometer (~$30 estimated BOM) with a repeatable, leakage-free data analysis workflow. Early 60-minute optical information achieved run-level accuracy of 91.6% (AUC = 0.970) using Random Forest and 92.8% (AUC = 0.971) using Logistic Regression – both significantly outperforming an operational fixed ‘SI ≤ 0.2’ test (62.3% at 60 minutes) by ~35–45 minutes. Permutation importance analysis of test data confirmed that late-window optical density slope is the key non-redundant predictor. As with all biomedical diagnostic prototypes, optical metrology calibration and supervised laboratory validation with real bacteria are required before making clinical claims. Nevertheless, this work establishes a transparent hardware and computational foundation for affordable rapid antimicrobial susceptibility testing."
    ])

    # ---------------- ACKNOWLEDGMENTS & DATA AVAILABILITY ----------------
    add_section_heading(doc, "Acknowledgments & Data Availability")
    add_body_p(doc, [
        ("Acknowledgments: ", True),
        "The author thanks Mentor CS and the faculty at STEM School for Science and Technology – Sharqia for their guidance and support throughout this work."
    ])
    add_body_p(doc, [
        ("Data and Code Availability: ", True),
        "All numerical results, tables, and plots presented in Sections III–V were produced using two deterministic Python scripts: rapid_resist_sim.py (seed = 42, producing sim_results.json) and sensitivity_check.py. Full simulation code, ESP32 MicroPython acquisition firmware, and circuit diagrams are prepared for archival release (version 1.0) at: https://github.com/<your-username>/RapidResist (update with your live GitHub/Zenodo link prior to submission)."
    ])

    # ---------------- REFERENCES ----------------
    add_section_heading(doc, "References")
    refs = [
        '[1] C. J. L. Murray et al., "Global burden of bacterial antimicrobial resistance in 2019: A systematic analysis," The Lancet, vol. 399, no. 10325, pp. 629–655, Feb. 2022, doi: 10.1016/S0140-6736(21)02724-0.',
        '[2] GBD 2021 Antimicrobial Resistance Collaborators, "Global burden of bacterial antimicrobial resistance 1990–2021: A systematic analysis with forecasts to 2050," The Lancet, vol. 404, no. 10459, pp. 1199–1226, Sep. 2024, doi: 10.1016/S0140-6736(24)01867-1.',
        '[3] A. Kumar et al., "Duration of hypotension before initiation of effective antimicrobial therapy is the critical determinant of survival in human septic shock," Crit. Care Med., vol. 34, no. 6, pp. 1589–1596, Jun. 2006, doi: 10.1097/01.CCM.0000217961.75225.E9.',
        '[4] L. Evans et al., "Surviving Sepsis Campaign: International guidelines for management of sepsis and septic shock 2021," Crit. Care Med., vol. 49, no. 11, pp. e1063–e1143, Nov. 2021, doi: 10.1097/CCM.0000000000005337.',
        '[5] S. S. Kadri et al., "Inappropriate empirical antibiotic therapy for bloodstream infections based on discordant in-vitro susceptibilities: A retrospective cohort analysis of prevalence, predictors, and mortality risk in US hospitals," Lancet Infect. Dis., vol. 21, no. 2, pp. 241–251, Feb. 2021, doi: 10.1016/S1473-3099(20)30477-1.',
        '[6] A. van Belkum, C.-A. D. Burnham, J. W. A. Rossen, F. Mallard, O. Rochas, and W. M. Dunne, "Innovative and rapid antimicrobial susceptibility testing systems," Nat. Rev. Microbiol., vol. 18, no. 5, pp. 299–311, May 2020, doi: 10.1038/s41579-020-0327-x.',
        '[7] I. Gajic et al., "Antimicrobial susceptibility testing: A comprehensive review of currently used methods," Antibiotics, vol. 11, no. 4, Art. no. 427, Mar. 2022, doi: 10.3390/antibiotics11040427.',
        '[8] E. A. Idelevich and K. Becker, "How to accelerate antimicrobial susceptibility testing," Clin. Microbiol. Infect., vol. 25, no. 11, pp. 1347–1355, Nov. 2019, doi: 10.1016/j.cmi.2019.04.025.',
        '[9] K. Zhou et al., "Dynamic laser speckle imaging meets machine learning to enable rapid antibacterial susceptibility testing (DyRAST)," ACS Sensors, vol. 5, no. 10, pp. 3140–3149, Oct. 2020, doi: 10.1021/acssensors.0c01238.',
        '[10] A. Sturm et al., "Accurate and rapid antibiotic susceptibility testing using a machine learning-assisted nanomotion technology platform," Nat. Commun., vol. 15, Art. no. 2037, Mar. 2024, doi: 10.1038/s41467-024-46213-y.',
        '[11] Ö. Baltekin, A. Boucharin, E. Tano, D. I. Andersson, and J. Elf, "Antibiotic susceptibility testing in less than 30 minutes using direct single-cell imaging," Proc. Natl. Acad. Sci. USA, vol. 114, no. 34, pp. 9170–9175, Aug. 2017, doi: 10.1073/pnas.1708558114.',
        '[12] J. Beal et al., "Robust estimation of bacterial cell count from optical density," Commun. Biol., vol. 3, no. 1, Art. no. 512, Sep. 2020, doi: 10.1038/s42003-020-01127-5.',
        '[13] R. R. Puccinelli, J. P. Cabrera, E. Huynh, P. M. Lebel, and R. Gómez-Sjöberg, "Portable low-cost optical density meter," bioRxiv, May 2021, doi: 10.1101/2021.05.14.444207.',
        '[14] J. S. Deutzmann et al., "Low-cost clamp-on photometers (ClampOD) and tube photometers (TubeOD) for online cell density determination," Front. Microbiol., vol. 12, Art. no. 790576, Jan. 2022, doi: 10.3389/fmicb.2021.790576.',
        '[15] J. Serôdio, A. Bastos, S. Frankenbach, J. C. Frommlet, A. C. Esteves, and H. Queiroga, "The ‘Erlenmeter’: A low-cost, open-source turbidimeter for no-sampling phenotyping of microorganism growth," PeerJ, vol. 12, Art. no. e17659, Jul. 2024, doi: 10.7717/peerj.17659.',
        '[16] L. Breiman, "Random forests," Mach. Learn., vol. 45, no. 1, pp. 5–32, Oct. 2001, doi: 10.1023/A:1010933404324.',
        '[17] F. Pedregosa et al., "Scikit-learn: Machine learning in Python," J. Mach. Learn. Res., vol. 12, pp. 2825–2830, Oct. 2011.',
        '[18] Clinical and Laboratory Standards Institute (CLSI), "Performance Standards for Antimicrobial Susceptibility Testing," 34th ed., CLSI supplement M100, Wayne, PA, USA, 2024.',
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.30)
        p.paragraph_format.first_line_indent = Inches(-0.30)
        p.paragraph_format.space_after = Pt(3.5)
        p.paragraph_format.line_spacing = 1.12
        r = p.add_run(ref)
        r.font.name = "Times New Roman"
        r.font.size = Pt(9.0)
        r.font.color.rgb = DARK_RGB

    doc.save(str(OUT_DOCX))
    print(f"Saved final formatted manuscript: {OUT_DOCX}")


if __name__ == "__main__":
    build_final_docx()
