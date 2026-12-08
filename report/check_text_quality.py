import pymupdf

doc = pymupdf.open(r"C:\Users\neema\OneDrive\Documents\behavioral-epidemic-project\report\combined_phase2_phase3_simple_guide.pdf")
print("=== FULL DOCUMENT TEXT AUDIT ===")
for i, page in enumerate(doc):
    text = page.get_text()
    print(f"\n--- PAGE {i+1} ---")
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    print(f"Total lines: {len(lines)}")
    # check for suspicious characters or unrendered LaTeX
    suspicious = [l for l in lines if any(s in l for s in ["\ufffd", "ext{", "\\text", "$", "Undefined"])]
    if suspicious:
        print(f"SUSPICIOUS STRINGS ON PAGE {i+1}:")
        for s in suspicious:
            print("  ", s)
    else:
        print("Clean! No suspicious strings.")
