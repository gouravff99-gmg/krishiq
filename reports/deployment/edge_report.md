# Edge export report

Model `convnext-20261229-185831` · shipped as **fp16** in `models/edge/v1.2.0` · 1202 internal test images.
Accepted = same final answer (status and class) as PyTorch on ≥ 99 % of images and no class loses more than 0.01 F1.

| variant   |   size_mb |   same_final_answer |   max_prob_diff |   max_sugarcane_diff |   accuracy |   macro_f1 |   worst_class_f1_drop |   desktop_ms | accepted   |
|:----------|----------:|--------------------:|----------------:|---------------------:|-----------:|-----------:|----------------------:|-------------:|:-----------|
| fp32      |  111.4844 |              1.0000 |          0.0000 |               0.0000 |     0.9809 |     0.9788 |                0.0000 |      57.7147 | ACCEPTED   |
| fp16      |   55.8723 |              1.0000 |          0.0011 |               0.0001 |     0.9817 |     0.9803 |                0.0000 |      52.6910 | ACCEPTED   |
| int8      |  106.0331 |              0.9884 |          0.2799 |               0.0154 |     0.9809 |     0.9786 |                0.0059 |      60.8926 | REJECTED   |

`desktop_ms` is this computer's CPU, batch 1. It does not predict phone speed.
