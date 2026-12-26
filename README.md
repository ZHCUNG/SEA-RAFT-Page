# SEA-RAFT · One Pixel, Five Predictions

An interactive, self-contained project page for **SEA-RAFT: Simple, Efficient, Accurate RAFT for Optical Flow** (ECCV 2024).

**Original Paper:** [SEA-RAFT: Simple, Efficient, Accurate RAFT for Optical Flow](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/01065.pdf)  
**Authors:** [Yihan Wang](https://memoryslices.github.io/), [Lahav Lipson](https://www.lahavlipson.com/), [Jia Deng](https://www.cs.princeton.edu/~jiadeng/) · Princeton University (ECCV 2024)

[Paper PDF (ECVA)](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/01065.pdf) · [Springer DOI](https://doi.org/10.1007/978-3-031-72667-5_3) · [Official Code](https://github.com/princeton-vl/SEA-RAFT) · [Spring-S Weights](https://huggingface.co/MemorySlices/Tartan-C-T-TSKH-spring540x960-S/tree/main) · [Local Page (`index.html`)](./index.html)

> **Disclaimer:** This is an independent course project page created for visualization, supplementary experiments, and academic review. It is not the official authors' webpage.

## Overview

SEA-RAFT predicts optical flow through an initial estimate followed by iterative updates. This page pairs visual walkthroughs of the method with offline experiments using the authors' pretrained **SEA-RAFT-S (`Spring-S`)** checkpoint to examine a concrete question: **how often do extra updates actually improve accuracy?**

Key highlights on the page:
- **Interactive flow & pixel probes:** Inspect per-pixel trajectories across all five predictions (initial estimate + steps 1–4), compare error maps side by side or with a swipe divider, and zoom/pan into fine details.
- **Controlled ground-truth experiments (50 images):** On 50 GrabCut paired-crop images with a known 24 px rightward shift, step 2 → step 4 mean endpoint error (EPE) **fell on 24 images and rose on 26** (e.g., book cover `0.1560 → 0.4792 px` vs. scissors `0.0359 → 0.0204 px`).
- **Method & training schematics:** Interactive SEA-RAFT vs. RAFT architecture comparison, four-level correlation lookup explorer, Mixture of Laplace (MoL) loss slider lab, rigid-flow camera parallax demo, and paper benchmark charts (Tables 1, 3, and 4).
- **Latency & uncertainty analysis:** Median inference time rose by **22.34 ms** (`81.92 → 104.26 ms`) from step 2 to step 4 on the 6 timed images (RTX 3050 Laptop GPU, 512 × 320, FP32), and uncertainty score `U` fell while EPE rose at **27.13%** of valid pixels on average across the 44 new images.
- **55-second captioned walkthrough video:** Eight chaptered segments linked directly back to the corresponding interactive experiments.

## Quick Start

No build step or frontend package installation is required—the page uses vanilla HTML, CSS, JavaScript, Canvas, and SVG.

- **Offline viewing:** Open [index.html](./index.html) directly in a desktop browser (`file://`). Keep `assets/` and relative paths intact if copying the folder.
- **Local static server (optional):**
  ```powershell
  python -m http.server 8000
  ```
  Then open `http://localhost:8000/`.
- **GitHub Pages:** Ready to serve directly from the repository root (`main` branch, `/ (root)`).

> External links to the paper, author homepages, Spring leaderboard, upstream code, and Hugging Face weights require an internet connection. The layout is designed primarily for desktop viewports (`1280×720` to `1920×1080`).

## Page Walkthrough

1. **Overview & Optical Flow Demo (`#overview`, `#flow`)**  
   Paper title, authors, and core question. Click **Try the flow demo** to enter the two-frame dog demo, select a pixel, and step through or play all five predictions while the coordinate trajectory plot and table track the active step.
2. **Interactive Lab & Explore Mode (`#lab`)**  
   Compares step 2 vs. step 4 mean EPE for the book cover and scissors alongside an interactive pixel lab, five-step breakdown table, side-by-side endpoint plots, and the paired-crop / moving-bear ground-truth demos. Switch to **Explore** to choose samples, layers, left/right steps, 32 px border trim, swipe view, and zoom/pan; returning to guided mode restores the previous viewing state.
3. **Method & Training (`#method`, `#training`)**  
   Toggle between SEA-RAFT and RAFT in a single architecture diagram while the book cover figure marks each model's first lookup location (and SEA-RAFT training supervision along the bottom). Step through three candidate patches and four-level correlation windows, vary the Mixture of Laplace (MoL) residual/weight/scale parameters, and drag the rigid-flow camera demo.
4. **Paper Results (`#paper`)**  
   Interactive charts and summaries covering the ablation study (Table 4), M/L accuracy-vs-speed trade-off (Table 3 & Table 5), Spring test set results (Table 1 & [Spring leaderboard](https://www.spring-benchmark.org/132/)), and TartanAir pretraining gains on Sintel.
5. **Further Analysis (`#stats`)**  
   Tile grids and a sortable per-image table across all 50 paired-crop images, leave-one-out sensitivity checks, shift-size comparisons (original 6 images), inference latency benchmarks, and within-image / cross-image uncertainty `U` analyses (quintiles and Spearman's ρ).
6. **55-Second Experiment Video (`#video`)**  
   Eight chaptered segments. At 34 s the scissors view uses the unified 0–1 px error scale, switching to the 0–0.10 px detail scale at 36 s. Pause and click **Open this experiment** to jump straight to the corresponding section, then use the floating return button to restore playback position.
7. **Reproduction & Resources (`#resources`)**  
   Downloadable [measurements.zip](./assets/measurements.zip), [experiment-code.zip](./assets/experiment-code.zip), [experiments.mp4](./assets/experiments.mp4), hardware timing summary, credits, and BibTeX citation.

## Data & Limitations

- All results are precomputed offline from the authors' `Spring-S` checkpoint (`SEA-RAFT-S`); the page neither trains models nor runs live inference.
- The dog image pair has predictions only (no ground truth). In the moving-bear demonstration, the foreground translates independently by 28 px to the right.
- 50 GrabCut base images construct paired-crop experiments with a known 24 px rightward shift. The original 6 images and the moon (`fullmoon`) image support pixel-level inspection; the remaining 43 images provide per-image summary metrics.
- Interactive pixel probes sample a 4 px grid; whole-image metrics evaluate all valid pixels at full resolution, weighting each base image equally in group means. Latency benchmarks cover the original 6 images only.
- Synthetic translations are insufficient to establish a universal stopping iteration on natural video, and the uncertainty score `U` is not calibrated to prediction accuracy.
- The RAFT path, three-candidate features, correlation volume, illustrative updates, and camera-motion visuals are explanatory schematics.

## Project Structure & Verification

```text
SEA-RAFT-Page/
├── index.html          # Main page markup (sections 01–08)
├── style.css           # Stylesheet (desktop-first, reduced-motion aware)
├── main.js             # Navigation, flow demo, coordinate plot, video chapters
├── lab.js              # Ground-truth demos, guided/explore lab, lazy loading, return bar
├── method.js           # Method schematics, MoL loss lab, rigid-flow parallax, paper charts
├── analysis.js         # 50-image stats, leave-one-out, latency, uncertainty U analysis
├── mark.svg / waves.svg
├── assets/             # Precomputed grids, images, video, ZIP bundles, LICENSE.txt
└── tools/
    ├── prepare.py      # Rebuilds assets/ from sibling ../pilot outputs (overwrites assets)
    ├── movie.py        # Renders assets/experiments.mp4 via Pillow + Arial + ffmpeg
    └── test_page.py    # Playwright Chromium desktop regression suite
```

- **Performance & accessibility:** Sample thumbnails, method illustrations, and the video poster load lazily as sections approach the viewport. Enabling OS `prefers-reduced-motion` disables auto-play previews and UI transitions while keeping manual controls active.
- **Asset scripts:** Run `tools/prepare.py` or `tools/movie.py` only when regenerating assets—both overwrite existing files under `assets/`. Python is not required for browsing.
- **Automated regression checks:** `tools/test_page.py` checks local desktop layouts and interactions in Playwright Chromium (writing screenshots to `../tmp/sea-raft-page-qa`). Requires `playwright` with Chromium installed:
  ```powershell
  python tools/test_page.py 1366 1440
  ```
  Browser emulation does not replace testing on physical devices.

## Citation

If you reference SEA-RAFT, please cite the original ECCV 2024 paper:

```bibtex
@inproceedings{wang2024searaft,
  title={SEA-RAFT: Simple, Efficient, Accurate RAFT for Optical Flow},
  author={Wang, Yihan and Lipson, Lahav and Deng, Jia},
  booktitle={European Conference on Computer Vision},
  year={2024},
  doi={10.1007/978-3-031-72667-5_3}
}
```

## Credits & License

- Model, upstream implementation ([`princeton-vl/SEA-RAFT`](https://github.com/princeton-vl/SEA-RAFT/tree/9137517ba24e628442aec097d3afe71d03503b75)), and dog image pair: **Princeton Vision & Learning Lab**. Upstream code license (BSD 3-Clause) is included in [assets/LICENSE.txt](./assets/LICENSE.txt).
- Synthetic shift evaluations use 50 GrabCut images (with the moving bear evaluated separately); image rights remain with their respective owners.
- **Public release notice:** Verify usage and attribution terms for the authors' sample images, GrabCut images, and derived visual assets before public distribution.
