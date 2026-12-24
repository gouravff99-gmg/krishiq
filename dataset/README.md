# KRISHIK dataset

```
raw/<source>/archives/     original downloads exactly as published (never modified)
raw/<source>/extracted/    archive contents (never modified)
raw/<source>/SOURCE.json   provenance: DOI, licence, files, sha256, download status
processed/{train,validation,test}/<class>/   resized copies (long side 512, JPEG q95)
processed/splits.csv       one row per image: path, label, split, source, original_label, dup_group, raw_path
processed/classes.json     supported classes (training order)
processed/VERSION          date + content hash of the split assignment
external_test/<class>/     independent-source images (never used for training or selection)
external_test/ood_probes/  non-sugarcane probe images (rejection measurement only)
metadata/                  dataset_sources.csv, class_mapping.json, inventory.csv, split_log.json
annotations/               reserved for expert re-annotation (none yet)
```

* Sources and licences: `metadata/dataset_sources.csv`; research log:
  `../reports/dataset/dataset_collection_report.md`.
* Label decisions (map / exclude / unsupported probe) with evidence: `metadata/class_mapping.json`.
* Quality, duplicates, class balance: `../reports/dataset/`.
* None of this data is committed to Git (`.gitignore`); everything is reproducible from the scripts.
* All datasets are CC BY 4.0: cite the original authors (see `dataset_sources.csv`) in any publication.
