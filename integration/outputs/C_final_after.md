## Abstract

Retrieval-augmented generation models improve language output by grounding it in external knowledge. Nonetheless, hallucination poses a significant threat to trustworthiness.

Current intrinsic evaluation metrics, adapted from machine translation, show a weak correlation with success in downstream tasks at the segment level. An extrinsic evaluation methodology correlates output quality with task performance, addressing challenges related to interpretability.

Insights from assessments of machine translation metrics, neural translation with structured data, and gloss-based sign language translation reveal existing gaps. These insights contribute to an evaluation framework designed to enhance the detection and mitigation of hallucination in retrieval-augmented generation systems.

## Introduction

Retrieval-augmented generation (RAG) integrates the retrieval of pertinent documents with generative language models to enhance factual precision. These systems often produce hallucinatory content that lacks validation from retrieved evidence, which can confuse users and negatively impact subsequent applications.

Reliable evaluation strategies are necessary to identify and mitigate hallucinations. Traditional intrinsic metrics from associated domains, including machine translation, show limited capacity for assessing sentence-level quality or their utility within downstream tasks [P1]. This limitation necessitates the pursuit of extrinsic, task-oriented evaluation methodologies that align with real-world use cases.

Previous studies in neural machine translation involving precise data formats [P2] and gloss-based sign language translation [P3] emphasize the relevance of task alignment and the adequacy of datasets for productive evaluation. New evaluation frameworks specifically target the identification of hallucination within RAG.

## Related Work

Metrics employed in machine translation exhibit poor correlation between intrinsic scores and external task performance, particularly at the segment level. Metrics such as chrF, COMET, and BERTScore show minimal extrinsic correlation [P1]. 

Traditional evaluation methods often fall short for complex generation tasks that demand precise factual accuracy. The challenges inherent in neural translation, especially in fields like mathematical formula translation, reveal difficulties in maintaining semantic integrity with standard sequence-to-sequence techniques [P2]. 

Research on sign language translation using glosses emphasizes the need to recognize dataset constraints and establish realistic baselines, which impacts the credibility of evaluations [P3]. Effective hallucination detection within retrieval-augmented generation (RAG) requires extrinsic evaluations based on the success of downstream tasks and rigorous baseline comparisons.

## Methodology

An extrinsic evaluation framework for hallucination in RAG assesses how generated outputs influence downstream tasks that rely on factual accuracy, such as question answering and knowledge-grounded dialogue. This framework utilizes human-annotated data aligned with ground-truth retrievals to evaluate model outputs based on task success rates and factual consistency with the retrieved documents.

To evaluate the reliability of various metrics, the correlation between scores from intrinsic metrics and performance in extrinsic tasks will be explored. The methodology involves adapting evaluation techniques from machine translation metrics [P1] and integrating insights related to dataset realism and evaluation transparency from gloss translation studies [P3]. Baseline comparisons with commonly used intrinsic metrics and simplistic generation approaches will reveal the sensitivity and robustness of the evaluation.

## Experiments

The experiments will utilize datasets relevant to retrieval-augmented generation tasks, specifically targeting open-domain question answering benchmarks that incorporate human-verified supporting documents. Baseline evaluations will include generation methods that do not utilize retrieval grounding alongside those employing established intrinsic metric-guided assessments such as BERTScore and COMET [P1].

A comparison of these metrics will assess their correlation with success rates in downstream tasks. Additionally, the evaluation will consider human judgments regarding the occurrence of hallucinations. Statistical analyses will enhance the reliability and interpretability of the obtained scores. The framework's ability to detect hallucinations and predict downstream utility will be validated, establishing its superiority over conventional intrinsic metrics.

## Conclusion

An extrinsic, task-aligned framework identifies and quantifies hallucination in retrieval-augmented generation models. Analyses of machine translation metrics [P1] illustrate the relationship between performance and practical tasks.

Challenges related to translation in structured and gloss-based domains further inform this approach [P2][P3]. The initiative is expected to enhance evaluation criteria, contribute to the development of more reliable and precise RAG systems, and promote additional research into strategies for reducing hallucination.
