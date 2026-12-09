# Can Number and Entity Checks Flag Machine Translation Errors That Break Question Answering?

**Research question** — Can a question-aware number and entity check catch additional errors in a German-to-English translate-then-answer pipeline at a fixed human-review budget?

**Research gap** — Prior work motivates evaluating translation through downstream outcomes and demonstrates that questions can expose critical translation errors. In our setting, the open question is whether a targeted check adds value over a general quality score for downstream QA on ordinary translation outputs.

**Proposed contribution** — A controlled comparison of general translation quality scores, targeted evidence checks, and their combination on the same QA predictions.

## Abstract

A fluent machine translation can change a date or a person's name that a downstream question depends on. We propose checking the numerical and named-entity information in the evidence used by a German-to-English translate-then-answer system. The study would compare the check against a general translation quality score and measure how many wrong answers each method catches when the same share of predictions is sent for review.

## Introduction

A question-answering system can return an answer consistent with the translated passage and still be wrong about the original. For example, if a translation changes 1986 to 1968, an English QA model can correctly extract the wrong date. Moghe et al. [P1] found little correlation between the translation metrics they evaluated and downstream outcomes at the segment level in their experiments. Their result motivates asking which features help identify translation errors that affect the question being answered.

## Related Work

Moghe et al. [P1] use downstream multilingual tasks, including QA, to study how useful machine translation is at the segment level. AskQE [R1] generates and answers questions to identify critical translation errors. CometKiwi [R2] estimates translation quality without a reference translation. Our proposal assesses number and entity checks on questions supplied by a downstream user or benchmark. It compares their value for prioritizing review when the review budget is fixed.

## Methodology

Translate each German passage and question into English and run a fixed English extractive QA model. Locate the sentence containing the predicted answer in the English passage. Use sentence alignment to identify the corresponding German sentence. Normalize dates and other quantities to a common format and account for common aliases before comparing names. Use the predicted answer type to weight mismatches in the aligned sentences. Rank uncertain alignments for review and record their contribution separately.

Compare three rankings on the same QA predictions. The first uses the CometKiwi score for the question and the aligned sentence pair. The second uses the targeted mismatches. The third combines the two signals with weights set on the development split. Gold answers are reserved for outcome labels and are never used to score individual test predictions.

## Experiments

*Status: planned.*

Use the parallel German and English XQuAD examples [R3]. Split the data by passage so questions based on the same passage stay together. Run the fixed QA model on the English benchmark text as a diagnostic to estimate errors that already occur without translating the input. On the held-out split, compare how many incorrect answers each ranking catches at the same review budget, such as reviewing 10% of predictions. Score answer correctness using normalized exact match and report token F1 as a secondary measure.

Report ordinary machine translations separately from pairs with controlled changes to a number or name in an answer-bearing sentence. For the controlled pairs, also report how often the change flips a previously correct prediction. Inspect false alarms caused by different spellings and aliases, and missed errors caused by omissions or failed alignment. The targeted check is useful if it catches more wrong answers on ordinary translations at the same review budget.

## Conclusion

This proposal tests whether a lightweight check drawn from the QA model's evidence can help prioritize human review. The controlled test isolates numerical and entity errors, while the ordinary translation test determines how often the check helps on actual system outputs. No experiments have been run for this proposal.

## References

- [P1] Nikita Moghe, Tom Sherborne, Mark Steedman, and Alexandra Birch. 2023. Extrinsic Evaluation of Machine Translation Metrics. ACL. https://aclanthology.org/2023.acl-long.730/
- [R1] Dayeon Ki, Kevin Duh, and Marine Carpuat. 2025. AskQE: Question Answering as Automatic Evaluation for Machine Translation. Findings of ACL. https://aclanthology.org/2025.findings-acl.899/
- [R2] Ricardo Rei et al. 2022. CometKiwi: IST-Unbabel 2022 Submission for the Quality Estimation Shared Task. WMT. https://aclanthology.org/2022.wmt-1.60/
- [R3] Mikel Artetxe, Sebastian Ruder, and Dani Yogatama. 2020. On the Cross-lingual Transferability of Monolingual Representations. ACL. https://aclanthology.org/2020.acl-main.421/
