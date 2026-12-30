# Scenario tests

Model `convnext-20261229-185831` through the deployed `Predictor`, original files. Every photo is in `field_tests.csv`.
*Top class right* ignores the reliability state; it is shown only where the photo has a supported true label.

| scenario                          | variant                            |   photos | expected      | reliable   | uncertain   | refused: not sugarcane   | refused: unusable   | top class right   | reliable answers right   |
|:----------------------------------|:-----------------------------------|---------:|:--------------|:-----------|:------------|:-------------------------|:--------------------|:------------------|:-------------------------|
| A training sources                | held-out photos                    |       60 | correct class | 98%        | 2%          | 0%                       | 0%                  | 100%              | 100%                     |
| B independent sources             | as taken                           |       60 | correct class | 72%        | 28%         | 0%                       | 0%                  | 87%               | 91%                      |
| C lighting                        | darker x0.6                        |      120 | correct class | 90%        | 9%          | 1%                       | 0%                  | 93%               | 94%                      |
| C lighting                        | brighter x1.3                      |      120 | correct class | 87%        | 13%         | 0%                       | 0%                  | 91%               | 94%                      |
| C lighting                        | warm light                         |      120 | correct class | 87%        | 13%         | 0%                       | 0%                  | 92%               | 94%                      |
| C lighting                        | cool light                         |      120 | correct class | 83%        | 17%         | 0%                       | 0%                  | 92%               | 95%                      |
| D background and framing          | source kolase_2025                 |       60 | correct class | 62%        | 38%         | 0%                       | 0%                  | 67%               | 73%                      |
| D background and framing          | source shikalgar_2024              |       60 | correct class | 83%        | 17%         | 0%                       | 0%                  | 87%               | 90%                      |
| D background and framing          | centre 60 % only                   |      120 | correct class | 81%        | 11%         | 0%                       | 8%                  | 94%               | 95%                      |
| D background and framing          | centre 35 % only                   |      120 | correct class | 0%         | 0%          | 0%                       | 100%                | –                 | –                        |
| E camera angle                    | rotated 30°                        |      120 | correct class | 83%        | 15%         | 2%                       | 0%                  | 89%               | 94%                      |
| E camera angle                    | rotated 90°                        |      120 | correct class | 81%        | 18%         | 1%                       | 0%                  | 91%               | 95%                      |
| E camera angle                    | tilted                             |      120 | correct class | 81%        | 15%         | 4%                       | 0%                  | 90%               | 91%                      |
| F healthy leaves                  | independent sources                |       60 | correct class | 57%        | 43%         | 0%                       | 0%                  | 78%               | 94%                      |
| G supported diseases              | independent sources                |       60 | correct class | 80%        | 20%         | 0%                       | 0%                  | 77%               | 81%                      |
| H other plants                    | crops and flowers never trained on |       60 | not sugarcane | 5%         | 28%         | 67%                      | 0%                  | –                 | –                        |
| I people                          | Open Images                        |       60 | not sugarcane | 0%         | 0%          | 97%                      | 3%                  | –                 | –                        |
| J corrupted files                 | cut after 300 bytes                |       10 | not usable    | 0%         | 0%          | 0%                       | 100%                | –                 | –                        |
| J corrupted files                 | not an image                       |        1 | not usable    | 0%         | 0%          | 0%                       | 100%                | –                 | –                        |
| K unfamiliar sugarcane conditions | not in the class list              |       60 | uncertain     | 28%        | 58%         | 0%                       | 13%                 | –                 | –                        |
| L low quality                     | short side 224 px                  |      120 | correct class | 86%        | 13%         | 1%                       | 0%                  | 93%               | 95%                      |
| L low quality                     | JPEG quality 10                    |      120 | correct class | 81%        | 17%         | 2%                       | 0%                  | 91%               | 94%                      |
| L low quality                     | strong blur                        |       60 | not usable    | 0%         | 0%          | 0%                       | 100%                | –                 | –                        |
