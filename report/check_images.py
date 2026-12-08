from PIL import Image
files = [
    "figures/06_awareness_vs_baseline.png",
    "figures/08_md_in_sample_fits.png",
    "figures/08_blindfolded_exam_forecasts.png"
]
for f in files:
    im = Image.open(f)
    w, h = im.size
    print(f"{f}: {w}x{h}, aspect={w/h:.3f}")
