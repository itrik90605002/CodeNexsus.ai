# Dataset Plan For NOVA.ai

The app is designed to integrate LLMs first, then optionally fine-tune or evaluate smaller specialist models for language, OCR, speech, sentiment, and retrieval.

## Reliable Dataset Sources

Prefer these sources:

- Hugging Face Datasets: <https://huggingface.co/datasets>
- Kaggle Datasets: <https://www.kaggle.com/datasets>
- AI4Bharat IndicNLP resources: <https://indicnlp.ai4bharat.org/>
- AI4Bharat on Hugging Face: <https://huggingface.co/ai4bharat>
- FLORES / Indic benchmark collections where licenses permit usage

## Language Coverage

| Language | Suggested Sources | Use |
| --- | --- | --- |
| English | Hugging Face, OpenWebText-style corpora, Wikipedia, domain-specific RAG docs | General chat and evaluation |
| Hindi | AI4Bharat IndicCorp/IndicCorpV2, Samanantar, Hugging Face Hindi datasets, Kaggle Hindi emotion/sentiment datasets | Chat, summarization, sentiment, ASR evaluation |
| Gujarati | AI4Bharat IndicCorp/IndicCorpV2, Samanantar, Gujarati sentiment corpora, Indic benchmarks | Chat, translation, sentiment |
| Sanskrit | Hugging Face Sanskrit corpora, SanskritBERT resources, Sanskrit OCR datasets, classical/open corpora with license checks | OCR, retrieval, classical text QA |
| Marwari | Hugging Face `mwr` language-filtered datasets, Indic dialect ASR datasets, Google SMOL entries, manually curated licensed corpora | Low-resource chat and ASR |

## Task-Specific Dataset Shortlist

| Task | Dataset Direction |
| --- | --- |
| OCR typed text | Printed document datasets, Sanskrit OCR typed datasets, synthetic rendered Indic text |
| OCR handwritten | IAM-style handwriting for English plus language-specific handwritten Indic datasets where licensed |
| Speech-to-text | AI4Bharat IndicVoices, FLEURS, Common Voice where language coverage exists |
| Translation | AI4Bharat Samanantar, IndicTrans2-compatible corpora, FLORES benchmarks |
| Sentiment | Kaggle Hindi emotion datasets, Gujarati sentiment corpora, multilingual sentiment lexicons |
| Evaluation | FLORES, IndicGenBench, manually reviewed prompts per target language |

## Training Strategy

1. Do not train from random scraped data.
2. Verify license, source, consent, and PII risk.
3. Build small task-specific evaluation sets before training.
4. Start with prompt/RAG plus OpenAI models.
5. Fine-tune only for measurable gaps such as dialect handling, sentiment, or domain vocabulary.
6. For Marwari, expect limited public data and plan human review.

## Minimum Evaluation Metrics

- OCR: character error rate and word error rate
- ASR: word error rate per language/dialect
- Sentiment: macro F1 per language
- Chat quality: human preference ratings plus safety review
- Video summary: factual consistency against manual summary
- Retrieval: citation precision and answer groundedness
