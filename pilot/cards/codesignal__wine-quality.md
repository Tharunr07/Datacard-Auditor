# Card: codesignal/wine-quality

Transcription of the publisher's dataset documentation. This file records what
the publisher states; auditor judgement belongs in `pilot/annotations/` and
defects in `pilot/findings/`.

| | |
|---|---|
| Dataset | `codesignal/wine-quality` |
| Platform | huggingface |
| Dataset URL | https://huggingface.co/datasets/codesignal/wine-quality |
| Documentation URL | https://huggingface.co/datasets/codesignal/wine-quality |
| Dataset revision | `a90690dd91e947252ac664b495fb043ca545da23` |
| Documentation revision | `a90690dd91e947252ac664b495fb043ca545da23` |
| Retrieved | 2026-10-06 |
| Registry format | csv |
| Registry licence | cc-by-4.0 |
| Local copy | csv materialised as Arrow via `save_to_disk` |

## Publisher documentation (verbatim)

Reproduced byte-for-byte from `README.md` at the revision above. Encoding
artefacts in the source are preserved as-is rather than silently corrected.

```markdown
---
license: cc-by-4.0
language:
- en
pretty_name: Wine Quality
size_categories:
- 1K<n<10K
dataset_info:
  features:
  - name: fixed acidity
    dtype: float64
  - name: volatile acidity
    dtype: float64
  - name: citric acid
    dtype: float64
  - name: residual sugar
    dtype: float64
  - name: chlorides
    dtype: float64
  - name: free sulfur dioxide
    dtype: float64
  - name: total sulfur dioxide
    dtype: float64
  - name: density
    dtype: float64
  - name: pH
    dtype: float64
  - name: sulphates
    dtype: float64
  - name: alcohol
    dtype: float64
  - name: quality
    dtype: int64
  splits:
  - name: red
    num_bytes: 153504
    num_examples: 1599
  - name: white
    num_bytes: 470208
    num_examples: 4898
  download_size: 104151
  dataset_size: 623712
configs:
- config_name: default
  data_files:
  - split: red
    path: data/red-*
  - split: white
    path: data/white-*
---
```
