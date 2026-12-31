# Dataset licences

> Status of every source, open questions and the automatic check before a release: [V2_DATA_PROVENANCE.md](V2_DATA_PROVENANCE.md).

As stated by each publisher; details, links and checksums: `dataset/metadata/dataset_sources.csv` and `ml/configs/datasets.yaml`. This is not legal advice.

| Source | Licence | Used for | What it asks |
|---|---|---|---|
| Thite et al. 2024 (10.17632/355y629ynj.1) | CC BY 4.0 | training, internal test | credit |
| Daphal & Koli 2022 (10.17632/9424skmnrk.1) | CC BY 4.0 | training, internal test | credit |
| Mangrule & Afreen 2023 (10.7910/DVN/QN1THC) | CC0 | training, internal test | nothing |
| SugarcaneLD-BD, Arman et al. (Kaggle copy CC BY-SA 4.0; the authors' copy 10.17632/n8mpzb7p4k.1 **CC BY 4.0**) | CC BY 4.0 | training, internal test | credit |
| Sid Bandal 2024, Sugarcane_leaf_disease (Kaggle) | MIT, as stated by the publisher | training, internal test (from 31 December 2026) | keep the licence notice, credit |
| V.C. Farm, Mandya, Karnataka: N N. K., R N., H P R. J., D M R. S. 2026 (10.5281/zenodo.18930856) | CC BY 4.0 | "this is sugarcane" training only, no disease labels exist | credit |
| **SPBDD**, pokkah boeng, Guangxi: github.com/Shukichi/SPBDD-Sugarcane-Pokkah-Boeng-Dataset | **none stated** | one separate experimental model, at the owner's request; blind test | **permission. Credit does not replace it. The model must not be released before the authors agree** |
| Shikalgar et al. 2024 (10.17632/7fbnxcbnhp.2) | CC BY 4.0 | thresholds, external test, 157 dried leaves for training | credit |
| Jadhav & Kolase 2025 (10.17632/69s3nh72rr.1) | CC BY 4.0 | external test only | credit |
| AgML rice, maize, sorghum, millet | CC BY 4.0 | "not sugarcane" training and test | credit |
| Open Images sample | CC BY 2.0 | "not sugarcane" training | credit |
| Oxford Flowers 102, Describable Textures | research use | "not sugarcane" **test only** | no commercial use of the photos |

* The app credits the sources under *Settings → About and privacy*. No dataset photo is packed into the app.
* **Mostly settled on 31 December 2026:** the authors of SugarcaneLD-BD also publish their 638 photos under CC BY 4.0, without the share-alike condition.
  Before a commercial release, download that copy and check that the photos are the same.
* Copies of dataset photos for device tests (`android-app/app/src/androidTest/assets/`) are not in Git and only end up in the test APK.

## Rejected
A Kaggle set of 8,056 photos (non-commercial, collected from videos and websites), a preprocessed Zenodo derivative, and re-uploads of the sources above.
