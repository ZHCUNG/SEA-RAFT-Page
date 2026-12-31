# Reproducing the SEA-RAFT-S measurements

## Check the published numbers

Extract **experiment-code.zip** and **measurements.zip** into the same empty directory. The files `verify.py`, `per_image.csv` and the folders `extended/` and `supplement/` should sit side by side. Run these commands there with Python 3.12. They need only the standard library and work offline.

```sh
python verify.py
python supplement/pack_extended.py --data extended --out extended.js
```

The first command checks 500 region and step records against the extended predictions, recomputes counts and means from individual images and scenes, checks gradient groups and verifies timing medians. The second rebuilds the browser file published as `assets/extended.js`. It reads `changes.csv`, `extended/extended_results.json` and `extended/middlebury_results.json`.

| Sample | EPE lower at step 4 than 2 | EPE higher at step 12 than 4 |
| --- | ---: | ---: |
| GrabCut, all 50 | 24/50 | 48/50 |
| GrabCut, excluding Moon | 23/49 | 48/49 |
| Middlebury | 7/8 | 6/8 |

Each image has equal weight. The threshold comparison uses the Sobel gradient magnitude of frame A inside the 488 × 320 overlap. It includes ties at Q25 and Q75. Both thresholds are zero for Moon, so its two gradient-group errors are empty in `extended/diagnostics_50.csv` and null in the JSON. Moon remains in the 50-image results. `timings.csv` and `extended/extended_timings.csv` are separate runs on six images with five repeats each.

## Repeat inference with CUDA

This path requires an NVIDIA GPU, a compatible driver, Git and third-party files acquired separately. The reference environment used Python 3.12.7, an RTX 3050 Laptop GPU, PyTorch 2.6.0 with CUDA 11.8 and FP32. Use a fresh Python environment. Run the following in the extracted scripts directory.

```sh
python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu118
python -m pip install -r requirements.txt
git clone https://github.com/princeton-vl/SEA-RAFT.git repos/sea
git -C repos/sea checkout 9137517ba24e628442aec097d3afe71d03503b75
```

Create the input directories below. Keep each dataset archive zipped and save the weights under the indicated name. Check the source terms before use. The SHA-256 digests in `manifest.txt` identify the exact inputs.

| File to provide | Source |
| --- | --- |
| `weights/spring-S.safetensors` | [Spring-S model.safetensors](https://huggingface.co/MemorySlices/Tartan-C-T-TSKH-spring540x960-S/tree/main) |
| `inputs/GrabCut.zip` | [GrabCut archive](https://drive.google.com/uc?export=download&id=1qKorUonIQcn3Z_IB6-en1K5q1K4T6pVK) from [SimpleClick datasets](https://github.com/uncbiag/SimpleClick#datasets), with data_GT and boundary_GT |
| `inputs/middlebury/other-color-twoframes.zip` | [Middlebury flow data](https://vision.middlebury.edu/flow/data/), Other datasets, two color frames |
| `inputs/middlebury/other-gt-flow.zip` | [Middlebury flow data](https://vision.middlebury.edu/flow/data/), Other datasets, ground-truth flow |

The dog pair is in [the upstream custom directory](https://github.com/princeton-vl/SEA-RAFT/tree/9137517ba24e628442aec097d3afe71d03503b75/custom). The moving bear uses the GrabCut teddy mask. The downloads contain no weights or third-party input archives. The upstream code license is in `SEA-RAFT-LICENSE.txt` in the scripts download.

```sh
python reproduce.py
python verify.py --run
```

The runner checks the four digests and upstream files, creates `results/` and executes these steps. Rerunning replaces generated files under `results/` and `supplement/`. The published tables at the extraction root stay separate. Timing depends on hardware and load.

1. `check_motion.py` writes `results/check.json` for the six reference pairs.
2. `supplement/run.py` compares inference paths, times the original images and saves raw 0–4 predictions for all 50 images under `supplement/data/raw/`.
3. `supplement/analyze.py`, `supplement/review.py` and `supplement/charts.py` generate the CSV tables and figures.
4. `sea_test.py` runs the dog and moving-bear examples and reference benchmarks. `export_tables.py` converts `results/sea.json` and `results/check.json` to `sea.csv`, `check.csv` and `benchmark.csv` in that directory.
5. `supplement/extended_study.py` checks the first five predictions against the saved raw arrays, extends to step 12 and writes `extended_results.json`, `diagnostics_50.csv` and `extended_timings.csv` to `supplement/data/extended/`.
6. `supplement/middlebury_eval.py` writes `middlebury_results.json` there for eight native-resolution scenes. The three hidden-texture, four synthetic and one stereo pairs come from Baker et al., *A Database and Evaluation Methodology for Optical Flow*, IJCV 2011.
7. `supplement/pack_extended.py` produces `supplement/data/extended/extended.js`.

To rebuild the project assets from your own run, use `pilot/` as the extracted scripts directory alongside the `SEA-RAFT-Page/` checkout. From the checkout, `python tools/prepare.py` overwrites the page's measurement assets and both downloads. The script archive comes from `tools/experiments/`. Review the accompanying page text and video before using another run's results.
