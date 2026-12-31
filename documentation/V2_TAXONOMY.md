# Which diseases can KRISHIQ judge from a photo?

31 December 2026. **Result: none of the seven proposed conditions is added yet.** Two should never be photo diagnoses. The other five need photos first.
This is a literature and data check, not an expert opinion. A sugarcane pathologist has to confirm it before anything is published.

## The seven proposed conditions
| Condition | Cause | What has to be in the photo | Can a photo screen for it? | Usable photos | Decision |
|---|---|---|---|---:|---|
| **Ring spot** | a leaf fungus, listed as *Leptosphaeria sacchari* in our Bangladesh source | leaf | yes: pale centre with a dark rim, easy to tell apart in the 83 photos we have | 83, one source | **first to collect** |
| **Eye spot** | *Bipolaris sacchari* | leaf, with the "runners" towards the tip [1] | yes, but easily taken for rust | 703, two sources that disagree | expert must check the labels |
| **Red stripe / top rot** | *Acidovorax avenae* subsp. *avenae*, now also named *Paracidovorax avenae* [2]; *Acidovorax sacchari* in Japan [3] | leaf; for top rot the shoot tip | probably | 0 | collect |
| **Leaf scald** | *Xanthomonas albilineans* | leaf, white pencil lines | only as a suspicion, see below | 0 | collect, with laboratory test |
| **Wilt** | *Fusarium sacchari* | **stalk cut open** | only with a cut stalk; can occur together with red rot | 0 | collect; needs plant-part check first |
| **Ratoon stunting** | *Leifsonia xyli* subsp. *xyli* | – | **no** | 0 | **not a photo condition** |
| **Root rot** | several: *Pythium*, *Fusarium*, *Pachymetra* | roots dug up | **no**, a photo cannot name the cause | 0 | **not a photo condition** |

### Why
* **Ratoon stunting:** a 2024 review speaks of a "lack of visually identifiable symptoms" [4]. Orange dots inside the nodes can be seen in some cut canes [5], but stunting has many causes. It takes a laboratory test. The app may explain the disease; it must not detect it.
* **Leaf scald:** in China the bacterium was found in only 73 % of leaves that looked like leaf scald, and in 17 % of leaves without any sign [6]. So even a perfect photo model would often be wrong about the disease itself.
* **Wilt:** the signs are purplish or brown pith and boat-shaped cavities inside the cane, often with white fungus [7]. A leaf photo shows only yellowing and drying.
* **Root rot:** different organisms cause it, and they are identified from roots or soil.

### Eye spot: tested, not ready
703 photos carry this name, from Bandal (place unknown) and from Bangladesh. They do not show the same thing. A simple classifier on neutral image features:

| Learned from | Tested on | Eye spot found |
|---|---|---:|
| both sources | other photos of the same two sources | 107 of 115 |
| Bandal | Bangladesh | 41 of 75 |
| Bangladesh | Bandal | **2 of 628**, 458 called rust |

Added now, it would score above 90 % in our own test and fail on farms.

## The 12 present conditions
| Condition | Cause | Photograph | Limit of a photo |
|---|---|---|---|
| Red rot | *Colletotrichum falcatum* (*Glomerella tucumanensis*) | cane cut open; leaf midrib | **Confirmed only in the cut cane:** red with white patches [8]. The red rot photos we looked at all show leaves. A red midrib is a warning sign, not proof |
| Smut | *Sporisorium scitamineum* | black whip at the shoot tip | the whip is a clear sign; before it appears, a photo cannot tell |
| Grassy shoot | phytoplasma | whole clump | a single pale leaf is not enough |
| Pokkah boeng | *Fusarium* species | top leaves | can turn into wilt |
| Sett rot | *Ceratocystis paradoxa* | planted sett cut open | our photos show young plants above ground, which is weak evidence |
| Mosaic | several viruses | young leaf | needs a laboratory test to name the virus |
| Yellow leaf disease | Sugarcane yellow leaf virus | leaf with midrib | lack of nutrients and grassy shoot can look alike |
| Rust | *Puccinia* species | leaf | brown and orange rust cannot be told apart reliably, so the app does not |
| Brown spot | *Cercospora longipes* | leaf | confused with rust and banded chlorosis in our label check |
| Banded chlorosis | cold injury, not an infection | leaf | |
| Dried leaf | age, drought or late disease | leaf | a state, not a disease |
| Healthy leaf | – | leaf | one healthy leaf says nothing about the field |

**Realistic goal: up to 17 conditions, not 19.** Each new one needs at least 200 plants from three farms, named by a pathologist, before a first test.

## Sources
1. [Pacific Pests and Pathogens, eye spot](https://apps.lucidcentral.org/ppp_v9/text/web_full/entities/sugarcane_eye_spot_305.htm)
2. [Genome of *Paracidovorax avenae*, 2024](https://doi.org/10.1186/s12863-024-01271-5); [red stripe in China, 2023](https://doi.org/10.3389/fpls.2023.1127928)
3. [*Acidovorax sacchari*, 2025](https://doi.org/10.1099/ijsem.0.006575)
4. [Ratoon stunting, review 2024](https://doi.org/10.1094/phyto-05-23-0181-rvw)
5. [TNAU, ratoon stunting](https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_d5.html)
6. [Leaf scald in China, 2018](https://doi.org/10.1016/j.cropro.2018.02.027)
7. [TNAU, wilt](https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_d6.html)
8. [TNAU, red rot](https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_d4.html)

Not read, because the sites could not be reached: ICAR's review of wilt and the survey reports of the Sankeshwar station (Belagavi). A search engine's summary of the 2012–14 reports says no red rot was found at the sites surveyed in northern Karnataka, and names smut, grassy shoot and yellow leaf. **If that still holds, those three matter more in Karnataka than red rot.** Ask the station.
