# SEA-RAFT · One Pixel, Five Predictions

An interactive, self-contained project page for **SEA-RAFT: Simple, Efficient, Accurate RAFT for Optical Flow** (ECCV 2024, Princeton University).

Open [index.html](./index.html) directly in a desktop browser for offline viewing, or host the repository root directly on GitHub Pages. Keep the relative structure of `assets/` intact when copying or deploying the directory. External links to the [original paper](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/01065.pdf), author homepages, [upstream repository](https://github.com/princeton-vl/SEA-RAFT), and [pretrained weights](https://huggingface.co/MemorySlices/Tartan-C-T-TSKH-spring540x960-S/tree/main) require an internet connection.

> **Note:** This is an independent course project page created for academic review and visualization, not the official authors' webpage.

## Page Walkthrough

1. **Overview & Optical Flow Demo (`#overview`, `#flow`)**  
   Presents the paper title, authors, and core question. Click **Try the flow demo** to enter the two-frame dog demo, select a pixel, and step through or play all five iterative predictions while the expanded coordinate trajectory plot and table track the active step.
2. **Interactive Lab (`#lab`)**  
   Pairs the step 2 vs. step 4 mean endpoint error (EPE) summaries for the book cover and scissors with an interactive pixel-level comparison. Switch samples using the top cards, then inspect the book cover center, top-left corner, scissors pivot, or any other pixel. The five-step table highlights the two selected steps, followed by side-by-side endpoint plots (selected steps vs. all five predictions) and the paired-crop / moving-bear ground-truth demos.
3. **Explore Mode**  
   Switch to **Explore** to choose samples, visualization layers, left/right iterations, and evaluation regions (including trimming 32 px per side), or use swipe comparison, zoom, and pan. Switching back to guided mode restores the previous viewing state.
4. **Method & Paper Results (`#method`, `#paper`)**  
   Toggle between SEA-RAFT and RAFT within the same architecture diagram while the book cover figure highlights where each model performs its first lookup; the SEA-RAFT view also shows training supervision along the bottom. Click candidate patches on the book cover to step through similarity scores, four-level lookup windows, and flow updates. Interact with the single-axis residual slider, Mixture of Laplace (MoL) mixture weight and scale, and rigid-flow camera motion. Paper comparisons for the M and L configurations are plotted from Table 3 alongside Table 4 ablations and Table 1 Spring test metrics.
5. **Further Analysis (`#stats`)**  
   Tile grids summarize how many images improved vs. worsened across the 50 paired-crop images, accompanied by a per-image table ordered by ΔEPE with five-step errors and change bars. Select any image to compare the full group mean against the leave-one-out mean without altering the original statistics; the original 6 images link directly back into the lab. Below are inference latency measurements and uncertainty score `U` analyses across iterations, within images (quintiles and Spearman's ρ), and across images.
6. **55-Second Experiment Video (`#video`)**  
   Organized into eight chapters. At 34 s the scissors comparison uses the unified 0–1 px error scale, switching to the 0–0.10 px detail scale at 36 s. Pause and click **Open this experiment** to jump straight to the matching section, then use the floating return button to resume at the same timestamp.

## Data & Limitations

- All results are precomputed offline from the authors' `Spring-S` checkpoint (`SEA-RAFT-S`); the page neither trains models nor performs live inference.
- The dog image pair has predictions only (no ground truth). In the moving-bear demonstration, the foreground translates independently by 28 px to the right.
- 50 GrabCut base images are used to construct paired-crop experiments with a known 24 px rightward shift. The original 6 images and the moon (`fullmoon`) image support pixel-level inspection; the remaining 43 images provide per-image summary metrics.
- Interactive pixel probes sample a 4 px grid; whole-image metrics evaluate all valid pixels at original resolution, weighting each base image equally in group means. Latency benchmarks cover the original 6 images only.
- Synthetic translations are insufficient to establish a universal stopping iteration on natural video, and the uncertainty score `U` is not calibrated to prediction accuracy.
- The RAFT comparison path, three-candidate features, correlation volume, illustrative updates, and camera-motion diagrams are schematic explanations.
- Measurement CSVs and local experiment scripts are bundled in [assets/measurements.zip](./assets/measurements.zip) and [assets/experiment-code.zip](./assets/experiment-code.zip).
- **Rights & Attribution:** Before public release, verify usage and attribution terms for the authors' sample images, GrabCut images, and derived visual assets. The upstream SEA-RAFT code license is included in [assets/LICENSE.txt](./assets/LICENSE.txt).

## Structure & Verification

- **Core scripts:**
  - `main.js` — navigation, optical flow demo, coordinate trajectory plot, and video chapters.
  - `lab.js` — ground-truth demos, guided/explore lab views, lazy loading, and cross-section return navigation.
  - `method.js` — architecture walkthrough, correlation lookup, MoL loss lab, rigid-flow parallax, and paper result charts.
  - `analysis.js` — 50-image statistics, leave-one-out checks, latency charts, and uncertainty `U` analysis.
- **Zero frontend dependencies:** Built with vanilla HTML, CSS, JavaScript, Canvas, and SVG. Sample thumbnails, method illustrations, and the video poster load lazily as sections enter view. When `prefers-reduced-motion` is enabled in the OS, auto-play previews and UI transitions are disabled while manual controls remain available.
- **Asset generation (`tools/`):**
  - `tools/prepare.py` rebuilds packaged site assets (including the three preset 2D readings, foreground mask, quintile bins, and downloadable archives) from precomputed outputs in a sibling `../pilot` directory.
  - `tools/movie.py` renders `assets/experiments.mp4` from stored measurements using Arial and `ffmpeg`.
  - Run `prepare.py` or `movie.py` only when regenerating assets; both overwrite existing files under `assets/`. Python is not required for browsing the page.
- **Automated regression checks:**  
  `tools/test_page.py` runs local-file desktop regression checks via Playwright Chromium and writes screenshots to `../tmp/sea-raft-page-qa`. It checks `1366×768` and `1440×900` by default, or any custom viewport widths passed on the command line. From the `SEA-RAFT-Page` directory:

```powershell
python tools/test_page.py 1366 1440
```

Browser emulation does not replace testing on physical devices. The design's 15-second, 90-second, and 5–8-minute reading-time goals remain pending user-study validation.
