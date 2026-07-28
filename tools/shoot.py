"""Screenshot the banner SVGs at chosen points on the timeline."""
import sys
from playwright.sync_api import sync_playwright

# seconds into the document timeline: intro mid, portrait hold, then each logo
SHOTS = [(1.2, "intro"), (4.6, "portrait"), (8.2, "python"),
         (11.5, "glyph"), (14.8, "vercel")]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium-1194/chrome-linux/chrome")
    for mode in ("dark", "light"):
        for t, tag in SHOTS:
            pg = b.new_page(viewport={"width": 1180, "height": 610},
                            device_scale_factor=2)
            pg.goto(f"file:///{sys.argv[1]}/out/{mode}.svg")
            # freeze SMIL at an exact time instead of sleeping, so the frame is
            # deterministic rather than whatever the render loop happened to hit
            pg.evaluate(f"""() => {{
                const s = document.rootElement;
                s.pauseAnimations();
                s.setCurrentTime({t});
            }}""")
            pg.wait_for_timeout(220)
            pg.screenshot(path=f"shots/{mode}_{tag}.png")
            pg.close()
    b.close()
print("done")
