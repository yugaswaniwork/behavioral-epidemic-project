import pymupdf

doc = pymupdf.open(r"C:\Users\neema\OneDrive\Documents\behavioral-epidemic-project\report\combined_phase2_phase3_simple_guide.pdf")

for i in range(len(doc)):
    page = doc[i]
    pix = page.get_pixmap(dpi=150)
    pix.save(f"C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/report/pdf_preview/combined/page_{i+1}.png")

print("All 8 preview pages re-rendered.")
