# Card: scikit-learn/adult-census-income

Transcription of the publisher's dataset documentation. This file records what
the publisher states; auditor judgement belongs in `pilot/annotations/` and
defects in `pilot/findings/`.

| | |
|---|---|
| Dataset | `scikit-learn/adult-census-income` |
| Platform | huggingface |
| Dataset URL | https://huggingface.co/datasets/scikit-learn/adult-census-income |
| Documentation URL | https://huggingface.co/datasets/scikit-learn/adult-census-income |
| Dataset revision | `fbeef6ec0e6fd88a5028b94683144000a6b380d5` |
| Documentation revision | `fbeef6ec0e6fd88a5028b94683144000a6b380d5` |
| Retrieved | 2026-10-06 |
| Registry format | csv |
| Registry licence | cc0-1.0 |
| Local copy | csv materialised as Arrow via `save_to_disk` |

## Publisher documentation (verbatim)

Reproduced byte-for-byte from `README.md` at the revision above. Encoding
artefacts in the source are preserved as-is rather than silently corrected.

```markdown
---
license: cc0-1.0
---
## Adult Census Income Dataset
The following was retrieved from [UCI machine learning repository](https://archive.ics.uci.edu/ml/datasets/adult).

This data was extracted from the 1994 Census bureau database by Ronny Kohavi and Barry Becker (Data Mining and Visualization, Silicon Graphics). A set of reasonably clean records was extracted using the following conditions: ((AAGE>16) && (AGI>100) && (AFNLWGT>1) && (HRSWK>0)). The prediction task is to determine whether a person makes over $50K a year.

**Description of fnlwgt (final weight)**

The weights on the Current Population Survey (CPS) files are controlled to independent estimates of the civilian noninstitutional population of the US. These are prepared monthly for us by Population Division here at the Census Bureau. We use 3 sets of controls. These are:

- A single cell estimate of the population 16+ for each state.
- Controls for Hispanic Origin by age and sex.
- Controls by Race, age and sex.

We use all three sets of controls in our weighting program and "rake" through them 6 times so that by the end we come back to all the controls we used. The term estimate refers to population totals derived from CPS by creating "weighted tallies" of any specified socio-economic characteristics of the population. People with similar demographic characteristics should have similar weights. There is one important caveat to remember about this statement. That is that since the CPS sample is actually a collection of 51 state samples, each with its own probability of selection, the statement only applies within state.
```
