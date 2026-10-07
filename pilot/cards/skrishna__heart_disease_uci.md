# Card: skrishna/heart_disease_uci

Transcription of the publisher's dataset documentation. This file records what
the publisher states; auditor judgement belongs in `pilot/annotations/` and
defects in `pilot/findings/`.

| | |
|---|---|
| Dataset | `skrishna/heart_disease_uci` |
| Platform | huggingface |
| Dataset URL | https://huggingface.co/datasets/skrishna/heart_disease_uci |
| Documentation URL | https://huggingface.co/datasets/skrishna/heart_disease_uci |
| Dataset revision | `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd` |
| Documentation revision | `64423cc00bddd6c7d9a98ab3589d4ea10223e4bd` |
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
---

# Dataset Card for Dataset Name

 age: age in years
 
 sex: sex (1 = male; 0 = female)
 
 cp: chest pain type
 
        -- Value 1: typical angina
        
        -- Value 2: atypical angina
        
        -- Value 3: non-anginal pain
        
        -- Value 4: asymptomatic
 
 trestbps: resting blood pressure (in mm Hg on admission to the hospital)
 
 chol: serum cholestoral in mg/dl
 
 fbs: (fasting blood sugar > 120 mg/dl)  (1 = true; 0 = false)
 
 restecg: resting electrocardiographic results
 
        -- Value 0: normal
        
        -- Value 1: having ST-T wave abnormality (T wave inversions and/or ST elevation or depression of > 0.05 mV)
        
        -- Value 2: showing probable or definite left ventricular hypertrophy by Estes' criteria
 
 thalach: maximum heart rate achieved
 
 exang: exercise induced angina (1 = yes; 0 = no)
 
 oldpeak = ST depression induced by exercise relative to rest
 
 slope: the slope of the peak exercise ST segment
 
        -- Value 1: upsloping
        
        -- Value 2: flat
        
        -- Value 3: downsloping
 
 ca: number of major vessels (0-3) colored by flourosopy
 
 thal: 3 = normal; 6 = fixed defect; 7 = reversable defect
 
 target: diagnosis of heart disease (angiographic disease status)
 
        -- Value 0: < 50% diameter narrowing
        
        -- Value 1: > 50% diameter narrowing
        
        (in any major vessel: attributes 59 through 68 are vessels)

  
## Dataset Description

- **Homepage:** https://archive.ics.uci.edu/dataset/45/heart+disease
- **Repository:** 
- **Paper:** 
- **Leaderboard:** 
- **Point of Contact:** 

### Dataset Summary

This dataset card aims to be a base template for new datasets. It has been generated using [this raw template](https://github.com/huggingface/huggingface_hub/blob/main/src/huggingface_hub/templates/datasetcard_template.md?plain=1).

### Supported Tasks and Leaderboards

[More Information Needed]

### Languages

[More Information Needed]

## Dataset Structure

### Data Instances

[More Information Needed]

### Data Fields

[More Information Needed]

### Data Splits

[More Information Needed]

## Dataset Creation

### Curation Rationale

[More Information Needed]

### Source Data

#### Initial Data Collection and Normalization

[More Information Needed]

#### Who are the source language producers?

[More Information Needed]

### Annotations

#### Annotation process

[More Information Needed]

#### Who are the annotators?

[More Information Needed]

### Personal and Sensitive Information

[More Information Needed]

## Considerations for Using the Data

### Social Impact of Dataset

[More Information Needed]

### Discussion of Biases

[More Information Needed]

### Other Known Limitations

[More Information Needed]

## Additional Information

### Dataset Curators

[More Information Needed]

### Licensing Information

[More Information Needed]

### Citation Information

[More Information Needed]

### Contributions

[More Information Needed]
```
