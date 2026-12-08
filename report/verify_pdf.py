import pymupdf

doc = pymupdf.open(r'C:\Users\neema\OneDrive\Documents\behavioral-epidemic-project\report\behavioral_epidemic_project_workflow_guide.pdf')
print(f"Total Pages: {len(doc)}")

for i, page in enumerate(doc):
    blocks = page.get_text('blocks')
    content_blocks = [b for b in blocks if b[1] >= 42 and b[3] <= 745]
    if content_blocks:
        first_b = min(content_blocks, key=lambda b: b[1])
        last_b = max(content_blocks, key=lambda b: b[3])
        print(f"Page {i+1}: top y0 = {first_b[1]:.1f}, bottom y1 = {last_b[3]:.1f}, fill = {last_b[3] - first_b[1]:.1f} pt, bottom gap = {752 - last_b[3]:.1f} pt")
    
    # Render PNG
    pix = page.get_pixmap(dpi=150)
    pix.save(f'C:/Users/neema/OneDrive/Documents/behavioral-epidemic-project/report/pdf_preview/v2_page_{i+1}.png')

print("All preview images saved.")
