# Scenario tests

Model `convnext-20261229-125041` through the deployed `Predictor`, original files. Every photo is in `field_tests.csv`.
*Top class right* ignores the reliability state; it is shown only where the photo has a supported true label.

| scenario                          | variant                            |   photos | expected      | reliable   | uncertain   | refused: not sugarcane   | refused: unusable   | top class right   | reliable answers right   |
|:----------------------------------|:-----------------------------------|---------:|:--------------|:-----------|:------------|:-------------------------|:--------------------|:------------------|:-------------------------|
| A training sources                | held-out photos                    |       60 | correct class | 98%        | 2%          | 0%                       | 0%                  | 100%              | 100%                     |
| B independent sources             | as taken                           |       60 | correct class | 82%        | 18%         | 0%                       | 0%                  | 83%               | 86%                      |
| C lighting                        | darker x0.6                        |      120 | correct class | 92%        | 8%          | 0%                       | 0%                  | 92%               | 93%                      |
| C lighting                        | brighter x1.3                      |      120 | correct class | 89%        | 11%         | 0%                       | 0%                  | 89%               | 92%                      |
| C lighting                        | warm light                         |      120 | correct class | 87%        | 13%         | 0%                       | 0%                  | 88%               | 92%                      |
| C lighting                        | cool light                         |      120 | correct class | 90%        | 10%         | 0%                       | 0%                  | 90%               | 94%                      |
| D background and framing          | source kolase_2025                 |       60 | correct class | 68%        | 27%         | 5%                       | 0%                  | 68%               | 68%                      |
| D background and framing          | source shikalgar_2024              |       60 | correct class | 83%        | 17%         | 0%                       | 0%                  | 88%               | 96%                      |
| D background and framing          | centre 60 % only                   |      120 | correct class | 88%        | 3%          | 0%                       | 8%                  | 93%               | 93%                      |
| D background and framing          | centre 35 % only                   |      120 | correct class | 0%         | 0%          | 0%                       | 100%                | –                 | –                        |
| E camera angle                    | rotated 30°                        |      120 | correct class | 87%        | 10%         | 3%                       | 0%                  | 89%               | 91%                      |
| E camera angle                    | rotated 90°                        |      120 | correct class | 87%        | 12%         | 1%                       | 0%                  | 90%               | 94%                      |
| E camera angle                    | tilted                             |      120 | correct class | 82%        | 11%         | 8%                       | 0%                  | 88%               | 91%                      |
| F healthy leaves                  | independent sources                |       60 | correct class | 70%        | 25%         | 5%                       | 0%                  | 82%               | 90%                      |
| G supported diseases              | independent sources                |       60 | correct class | 82%        | 18%         | 0%                       | 0%                  | 77%               | 82%                      |
| H other plants                    | crops and flowers never trained on |       60 | not sugarcane | 2%         | 30%         | 68%                      | 0%                  | –                 | –                        |
| I people                          | Open Images                        |       60 | not sugarcane | 0%         | 0%          | 97%                      | 3%                  | –                 | –                        |
| J corrupted files                 | cut after 300 bytes                |       10 | not usable    | 0%         | 0%          | 0%                       | 100%                | –                 | –                        |
| J corrupted files                 | not an image                       |        1 | not usable    | 0%         | 0%          | 0%                       | 100%                | –                 | –                        |
| K unfamiliar sugarcane conditions | not in the class list              |       60 | uncertain     | 33%        | 53%         | 0%                       | 13%                 | –                 | –                        |
| L low quality                     | short side 224 px                  |      120 | correct class | 91%        | 9%          | 0%                       | 0%                  | 92%               | 94%                      |
| L low quality                     | JPEG quality 10                    |      120 | correct class | 82%        | 17%         | 2%                       | 0%                  | 86%               | 90%                      |
| L low quality                     | strong blur                        |       60 | not usable    | 0%         | 0%          | 0%                       | 100%                | –                 | –                        |
