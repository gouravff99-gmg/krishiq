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
        "steps": ["Keep monitoring the field weekly, especially after rain or humid spells.",
                  "Photograph several leaves from different plants; one healthy leaf does not clear a whole field."],
    },
    "dried_leaf": {
        "name": "Dried / senescent leaf",
        "view": "Leaf",
        "summary": "The leaf appears dried. Lower leaves dry naturally as cane matures; drying can also follow water stress or late-stage disease.",
        "steps": ["Check whether drying is limited to old lower leaves (often normal) or affects young upper leaves (investigate).",
                  "Check irrigation and soil moisture.",
                  "If young leaves are drying, photograph a younger leaf showing early symptoms and analyse again."],
    },
    "mosaic": {
        "name": "Mosaic (viral)",
        "view": "Leaf",
        "summary": "Mottled pattern of light and dark green patches on the leaf blade, typical of sugarcane mosaic viruses spread by aphids and infected setts.",
        "steps": ["Use healthy, certified seed cane; do not take setts from affected clumps.",
                  "Rogue out clearly infected clumps early.",
                  "Control weed hosts and monitor aphid populations.",
                  CONFIRM],
    },
    "yellow_leaf": {
        "name": "Yellow leaf disease",
        "view": "Leaf (midrib)",
        "summary": "Yellowing that starts along the midrib on the underside of older leaves, associated with sugarcane yellow leaf virus spread by aphids.",
        "steps": ["Use virus-free / tissue-culture seed material where available.",
                  "Avoid ratooning heavily affected fields.",
                  "Nutrient deficiency and water stress also cause yellowing - check those first.",
                  CONFIRM],
    },
    "red_rot": {
        "name": "Red rot",
        "view": "Leaf midrib / split stalk",
        "summary": "Reddish lesions on the leaf midrib; in the stalk, reddened internal tissue with white cross-bands. Caused by the fungus Colletotrichum falcatum and one of the most damaging sugarcane diseases.",
        "steps": ["Split a suspect stalk lengthwise: red tissue with white patches and a sour smell strongly supports red rot.",
                  "Remove and destroy affected clumps; do not use them as seed.",
                  "Avoid water-logging and do not move water from affected to healthy fields.",
                  "Prefer red-rot resistant varieties recommended for your area.",
                  CONFIRM],
    },
    "brown_rust": {
        "name": "Brown rust",
        "view": "Leaf",
        "summary": "Small elongated reddish-brown pustules mostly on the underside of leaves (Puccinia melanocephala).",
        "steps": ["Check the leaf underside for powdery brown pustules that rub off on your finger.",
                  "Avoid excess nitrogen; prefer tolerant varieties.",
                  CONFIRM],
    },
    "rust": {
        "name": "Rust (species not determined)",
        "view": "Leaf",
        "summary": "Rust-type pustules on the leaf. The training data does not separate brown rust from orange rust, so the species is not stated.",
        "steps": ["Check the leaf underside for powdery pustules.",
                  "Ask an expert to identify the rust species; management depends on it.",
                  CONFIRM],
    },
    "brown_spot": {
        "name": "Brown spot",
        "view": "Leaf",
        "summary": "Small oval reddish-brown spots, often with a yellow halo, scattered on the leaf blade (fungal).",
        "steps": ["Remove heavily spotted old leaves; improve field sanitation.",
                  "Avoid nutrient stress, especially potassium deficiency.",
                  CONFIRM],
    },
    "banded_chlorosis": {
        "name": "Banded chlorosis",
        "view": "Leaf",
        "summary": "Pale or white transverse bands across the leaf, usually linked to cold injury rather than an infection.",
        "steps": ["Note recent cold nights; young leaves emerging later are usually normal.",
                  "No chemical treatment is normally needed; keep the crop well nourished.",
                  CONFIRM],
    },
    "pokkah_boeng": {
        "name": "Pokkah boeng",
        "view": "Top leaves / spindle",
        "summary": "Chlorotic, wrinkled, twisted or malformed young top leaves; fungal (Fusarium spp.), favoured by humid weather.",
        "steps": ["Inspect the spindle (top whorl) of several plants for twisting and knife-cut lesions.",
                  "Remove severely affected tops.",
                  CONFIRM],
    },
    "grassy_shoot": {
        "name": "Grassy shoot",
        "view": "Whole clump",
        "summary": "Many thin, pale, grass-like tillers from one clump; a phytoplasma disease spread by infected setts and insects.",
        "steps": ["Photograph the whole clump, not a single leaf; this disease is recognised at clump level.",
                  "Rogue out affected clumps and never use them as seed.",
                  "Use healthy seed (e.g. heat-treated or tissue-culture).",
                  CONFIRM],
    },
    "smut": {
        "name": "Smut",
        "view": "Shoot tip (whip)",
        "summary": "A long black whip-like structure emerging from the top of the stalk, full of fungal spores (Sporisorium scitamineum).",
        "steps": ["Cover the whip with a bag before cutting so spores do not spread, then destroy the clump.",
                  "Do not ratoon heavily affected fields; use healthy seed of resistant varieties.",
                  CONFIRM],
    },
    "sett_rot": {
        "name": "Sett rot (pineapple disease)",
        "view": "Leaf / young plant",
        "summary": "Images labelled 'Sett Rot' by the source dataset's experts. The disease (Ceratocystis paradoxa) mainly rots planted setts, giving poor or patchy germination and weak young shoots.",
        "steps": ["Check germination gaps and dig up a sett: blackened inside with a pineapple-like smell supports sett rot.",
                  "Use healthy setts, avoid planting in water-logged soil.",
                  CONFIRM],
    },
}


def info(class_id: str) -> dict:
    return DISEASES[class_id]
