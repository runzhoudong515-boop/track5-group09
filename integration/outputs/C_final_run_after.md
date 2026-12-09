## Abstract
Retrieval-augmented generation models improve language output by anchoring generation in external knowledge sources. Existing intrinsic evaluation metrics, adapted from machine translation, show weak correlation with success in downstream tasks, especially at the segment level.

Insights from evaluations of machine translation metrics, neural translation of structured data, and gloss-based sign language translation reveal existing gaps in current approaches. A framework is proposed to enhance the identification and mitigation of hallucination within retrieval-augmented generation systems.

## Introduction
Retrieval-augmented generation (RAG) integrates the retrieval of pertinent documents with generative language models to enhance factual correctness. Such systems frequently generate hallucinatory content that lacks support from the retrieved evidence, which can mislead users and negatively impact subsequent applications. 

Robust evaluation strategies are necessary to identify and mitigate hallucinations. Traditional intrinsic metrics, often used in disciplines like machine translation, show a limited capacity to assess sentence quality or utility at the task level [P1]. This limitation calls for extrinsic, task-focused evaluation methods that align with real-world use cases. 

Research in neural machine translation focusing on precise data formats [P2] and gloss-based sign language translation [P3] emphasizes the importance of task relevance and appropriate dataset selection for meaningful assessment. Evaluation frameworks tailored to address hallucinations within RAG systems are needed.

## Related Work
In machine translation, metric evaluations reveal weak correlations between intrinsic scores and downstream task outcomes, especially at the segment level. Metrics like chrF, COMET, and BERTScore show minimal extrinsic correlation [P1]. 

Traditional evaluation methods often fall short, particularly for complex generation tasks that demand strict factual accuracy. The intricacies of neural translation in precision-oriented fields, such as mathematical formula translation, highlight ongoing challenges in maintaining semantic integrity through conventional sequence-to-sequence techniques [P2]. 

Research on translating sign language using glosses emphasizes the need to recognize dataset constraints and establish realistic baselines to improve the credibility of the evaluation process [P3]. Detecting hallucinations in retrieval-augmented generation (RAG) necessitates evaluations that are closely tied to the success of downstream tasks, along with comprehensive comparisons against rigorously defined baselines.

## Methodology
We propose to design an extrinsic evaluation framework for hallucination in RAG that measures the effect of generated outputs on downstream tasks dependent on factual correctness, such as question answering or knowledge-grounded dialogue. The framework will use human-annotated data with ground-truth retrievals, and model outputs will be evaluated based on task success and factual consistency with retrieved documents. We will analyze correlations between intrinsic metric scores and extrinsic task performance to assess metric reliability. The methodology involves adapting machine translation metric evaluation techniques [P1] and incorporating recommendations on dataset realism and evaluation transparency from gloss translation research [P3]. Baseline comparisons will include prevalent intrinsic metrics and naive generation methods to establish evaluation sensitivity and robustness.

## Experiments
The datasets for the experiments will focus on retrieval-augmented generation tasks, specifically within open-domain question answering benchmarks that include human-verified supporting documents. Baseline comparisons will consist of generation conducted without retrieval grounding and those using standard intrinsic metric-guided evaluations, such as BERTScore and COMET [P1].

The investigation will evaluate metrics based on their correlation with success rates in downstream tasks and human assessments of hallucination presence. Statistical analyses will quantify the reliability and interpretability of the scoring systems. The framework will also assess its ability to identify hallucinations and predict downstream utility, showcasing advantages over traditional intrinsic metrics.

## Conclusion
This research addresses a notable evaluation gap by introducing a task-aligned, extrinsic framework for detecting and measuring hallucination in retrieval-augmented generation models. It draws on findings related to machine translation metric analysis [P1] and the issues faced in structured and gloss-based translation spaces [P2][P3].

The proposed methodology aims to deliver assessments that are interpretable and actionable, directly linked to actual task performance. By emphasizing interpretability and practical applicability, this approach promotes the development of more reliable and accurate RAG systems.