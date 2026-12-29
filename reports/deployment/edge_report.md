# Edge export report

Model `convnext-20261229-125041` · shipped as **fp16** in `models/edge/v1.1.0` · 1202 internal test images.
Accepted = same final answer (status and class) as PyTorch on ≥ 99 % of images and no class loses more than 0.01 F1.

| variant   |   size_mb |   same_final_answer |   max_prob_diff |   max_sugarcane_diff |   accuracy |   macro_f1 |   worst_class_f1_drop |   desktop_ms | accepted   |
|:----------|----------:|--------------------:|----------------:|---------------------:|-----------:|-----------:|----------------------:|-------------:|:-----------|
| fp32      |  111.4844 |              1.0000 |          0.0000 |               0.0000 |     0.9809 |     0.9784 |                0.0000 |      40.8464 | ACCEPTED   |
| fp16      |   55.8723 |              1.0000 |          0.0016 |               0.0002 |     0.9809 |     0.9784 |                0.0000 |      40.6312 | ACCEPTED   |
| int8      |  106.0331 |              0.9917 |          0.2263 |               0.0206 |     0.9825 |     0.9801 |                0.0105 |      40.7136 | REJECTED   |

`desktop_ms` is this computer's CPU, batch 1. It does not predict phone speed.
