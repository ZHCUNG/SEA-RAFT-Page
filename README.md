# SEA-RAFT · One Pixel, Five Predictions

An interactive, self-contained project page for **SEA-RAFT: Simple, Efficient, Accurate RAFT for Optical Flow** (ECCV 2024).

**Original Paper:** [SEA-RAFT: Simple, Efficient, Accurate RAFT for Optical Flow](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/01065.pdf)  
**Authors:** [Yihan Wang](https://memoryslices.github.io/), [Lahav Lipson](https://www.lahavlipson.com/), [Jia Deng](https://www.cs.princeton.edu/~jiadeng/) · Princeton University (ECCV 2024)

[**Project page (publication pending)**](https://zhcung.github.io/SEA-RAFT-Page/) · [Paper PDF (ECVA)](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/01065.pdf) · [Springer DOI](https://doi.org/10.1007/978-3-031-72667-5_3) · [Official Code](https://github.com/princeton-vl/SEA-RAFT) · [Spring-S Weights](https://huggingface.co/MemorySlices/Tartan-C-T-TSKH-spring540x960-S/tree/main) · [Local Page (`index.html`)](./index.html)

> **Disclaimer:** This is an independent course project page created for visualization, supplementary experiments, and academic review. It is not the official authors' webpage.

## Overview

SEA-RAFT predicts optical flow through an initial estimate followed by iterative updates. This page pairs visual walkthroughs of the method with offline experiments using the authors' pretrained **SEA-RAFT-S (`Spring-S`)** checkpoint to examine a concrete question: **how often do extra updates actually improve accuracy?**

Key highlights on the page:
- **Interactive flow & pixel probes:** Inspect per-pixel trajectories across all five predictions (initial estimate + steps 1–4), compare error maps side by side or with a swipe divider, and zoom/pan into fine details.
- **50 controlled translations**. With a known 24 px rightward shift, EPE fell on 24 images and rose on 26 from step 2 to 4. The mean change was −0.0110 px across all 50 images and +0.0625 px without Moon. From step 4 to 12, EPE rose on 48/50 images, including 48/49 excluding Moon. Scissors reached its minimum at step 12 after a small increase at step 5.
- **Texture and flow changes**. On 49 images with distinct gradient thresholds, mean EPE increased by 0.0701 px in the high-gradient group and 0.0469 px in the low-gradient group from step 2 to 4. Both cutoffs are zero on Moon. We omit it from this comparison and keep it in whole-image analyses. Ties at Q25 and Q75 are included.
- **Eight Middlebury flow pairs**. We evaluated three hidden-texture, four synthetic and one stereo pair. EPE fell on 7/8 pairs from step 2 to 4, then rose on 6/8 from step 4 to 12. The latter change was small on average (0.2396 → 0.2410 px). At step 4, Spearman’s ρ between U and EPE averaged +0.168, positive in five scenes and negative in three. From step 2 to 4, the fraction of valid pixels with lower U and higher EPE averaged 21.51% across the eight scenes.
- **Method and paper results**. Explore the architecture, four-level correlation lookup, mixture of Laplace loss, camera motion and selected accuracy and latency results from Tables 1–5. The interactive Table 3 comparison includes six reference models under 400 ms.
- **Latency and uncertainty**. Median inference time rose from 81.92 to 104.26 ms (+22.34 ms) between steps 2 and 4. In a separate run it rose from 91.29 to 166.47 ms (+75.17 ms, +82%) between steps 4 and 12. Both runs timed six images on an RTX 3050 Laptop GPU (512 × 320, FP32). On the new 44 images the fraction of valid pixels with lower U and higher EPE from step 2 to 4 averaged 27.13%.
- **Narrated & captioned walkthrough video (3:05):** Eleven chaptered segments (*From one pixel to the full study*) with open-source English voiceover (Kokoro-82M, Apache 2.0) covering the flow demo, Book/Scissors lab, 50-image Moon leave-one-out, steps 0–12 & gradient diagnostics, uncertainty `U`, eight Middlebury pairs, and latency/takeaway—each linked directly back to its interactive experiment.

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
   Interactive charts and summaries covering the ablation study (Table 4), Sintel/KITTI accuracy-vs-latency comparisons against RAFT, GMA, RPKNet, GMFlow+, SKFlow, and FlowFormer++ with an `M vs. L zoom` view (Table 3 & Table 5), Spring test set baselines (Table 1 & [Spring leaderboard](https://www.spring-benchmark.org/132/)), and TartanAir pretraining gains on Sintel (Table 2).
5. **Further Analysis (`#stats`)**  
   Tile grids and a sortable per-image table across all 50 paired-crop images, leave-one-out sensitivity checks, shift-size comparisons (original 6 images), inference latency benchmarks, within-image / cross-image uncertainty `U` analyses, **extended 0–12 iteration trajectories & texture/drift diagnostics (`#extended`)**, and the **eight Middlebury pairs with ground truth (`#realCheck`)**.
6. **Narrated Walkthrough Video (`#video`, *From one pixel to the full study*)**  
   Eleven chaptered segments (185 s) with open-source Kokoro-82M English voiceover and captions. Direction transitions from the dog’s nose to the road at 00:16, Scissors switches from the 0–1 px error scale to the 0–0.10 px detail scale at 01:10, and Steps 0–12 switches from the best-step histogram to gradient thresholds at 01:47. Pause and click **Open this experiment** to jump straight to the matching section and state, then use the floating return button to restore playback position.
7. **Reproduction & Resources (`#resources`)**  
   Downloadable [measurements.zip](./assets/measurements.zip), [experiment-code.zip](./assets/experiment-code.zip), [experiments.mp4](./assets/experiments.mp4), hardware timing summary, credits, and BibTeX citation.

## Data & Limitations

- All results are precomputed offline from the authors' `Spring-S` checkpoint (`SEA-RAFT-S`); the page neither trains models nor runs live inference.
- The dog image pair has predictions only (no ground truth). In the moving-bear demonstration, the foreground translates independently by 28 px to the right.
- 50 GrabCut base images construct paired-crop experiments with a known 24 px rightward shift. The original 6 images and the moon (`fullmoon`) image support pixel-level inspection; the remaining 43 images provide per-image summary metrics.
- Interactive pixel probes sample a 4 px grid; whole-image metrics evaluate all valid pixels at full resolution, weighting each base image equally in group means. Latency benchmarks cover the original 6 images only.
- Synthetic translations are insufficient to establish a universal stopping iteration on natural video, and the uncertainty score `U` is not calibrated to prediction accuracy.
- The RAFT path, three-candidate features, correlation volume, illustrative updates, and camera-motion visuals are explanatory schematics.

## Reproduce the results

Extract [Scripts ZIP](./assets/experiment-code.zip) and [Data ZIP](./assets/measurements.zip) into the same empty folder. From that folder, run the following commands with Python 3.12. Both commands use only the standard library.

```sh
python verify.py
python supplement/pack_extended.py --data extended --out extended.js
```

The data download includes the step 0–12 measurements for all 50 images, gradient diagnostics, both sets of timings, and results for each Middlebury pair. The second command regenerates [the data used by the extended charts](./assets/extended.js). For a full CUDA run with the authors’ checkpoint, follow [the experiment instructions](./tools/experiments/README.md) and run `python reproduce.py`, then `python verify.py --run`. The downloads omit model weights and input archives.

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
    ├── experiments/    # Source of the experiment scripts download
    ├── bundles.py      # Packages both downloads and regenerates extended.js
    ├── prepare.py      # Rebuilds assets/ from sibling ../pilot outputs (overwrites assets)
    ├── movie.py        # Renders assets/experiments.mp4 via Pillow + ffmpeg with Kokoro-82M voiceover
    ├── test_page.py    # Playwright Chromium desktop regression suite
    └── test_release.py # HTTP subpath, navigation, video, downloads and failed requests
```

- **Performance & accessibility:** Sample thumbnails, method illustrations, and the video poster load lazily as sections approach the viewport. Enabling OS `prefers-reduced-motion` disables auto-play previews and UI transitions while keeping manual controls active.
- **Asset scripts:** Run `tools/prepare.py` or `tools/movie.py` only when regenerating assets—both overwrite existing files under `assets/`. Python is not required for browsing.
- **Automated regression checks:** `tools/test_page.py` checks local desktop layouts and interactions in Playwright Chromium (writing screenshots to `../tmp/sea-raft-page-qa`). Requires `playwright` with Chromium installed:
  ```powershell
  python tools/test_page.py 1366 1440
  python tools/test_release.py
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
- The [upstream dog image pair](https://github.com/princeton-vl/SEA-RAFT/tree/9137517ba24e628442aec097d3afe71d03503b75/custom) illustrates predictions without ground truth. Synthetic shifts use 50 [GrabCut images](https://github.com/uncbiag/SimpleClick#datasets). The moving-bear case uses the teddy mask and is evaluated separately. Image rights remain with their owners.
- The eight [Middlebury flow pairs](https://vision.middlebury.edu/flow/data/) come from S. Baker, D. Scharstein, J. P. Lewis, S. Roth, M. J. Black, and R. Szeliski, *A Database and Evaluation Methodology for Optical Flow*, IJCV 2011. The page and data archive include numerical results for each scene. Obtain the input images and flow files from the benchmark.
- **Video narration:** Synthesized offline with the open-source [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) voice model (Apache 2.0, `kokoro-onnx` v1.0, voice `af_heart`).
- **Public release notice:** Verify usage and attribution terms for the authors' sample images, GrabCut images, and derived visual assets before public distribution.
