# Final Package: Recall-Oriented Inference Protocol

## 1. Document Scope

This directory provides a directly reproducible `recall-first` inference scheme. Its goal is to reproduce the experimental results on `Golden_Test_Patches`, with complete scripts, weights, and result records.

This scheme covers only the **recognition stage (inference + fusion)** and does not include training.

## 2. Fixed Experimental Constraints

To stay aligned with the existing experiments, this scheme follows these fixed conditions:

- Do not modify the content of the base training data.
- Do not modify the images or labels of `Golden_Test_Patches`.
- Use the established set of 8 models for fusion.
- Evaluate with micro-level `Precision / Recall / F1`.

## 3. Directory Specification

The `final` directory is structured as follows:

- `scripts/evaluate_sahi_kfold_vote_fusion.py`: main evaluation script (SAHI inference + multi-model fusion + evaluation).
- `scripts/run_recall_first.ps1`: one-command reproduction script (recall-first parameters already fixed).
- `weights/.../best.pt`: the 8 model weights used by the recall-first scheme.
- `reports/overall_micro_metrics.txt`: overall micro metrics and key configuration.
- `reports/micro_summary.csv`: overall micro metrics in tabular form.
- `reports/metrics_summary.csv`: class-wise metrics.

## 4. Model Ensemble Composition

The scheme uses 8 models:

1. `weights/y11_v08_kfold_full_results/y11_v08_kfold_fold1/weights/best.pt`
2. `weights/y11_v08_kfold_full_results/y11_v08_kfold_fold2/weights/best.pt`
3. `weights/y11_v08_kfold_full_results/y11_v08_kfold_fold3/weights/best.pt`
4. `weights/y11_v08_kfold_full_results/y11_v08_kfold_fold4/weights/best.pt`
5. `weights/y11_v08_kfold_full_results/y11_v08_kfold_fold5/weights/best.pt`
6. `weights/y11_v08_ultimate_2_1_results/y11_v08_ultimate_2_1/weights/best.pt`
7. `weights/y11_v08_ultimate_23_results/y11_v08_ultimate_23/weights/best.pt`
8. `weights/y11_v10_results/y11_v10_reasonable_aug/weights/best.pt`

## 5. Inference and Fusion Protocol

The evaluation script runs as follows:

1. Run SAHI sliced inference for each model and collect candidate boxes.
2. Perform per-class vote fusion.
3. Run final NMS on the fused result.
4. Match against the Golden labels and count TP / FP / FN.
5. Write the micro and class-wise metric files.

Default inference parameters (built into the script):

- `confidence-threshold=0.10`
- `slice-size=1024`
- `overlap-ratio=0.2`
- `postprocess-type=NMS`
- `postprocess-match-metric=IOU`
- `postprocess-match-threshold=0.7`
- `iou-match-threshold=0.5`

## 6. Recall-Oriented Hyperparameters

On top of the settings above, the recall-first scheme fixes these fusion parameters:

- `vote_iou_threshold=0.6`
- `min_votes=2`
- `single_keep_score=0.1`
- `final_nms_iou=0.55`

Rationale:

- A higher `vote_iou_threshold` keeps clustering of same-class boxes consistent.
- `min_votes=2` suppresses occasional single-model noise.
- `single_keep_score=0.1` allows high-scoring single boxes to survive, trading precision for higher recall.
- `final_nms_iou=0.55` balances duplicate suppression against missed detections.

## 7. Reproducibility Procedure

### 7.1 Environment

- Python environment: `F:\anaconda\envs\pytorch\python.exe`
- Project root: `F:\AIcharacter\YOLO11`

### 7.2 One-command Reproduction

Run in PowerShell:

```powershell
cd F:\AIcharacter\YOLO11\final\scripts
.\run_recall_first.ps1
```

Script output directory:

- `F:\AIcharacter\YOLO11\Golden_Test_Patches\sahi_results_vote_8models_recall_first_from_final`

### 7.3 Custom Runtime Arguments

The default Python executable and project path can be overridden:

```powershell
.\run_recall_first.ps1 -PythonExe "F:\anaconda\envs\pytorch\python.exe" -ProjectRoot "F:\AIcharacter\YOLO11"
```

## 8. Evaluation Metrics Definition

Micro-level definitions are used:

- `Precision = TP / (TP + FP)`
- `Recall = TP / (TP + FN)`
- `F1 = 2 * Precision * Recall / (Precision + Recall)`

where TP, FP, and FN are aggregates over all classes.

## 9. Recorded Baseline Result (Recall-first)

Current archived result (see `reports/overall_micro_metrics.txt`):

- `TP=4392, FP=3255, FN=1023`
- `Precision=0.5743`
- `Recall=0.8111`
- `F1=0.6725`

This configuration targets "recall first", i.e. prioritizing `Recall` and accepting some drop in `Precision`.

## 10. Integrity and Change Control

Replacing any of the following counts as a new experimental version and requires re-recording the results:

- any `best.pt` under `weights`
- `scripts/evaluate_sahi_kfold_vote_fusion.py`
- the fusion parameters in `run_recall_first.ps1`
- the contents of the Golden data directory

At a minimum, update after each change:

- `reports/overall_micro_metrics.txt`
- `reports/micro_summary.csv`
- the version notes (the results section of this README)
