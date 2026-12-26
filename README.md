# morphstage • Head v2
1. Put a local GNM Body 4.0 export beside this code as assets/gnm, or use --gnm. See [GUIDE.md](GUIDE.md) for the pinned exporter and Japanese instructions.
2. Python 3.10+ and NumPy build all eight roles with `python pack.py Heads --tests poses --res 1536`.
3. One frame with maps uses `python head.py example/head.npz --actor A --mood joy --target -0.4 1.60 1.3 --maps 1536`.
4. CPU proof with Blender 4.5 uses `blender -b -t 12 -P portrait.py -- example/head.npz proof.png --maps example`.
5. Each cast folder has near.npz, far.npz, materials.json and three skin PNGs. Positions and radii use metres, Y up and Z forward.
6. Use skin_corner_uv at seams. Render hair strips or strands, once. [GUIDE.md](GUIDE.md) describes joining the original body.
7. [CHECKS.md](CHECKS.md) gives the measurements, verification commands and limits. No trained weights, portraits or private inputs are distributed here.
8. MIT for original source, Apache-2.0 for GNM data. See [SOURCES.md](SOURCES.md) and [LICENSE](LICENSE).
