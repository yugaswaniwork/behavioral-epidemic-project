import pymupdf
import os

pdf_path = r"C:\Users\neema\OneDrive\Documents\behavioral-epidemic-project\report\combined_phase2_phase3_simple_guide.pdf"
doc = pymupdf.open(pdf_path)
print(f"Total Pages: {len(doc)}")

for i, page in enumerate(doc):
    text = page.get_text()
    ufffd_count = text.count("\ufffd")
    blocks = page.get_text("blocks")
    # content blocks between footer line (38) and header line (750)
    # note in pymupdf (0,0) is top-left, height is 792 pt
    # header is at top: y ~ 36-42. footer is at bottom: y ~ 750-766
    content = [b for b in blocks if b[1] >= 40 and b[3] <= 754]
    if content:
        top_y = min(b[1] for b in content)
        bot_y = max(b[3] for b in content)
        fill = bot_y - top_y
        gap = 754 - bot_y
        print(f"Page {i+1}: ufffd={ufffd_count}, top={top_y:.1f}, bot={bot_y:.1f}, fill={fill:.1f}, bot_gap={gap:.1f}")
    else:
        print(f"Page {i+1}: NO CONTENT BLOCKS FOUND")

# Also check for overlapping words or text
print("\nChecking for word collisions...")
collision_count = 0
for i, page in enumerate(doc):
    words = page.get_text("words") # (x0, y0, x1, y1, word, block_no, line_no, word_no)
    for j in range(len(words)):
        for k in range(j + 1, min(j + 20, len(words))):
            w1 = words[j]
            w2 = words[k]
            # same block/line or different
            # check significant overlap (area of intersection > 50% of min area)
            dx = max(0, min(w1[2], w2[2]) - max(w1[0], w2[0]))
            dy = max(0, min(w1[3], w2[3]) - max(w1[1], w2[1]))
            inter = dx * dy
            if inter > 0:
                area1 = (w1[2] - w1[0]) * (w1[3] - w1[1])
                area2 = (w2[2] - w2[0]) * (w2[3] - w2[1])
                if area1 > 0 and area2 > 0 and inter / min(area1, area2) > 0.4:
                    print(f"Page {i+1} collision: '{w1[4]}' and '{w2[4]}' at rects {w1[:4]} vs {w2[:4]}")
                    collision_count += 1
print(f"Total word collisions: {collision_count}")
