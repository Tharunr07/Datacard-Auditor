# Card: affnanation/medical-insurance-charges-dataset

Transcription of the publisher's dataset documentation. This file records what
the publisher states; auditor judgement belongs in `pilot/annotations/` and
defects in `pilot/findings/`.

| | |
|---|---|
| Dataset | `affnanation/medical-insurance-charges-dataset` |
| Platform | huggingface |
| Dataset URL | https://huggingface.co/datasets/affnanation/medical-insurance-charges-dataset |
| Documentation URL | https://huggingface.co/datasets/affnanation/medical-insurance-charges-dataset |
| Dataset revision | `4e6882ba6fbd09dd816eac76fa4ca560b760c093` |
| Documentation revision | `4e6882ba6fbd09dd816eac76fa4ca560b760c093` |
| Retrieved | 2026-10-06 |
| Registry format | csv |
| Registry licence | mit |
| Local copy | csv materialised as Arrow via `save_to_disk` |

## Publisher documentation (verbatim)

Reproduced byte-for-byte from `README.md` at the revision above. Encoding
artefacts in the source are preserved as-is rather than silently corrected.

```markdown
---
license: mit
---

# Dataset: Medical Insurance Cost

This is the dataset used to train and evaluate the health insurance cost prediction model for the **RiskGuard** project.

The main code repository can be found on [GitHub](https://github.com/faamahardika/InsuranceCostPrediction/tree/main).

## Dataset Description

This dataset originates from Kaggle (Medical Cost Personal Datasets) and contains demographic and personal attributes of insurance customers. It is used to predict individual medical costs.

## Data Columns

- **age**: Age of the primary beneficiary (numeric)
- **sex**: Insurance contractor gender (`male`, `female`)
- **bmi**: Body Mass Index (numeric)
- **children**: Number of children covered by insurance (numeric)
- **smoker**: Smoking status (`yes`, `no`)
- **region**: The beneficiary's residential area in the US (`southwest`, `southeast`, `northwest`, `northeast`)
- **charges**: Individual medical costs billed by health insurance (prediction target, numeric)
```
