# Banner generator

Rebuilds `assets/dark.svg` and `assets/light.svg`.

    pip install Pillow numpy scipy
    cd tools && python3 banner.py     # writes out/{dark,light}.svg

| file | role |
| --- | --- |
| `banner.py` | layout, theming, SMIL animation, SVG assembly |
| `portrait.py` | background segmentation, head+shoulders crop, serpentine Floyd-Steinberg |
| `logos.py` | logo masks + traveller point sampling |
| `svgpath.py` | SVG path parser / bezier flattener |
| `shoot.py` | Chromium screenshots at fixed points on the timeline (needs playwright) |

`src/portrait_src.png` is the source photo, committed so the build is reproducible.
