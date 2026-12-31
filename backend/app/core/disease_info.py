"""Human-readable guidance per standardized class id (keys must match dataset/metadata/class_mapping.json).

Guidance is deliberately general and conservative: it describes recognised field symptoms and
widely recommended cultural practices, and always routes confirmation and any chemical treatment
decision to local agricultural experts (KVK / sugar-factory cane development staff / state agriculture
department). It is not a prescription.
"""
from __future__ import annotations

CONFIRM = "Confirm the diagnosis with your local Krishi Vigyan Kendra (KVK), sugar factory cane-development officer or agriculture department before any chemical treatment."

DISEASES: dict[str, dict] = {
    "healthy": {
        "name": "Healthy leaf",
        "view": "Leaf",
        "summary": "No disease pattern from the supported list was detected on this leaf.",
        "cause": None,
        "steps": ["Keep monitoring the field weekly, especially after rain or humid spells.",
                  "Photograph several leaves from different plants; one healthy leaf does not clear a whole field."],
        "sources": [],
    },
    "dried_leaf": {
        "name": "Dried / senescent leaf",
        "view": "Leaf",
        "summary": "The leaf appears dried. Lower leaves dry naturally as cane matures; drying can also follow water stress or late-stage disease.",
        "cause": None,
        "steps": ["Check whether drying is limited to old lower leaves (often normal) or affects young upper leaves (investigate).",
                  "Check irrigation and soil moisture.",
                  "If young leaves are drying, photograph a younger leaf showing early symptoms and analyse again."],
        "sources": [],
    },
    "mosaic": {
        "name": "Mosaic (viral)",
        "view": "Leaf",
        "summary": "Mottled pattern of light and dark green patches on the leaf blade, typical of sugarcane mosaic viruses spread by aphids and infected setts.",
        "cause": "Viruses, mainly Sugarcane mosaic virus, Sorghum mosaic virus and Sugarcane streak mosaic virus.",
        "steps": ["Prefer resistant varieties; they are the most effective control.",
                  "Use healthy, certified seed cane; do not take setts from affected clumps.",
                  "Rogue out clearly infected clumps early.",
                  "Control weed hosts and monitor aphid populations.",
                  CONFIRM],
        "sources": ["Review of sugarcane mosaic disease (2021): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8468687/", "Palm Beach County Extension (UF/IFAS SC009): https://discover.pbc.gov/coextension/agriculture/SugarCane/Diseases.aspx", "LSU AgCenter: https://www.lsuagcenter.com/portals/communications/publications/management_guides/plant_disease_guide/field-crops-sugarcane"],
    },
    "yellow_leaf": {
        "name": "Yellow leaf disease",
        "view": "Leaf (midrib)",
        "summary": "Yellowing that starts along the midrib on the underside of older leaves, associated with sugarcane yellow leaf virus spread by aphids.",
        "cause": "Sugarcane yellow leaf virus.",
        "steps": ["Use virus-free / tissue-culture seed material where available.",
                  "Avoid ratooning heavily affected fields.",
                  "Nutrient deficiency and water stress also cause yellowing - check those first.",
                  CONFIRM],
        "sources": ["Texas Plant Disease Handbook: https://plantdiseasehandbook.tamu.edu/industry-specialty/sugar-crops/sugarcane/", "TNAU Agritech Portal: https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_d1.html"],
    },
    "red_rot": {
        "name": "Red rot",
        "view": "Leaf midrib / split stalk",
        "summary": "On a leaf, reddish spots along the midrib are only a warning sign. Red rot is confirmed in the cane cut open lengthwise: red tissue with white patches across it. One of the most damaging sugarcane diseases.",
        "confirm": "This is a warning sign, not a confirmed diagnosis. KRISHIK learned red rot from photos of leaves only. Cut a suspect cane open lengthwise, and have an expert or a laboratory confirm it.",
        "cause": "The fungus Colletotrichum falcatum.",
        "steps": ["Split a suspect stalk lengthwise: red tissue with white patches and a sour smell strongly supports red rot.",
                  "Remove and destroy affected clumps; do not use them as seed.",
                  "Avoid water-logging and do not move water from affected to healthy fields.",
                  "Prefer red-rot resistant varieties recommended for your area.",
                  CONFIRM],
        "sources": ["TNAU Agritech Portal: https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_d4.html"],
    },
    "brown_rust": {
        "name": "Brown rust",
        "view": "Leaf",
        "summary": "Small elongated reddish-brown pustules mostly on the underside of leaves (Puccinia melanocephala).",
        "cause": "The fungus Puccinia melanocephala.",
        "steps": ["Check the leaf underside for powdery brown pustules that rub off on your finger.",
                  "Grow rust-resistant varieties recommended for your area.",
                  "Remove badly affected leaves; fields that recently received mill mud are more prone to rust.",
                  CONFIRM],
        "sources": ["Palm Beach County Extension (UF/IFAS): https://discover.pbc.gov/coextension/agriculture/SugarCane/Diseases.aspx", "TNAU Agritech Portal: https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_d3.html"],
    },
    "rust": {
        "name": "Rust (species not determined)",
        "view": "Leaf",
        "summary": "Rust-type pustules on the leaf. The training data does not separate brown rust from orange rust, so the species is not stated.",
        "cause": "Rust fungi of the genus Puccinia. A photo does not show which species it is.",
        "steps": ["Check the leaf underside for powdery pustules.",
                  "Ask an expert to identify the rust species; management depends on it.",
                  CONFIRM],
        "sources": ["TNAU Agritech Portal: https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_d3.html"],
    },
    "brown_spot": {
        "name": "Brown spot",
        "view": "Leaf",
        "summary": "Small oval reddish-brown spots, often with a yellow halo, scattered on the leaf blade (fungal).",
        "cause": "The fungus Cercospora longipes.",
        "steps": ["Watch the field closely in rainy, humid weather, which favours this disease.",
                  "Choose resistant varieties for the next planting.",
                  CONFIRM],
        "sources": ["American Phytopathological Society, common names: https://apsnet.org/edcenter/resources/commonnames/Pages/Sugarcane.aspx", "Sugar Research Australia field guide: https://sugarresearch.com.au/wp-content/uploads/2026/02/Diseases-of-Australian-Sugarcane-Field-Guide.pdf"],
    },
    "banded_chlorosis": {
        "name": "Banded chlorosis",
        "view": "Leaf",
        "summary": "Pale or white transverse bands across the leaf, usually linked to cold injury rather than an infection.",
        "cause": "Cold damage to young leaves while they are still rolled up. It is not an infection.",
        "steps": ["Note recent cold nights; young leaves emerging later are usually normal.",
                  "No chemical treatment is normally needed; keep the crop well nourished.",
                  CONFIRM],
        "sources": ["Texas Plant Disease Handbook: https://plantdiseasehandbook.tamu.edu/industry-specialty/sugar-crops/sugarcane/"],
    },
    "pokkah_boeng": {
        "name": "Pokkah boeng",
        "view": "Top leaves / spindle",
        "summary": "Chlorotic, wrinkled, twisted or malformed young top leaves; fungal (Fusarium spp.), favoured by humid weather.",
        "cause": "Fungi of the Fusarium group, including F. sacchari, F. proliferatum and F. verticillioides.",
        "steps": ["Inspect the spindle (top whorl) of several plants for twisting and knife-cut lesions.",
                  "Remove severely affected tops.",
                  CONFIRM],
        "sources": ["TNAU Agritech Portal: https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_pokkah_boeng.html"],
    },
    "grassy_shoot": {
        "name": "Grassy shoot",
        "view": "Whole clump",
        "summary": "Many thin, pale, grass-like tillers from one clump; a phytoplasma disease spread by infected setts and insects.",
        "cause": "A phytoplasma, a bacterium-like organism that lives inside the plant.",
        "steps": ["Photograph the whole clump, not a single leaf; this disease is recognised at clump level.",
                  "Rogue out affected clumps and never use them as seed.",
                  "Use healthy seed (e.g. heat-treated or tissue-culture).",
                  CONFIRM],
        "sources": ["Review of sugarcane diseases in India, Sugar Tech (2011): https://link.springer.com/doi/10.1007/s12355-011-0102-4", "TNAU Agritech Portal: https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_d8.html"],
    },
    "smut": {
        "name": "Smut",
        "view": "Shoot tip (whip)",
        "summary": "A long black whip-like structure emerging from the top of the stalk, full of fungal spores (Sporisorium scitamineum).",
        "cause": "The fungus Sporisorium scitamineum.",
        "steps": ["Cover the whip with a bag before cutting so spores do not spread, then destroy the clump.",
                  "Do not ratoon heavily affected fields; use healthy seed of resistant varieties.",
                  CONFIRM],
        "sources": ["TNAU Agritech Portal: https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_d2.html"],
    },
    "sett_rot": {
        "name": "Sett rot (pineapple disease)",
        "view": "Leaf / young plant",
        "summary": "Images labelled 'Sett Rot' by the source dataset's experts. The disease (Ceratocystis paradoxa) mainly rots planted setts, giving poor or patchy germination and weak young shoots.",
        "cause": "The fungus Ceratocystis paradoxa.",
        "steps": ["Check germination gaps and dig up a sett: blackened inside with a pineapple-like smell supports sett rot.",
                  "Use healthy setts, avoid planting in water-logged soil.",
                  CONFIRM],
        "sources": ["TNAU Agritech Portal: https://agritech.tnau.ac.in/crop_protection/sugarcane_diseases/sugarcane_d7.html"],
    },
}


def info(class_id: str) -> dict:
    return DISEASES[class_id]
