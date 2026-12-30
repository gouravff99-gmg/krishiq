# Dataset licences

As stated by each publisher; details, links and checksums: `dataset/metadata/dataset_sources.csv` and `ml/configs/datasets.yaml`. This is not legal advice.

| Source | Licence | Used for | What it asks |
|---|---|---|---|
| Thite et al. 2024 (10.17632/355y629ynj.1) | CC BY 4.0 | training, internal test | credit |
| Daphal & Koli 2022 (10.17632/9424skmnrk.1) | CC BY 4.0 | training, internal test | credit |
| Mangrule & Afreen 2023 (10.7910/DVN/QN1THC) | CC0 | training, internal test | nothing |
| SugarcaneLD-BD, Arman et al. 2023 (Kaggle) | **CC BY-SA 4.0** | training, internal test | credit, **share adaptations alike** |
| Shikalgar et al. 2024 (10.17632/7fbnxcbnhp.2) | CC BY 4.0 | thresholds, external test, 157 dried leaves for training | credit |
| Jadhav & Kolase 2025 (10.17632/69s3nh72rr.1) | CC BY 4.0 | external test only | credit |
| AgML rice, maize, sorghum, millet | CC BY 4.0 | "not sugarcane" training and test | credit |
| Open Images sample | CC BY 2.0 | "not sugarcane" training | credit |
| Oxford Flowers 102, Describable Textures | research use | "not sugarcane" **test only** | no commercial use of the photos |

* The app credits the sources under *Settings → About and privacy*. No dataset photo is packed into the app.
* **Open point for a commercial release:** whether a trained model counts as an "adaptation" under CC BY-SA is not settled. To avoid the question,
  retrain without SugarcaneLD-BD (638 photos) and measure again.
* Copies of dataset photos for device tests (`android-app/app/src/androidTest/assets/`) are not in Git and only end up in the test APK.

## Rejected
A Kaggle set of 8,056 photos (non-commercial, collected from videos and websites), a preprocessed Zenodo derivative, and re-uploads of the sources above.
