import pymupdf
import os

doc = pymupdf.open(r"C:\Users\neema\OneDrive\Documents\behavioral-epidemic-project\report\combined_phase2_phase3_simple_guide.pdf")
for i, page in enumerate(doc):
    blocks = page.get_text("blocks")
    print(f"\n=== PAGE {i+1} ({len(blocks)} blocks) ===")
    content_blocks = [b for b in blocks if b[1] >= 40 and b[3] <= 754]
    for b in content_blocks:
        preview = b[4].strip().replace("\n", " ")[:90]
        print(f"  y0={b[1]:5.1f}, y1={b[3]:5.1f}, h={b[3]-b[1]:4.1f}: {preview}")
