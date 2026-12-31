# Where the photos come from, and what we may do with them

Register: `dataset/metadata/provenance_register.csv` (owner, place, licence, where it was read, rights to change, train, sell and pass on). Origin of every single photo: `dataset/metadata/inventory_manifest_v7.csv`.
This is not legal advice. Before a paid product, a lawyer should look at it.

**The shipped model trains on cleared sources only. Experiments B and C do not: neither may be released as it is.** The check:
```
python -m ml.evaluation.release_gate v7/b
```

| Training set | Not settled |
|---|---|
| A, shipped | nothing |
| B | Bandal 4,374 photos (28 %), maize spots 686 (4 %) |
| C | Bandal 4,374 photos (26 %), maize spots 686 (4 %) |

**This matters for red rot:** 1,167 of its 1,900 training photos in B and C come from Bandal. If the uploader does not answer, the extra red rot photos are lost.

## Quarantined: kept on disk, may be studied, must not be in a released model
| Source | Owner | Licence stated | Open question |
|---|---|---|---|
| `bandal_2024` | Sid Bandal (uploader); photographer not stated | MIT, stated by the uploader | The page has no description. Who took the photos, where, and may the uploader license them? MIT is a software licence. Ask the uploader. |
| `neg_maize_spots` | Yasir Ahmad (compiler) | MIT, stated by the compiler | The compiler names PlantVillage and the Seasonal Corn Leaf Disease Dataset (10.17632/vy629dngm8, CC BY 4.0). A compiler cannot relicense them. Take the photos from the originals and check PlantVillage's terms. |
| `spbdd_2026` | Shukichi (GitHub) | none stated | Ask the authors for permission. Not used in A, B or C. |

## Cleared
| Source | Owner | Licence | Remark |
|---|---|---|---|
| `thite_dib2024` | Thite S., Suryawanshi Y., Patil K., Chumchu P. | CC BY 4.0 | – |
| `daphal_koli_2022` | Daphal S., Koli S. | CC BY 4.0 | – |
| `shikalgar_2024` | Shikalgar A. et al. | CC BY 4.0 | – |
| `kolase_2025` | Jadhav D., Kolase K. | CC BY 4.0 | – |
| `mangrule_2023` | Mangrule R., Afreen K. R. | CC0 1.0 | – |
| `sugarcaneld_bd` | Shifat E Arman et al. | CC BY 4.0 (Mendeley Data); CC BY-SA 4.0 (Kaggle) | Our files came from Kaggle. The same authors publish the same 638 photos under CC BY 4.0. Download that copy and compare before a release. |
| `mandya_leaf_stalk_2026` | K K., T D S. | CC BY 4.0 | – |
| `mandya_vcfarm_2026` | N N. K., R N., H P R. J., D M R. S. | CC BY 4.0 | – |
| `neg_maize` | Zhong C., Liu Y., Zhang Z., Zhang K. | CC BY 4.0 | – |
| `neg_sorghum` | Thite S., Patil K. | CC BY 4.0 | – |
| `neg_rice` | Antony L., Prasanth L. | CC BY 4.0 | – |
| `neg_maize_tz` | Mduma N., Laizer H., Kiriba D. | CC BY 4.0 | – |
| `neg_millet_bf` | ACRA, PLANTHEAD / EWA-BELT project | CC BY 4.0 | – |
| `neg_openimages` | Open Images V7, many photographers | CC BY 2.0, as listed by Open Images | Open Images does not guarantee the licence of each photo. |

## For measuring only, never for training
| Source | Owner | Licence | |
|---|---|---|---|
| `ood_flowers102` | Nilsback M.-E., Zisserman A. | research use | – |
| `ood_dtd` | Cimpoi M. et al. | research use | – |
| `ood_maize_cn` | Bai et al. | CC BY 4.0 | – |
| `ood_rice_bd` | see page | CC BY 4.0 | – |
| `ood_millet` | see page | CC BY 4.0 | – |
| `ood_people` | Open Images V7 | CC BY 2.0 | – |
| `alikhan_2022` | Ali Khan | unknown | – |
| `rushizzz_2024` | Rushizzz (GitHub) | none stated | – |
| `soundar_2022` | Prabhakaran Soundar | unknown | – |
| `jember_2024` | Noval Sofyan | photos belong to their authors | – |

## Rules
* A new source gets a line in the register **before** it is used. A source without a line blocks a release.
* "Free to download" is not a licence. A copy of a collection does not carry more rights than the original.
* Nothing is deleted. A quarantined source leaves the training set, not the disk.
* Photos of our own: the farmer's yes is noted per farm (`dataset/annotations/templates/intake_farm.csv`).
* The app's list of credits has to be completed: the authors of the maize and sorghum photos were found only on 31 December 2026.
