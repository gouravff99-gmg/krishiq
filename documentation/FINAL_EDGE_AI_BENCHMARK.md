# On-device benchmark

**No physical phone has been measured.** The app ships bundle v1.2.0 since version 2.0.0. **Speed and memory below were measured with v1.1.0** and have to be repeated; v1.2.0 needs about 1.3 times the computation.

| | |
|---|---|
| Model file (weights in 16 bits, computed in 32) | 55.9 MB; target of 30 MB missed |
| Release APK | 122 MB |
| Resize and model, median, Android 17 emulator | 89–345 ms in three runs |
| Memory with the model loaded, emulator | 237–265 MB |
| Same answer as Python (v1.2.0) | 60 of 60 photos |
| 8-bit version | rejected: not smaller, one condition lost more than 0.01 F1 |
| 16-bit computation | rejected: ten times slower on a CPU |
| Pruning, GPU or NPU acceleration | not tried |
| Localisation time | none, there is no localisation model |
| Battery | not measured |

Details: [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md), [MODEL_BENCHMARK_REPORT.md](MODEL_BENCHMARK_REPORT.md).

**Open risk:** the phone APK (ARM) crashes at start under the emulator's ARM translation, and so does an unshrunk build. That points to the emulator, but only a real phone can settle it ([TEST_REPORT.md](TEST_REPORT.md#release-build)).

## Previous and shipped model
| | Previous (v1.1.0) | Shipped (v1.2.0) |
|---|---|---|
| Outside farms | 82.4 % | 82.5 % |
| Never-seen healthy leaves (Pakistan) | 67.5 % | **81.3 %** |
| Sugarcane refused on hard simulated screens | 12.8 % | **3.2 %** |
| Confident answers on outside farms | **79.2 %** | 72.5 % |
| Millet / maize called a sugarcane condition with confidence | **3.0 / 0.7 %** | 6.0 / 4.5 % |
| Computation | **1×** | about 1.3× |

The shipped model raises fewer false alarms on healthy leaves but **accepts more look-alike crops**. It is one training run. The export gives the same answers as PyTorch ([edge_report.md](../reports/deployment/edge_report.md)).
