# Chat assistant: understanding

44068 training phrases, 237 separate test questions.

| Language | Questions | Intent and disease both right |
|---|---|---|
| en | 25 | 22 |
| kn | 22 | 21 |
| hi | 22 | 21 |
| rom | 12 | 12 |
| farmers | 86 | 84 |
| farmers_final | 70 | 62 |

## Wrong

* `en` is there any cure for mosaic virus — wanted act/mosaic, got cause/mosaic (0.74, 1.0)
* `en` white bands appeared after a cold night — wanted what/banded_chlorosis, got act/banded_chlorosis (0.65, 1.0)
* `en` how much urea should i give to sugarcane — wanted farming/none, got act/none (0.71, 0.99)
* `kn` ಇವತ್ತಿನ ಕ್ರಿಕೆಟ್ ಪಂದ್ಯ ಯಾರು ಗೆದ್ದರು — wanted other/none, got unsure/none (0.35, 0.52)
* `hi` आज सोने का भाव क्या है — wanted other/none, got what/none (0.5, 0.43)
* `farmers` Rad rot control information of Sugarcane.....? — wanted act/red_rot, got farming/none (0.5, 0.5)
* `farmers` Information about the Does of fertilizer in sugarcane...? — wanted farming/none, got insects/none (0.62, 0.99)
* `farmers_final` Pokaboing disease problem in sugarcane crop....? — wanted what|act/pokkah_boeng, got act/none (0.99, 0.94)
* `farmers_final` Plant protection measure fungus control in Sugarcane crops ...? — wanted act|dose/none, got insects/none (0.94, 0.99)
* `farmers_final` Information about Rotting control in Sugarcane crop...? — wanted act/none|red_rot|sett_rot, got insects/none (0.83, 0.91)
* `farmers_final` Sugarcane plant is drying up completely? — wanted what|act|cause/dried_leaf, got what/none (0.91, 0.88)
* `farmers_final` Disease Attack - Blight? — wanted what|act/none, got other/none (0.98, 0.99)
* `farmers_final` Can di ammonium phosphate be used in ratoon sugarcane? — wanted farming/none, got act/none (0.44, 0.99)
* `farmers_final` FERTILIZER DOSE FOR SUGRACANE ? — wanted farming/none, got dose/none (0.93, 0.97)
* `farmers_final` Asked about cultural practices in sugarcane — wanted farming/none, got insects/none (0.76, 0.99)
