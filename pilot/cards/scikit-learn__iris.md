# Card: scikit-learn/iris

Transcription of the publisher's dataset documentation. This file records what
the publisher states; auditor judgement belongs in `pilot/annotations/` and
defects in `pilot/findings/`.

| | |
|---|---|
| Dataset | `scikit-learn/iris` |
| Platform | huggingface |
| Dataset URL | https://huggingface.co/datasets/scikit-learn/iris |
| Documentation URL | https://huggingface.co/datasets/scikit-learn/iris |
| Dataset revision | `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d` |
| Documentation revision | `0bda0ce801be0fa2f464ff845a9d5ceae99aad7d` |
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
## Iris Species Dataset

The Iris dataset was used in R.A. Fisher's classic 1936 paper, The Use of Multiple Measurements in Taxonomic Problems, and can also be found on the UCI Machine Learning Repository.

It includes three iris species with 50 samples each as well as some properties about each flower. One flower species is linearly separable from the other two, but the other two are not linearly separable from each other.
The dataset is taken from [UCI Machine Learning Repository's Kaggle](https://www.kaggle.com/datasets/uciml/iris).
The following description is taken from UCI Machine Learning Repository. 
This is perhaps the best known database to be found in the pattern recognition literature. Fisher's paper is a classic in the field and is referenced frequently to this day. (See Duda & Hart, for example.) The data set contains 3 classes of 50 instances each, where each class refers to a type of iris plant. One class is linearly separable from the other 2; the latter are NOT linearly separable from each other.

Predicted attribute: class of iris plant.

This is an exceedingly simple domain.

This data differs from the data presented in Fishers article (identified by Steve Chadwick, spchadwick '@' espeedaz.net ). The 35th sample should be: 4.9,3.1,1.5,0.2,"Iris-setosa" where the error is in the fourth feature. The 38th sample: 4.9,3.6,1.4,0.1,"Iris-setosa" where the errors are in the second and third features.


Features in this dataset are the following:

- sepal length in cm 
- sepal width in cm
- petal length in cm
- petal width in cm
- class:
  - Iris Setosa
  - Iris Versicolour
  - Iris Virginica
```
