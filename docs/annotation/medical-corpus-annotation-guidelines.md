# Medical NLP corpus annotation protocol

## Purpose and scope

This protocol defines a reproducible process for building a bilingual French/English corpus for the project's current medical NLP baseline. It is intended for research and software evaluation, not clinical use.

The current pipeline recognizes only the concept IDs listed in `src/nlp/lexicon.py` and the topics listed in `TOPIC_TERMS`. Annotators must not silently invent IDs. Proposed new concepts or topics must be reviewed, documented and added to the lexicon in a separate change.

## 1. Data governance and source register

Before annotation, maintain a source register outside the public example corpus with:

- source identifier, publisher/owner, canonical URL or persistent identifier;
- acquisition date, publication date and document type;
- licence, terms of use and permitted redistribution;
- language and intended domain;
- whether the text contains personal, patient or otherwise sensitive information;
- preprocessing performed and a checksum for the source snapshot.

Use public material only when its licence and terms permit the intended use. Do not commit patient records, direct identifiers, confidential documents, access tokens or data whose redistribution rights are unclear. De-identification is not a guarantee of anonymity; exclude sensitive clinical text unless an approved governance process explicitly permits its use.

## 2. Annotation unit and text handling

- One JSONL row represents one self-contained text unit (for example, an abstract or a short regulatory passage).
- Annotate the exact text stored in the `text` field. Do not normalize, lowercase, remove accents or rewrite it after offsets are assigned.
- Offsets are zero-based Python string indices (Unicode code points), with an exclusive `end`: `text[start:end]` must equal the annotated surface form.
- Preserve punctuation, accents, case, hyphens and whitespace. Do not count UTF-8 bytes or UTF-16 code units.
- Use the smallest complete span that expresses the concept. Include internal words in multi-word terms; exclude surrounding punctuation and determiners unless they are part of the recognized term.
- Annotate explicit mentions only. Do not infer a disease, treatment, device or trial from context when it is not stated.

## 3. Entity labels

Use the following existing `concept_id` values only when the mention clearly matches the definition:

| concept_id | Include |
|---|---|
| `glioblastoma` | Glioblastoma / glioblastome / GBM when used as the disease name |
| `glioma` | Glioma / gliome when not a more specific glioblastoma mention |
| `brain_tumor` | Explicit generic brain tumor / tumeur cérébrale mention |
| `magnetic_resonance_imaging` | MRI / IRM and explicit expansions |
| `radiotherapy` | Radiotherapy / radiothérapie |
| `immunotherapy` | Immunotherapy / immunothérapie |
| `clinical_trial` | Clinical trial / clinical study / essai clinique / étude clinique |
| `adverse_event` | Adverse event / effet indésirable / événement indésirable |
| `medical_device` | Medical device / dispositif médical |

### Boundary and overlap rules

- Prefer the most specific disease concept when a span explicitly names it. Do not annotate a nested generic disease span inside the same specific mention.
- The current pipeline selects the longest overlapping alias. Gold annotations must follow the same single-span convention for overlapping aliases.
- Repeated mentions are annotated separately with their own offsets.
- Acronyms are annotated only when the context makes their meaning unambiguous (for example, GBM as glioblastoma; MRI as magnetic resonance imaging).
- Negation, uncertainty and temporality are not currently represented. Annotate the entity mention regardless of whether the text says “no evidence of glioblastoma” or “possible glioblastoma”; do not add inferred attributes.
- Do not annotate synonyms that are not in the current lexicon until the vocabulary change is reviewed.

## 4. Topic labels

Topics are document-level multi-label annotations. Use only:

- `oncology`
- `medical_imaging`
- `oncology_treatment`
- `clinical_research`
- `regulatory_safety`

Assign a topic only when it is a substantive subject of the text, not merely because a passing word appears. Multiple topics may apply. An empty list is valid when none applies. The current rule-based classifier uses keyword evidence, so record disagreements between annotators rather than forcing labels to match its predictions.

## 5. JSONL record format

Each line must be one JSON object with:

- `text`: exact text unit;
- `entities`: array of objects containing `concept_id`, `start`, `end`;
- `topics`: array of topic strings.

Optional provenance fields may be kept in a restricted internal manifest, or included in JSONL only if redistribution is permitted: `doc_id`, `source_id`, `language`, `split`, `annotator_id`, `review_status`. Never include names, emails or other annotator identifiers in a public release.

Validate the structure with `data/annotations/schema.json`. Validate offsets by checking that `text[start:end]` is the intended surface form. The evaluation loader currently requires the three core fields and checks basic offset bounds; it does not yet enforce the full schema or ontology.

## 6. Annotation and adjudication workflow

1. Freeze a version of the source list and annotation guidelines.
2. Run a small pilot (approximately 20–50 text units) and discuss ambiguous cases.
3. Revise and version the guidelines before scaling up.
4. Have two annotators independently label the same evaluation subset; do not let one annotator see the other's labels before submission.
5. Adjudicate disagreements with a third reviewer or a documented consensus process.
6. Record the reason for each guideline change and re-check earlier annotations affected by it.
7. Keep annotator instructions, corpus version, source snapshot and adjudication log together.

Report inter-annotator agreement separately from model precision/recall/F1. Agreement is not itself proof of clinical validity.

## 7. Train / validation / test split

- Split by source document or patient/source group, never by sentence alone, to prevent near-duplicate leakage.
- Keep all passages derived from one source document in the same split.
- Freeze the test set before model selection. Do not tune rules, thresholds or prompts on test examples.
- Use train for fitting, validation for model and hyperparameter selection, and test once for final reporting.
- Record split assignments in a versioned manifest. If the dataset is small, prefer grouped cross-validation and report its limitations.
- Keep language and document-type distributions visible in the report; do not claim broad bilingual performance if one language is underrepresented.

## 8. Quality-control checklist

Before accepting a corpus release, verify:

- [ ] Every row parses as UTF-8 JSONL and has the three required fields.
- [ ] Every entity has a known concept ID and valid non-empty offsets.
- [ ] `text[start:end]` matches the annotated surface form.
- [ ] Duplicate rows and duplicate source documents have been reviewed.
- [ ] Repeated mentions and overlap rules are applied consistently.
- [ ] Topic labels follow the document-level definitions.
- [ ] Train/validation/test groups do not overlap.
- [ ] Licence, provenance and redistribution permissions are documented.
- [ ] Sensitive or identifying information has been excluded or approved under a documented governance process.
- [ ] Corpus version, annotation guide version and adjudication decisions are recorded.

## Limitations

This protocol is a starting point for research annotation. The existing lexicon is small and not a validated medical terminology. It does not cover relations, negation, experiencer, temporality, dosage, anatomy in depth or clinical context. The synthetic demo corpus is only a software smoke test. No score from it is evidence of model quality or clinical performance.| `concept_id` | Include |
|---|---|
| `glioblastoma` | Glioblastoma / glioblastome / GBM when used as the disease name |
| `glioma` | Glioma / gliome when not a more specific glioblastoma mention |
| `brain_tumor` | Explicit generic brain tumor / tumeur cérébrale mention |
| `renal_tumor` | Explicit renal tumor / tumeur rénale mention |
| `nephroblastoma` | Nephroblastoma / néphroblastome / tumeur de Wilms |
| `recurrence` | Explicit recurrence / récidive |
| `nephrectomy` | Nephrectomy / néphrectomie |
| `magnetic_resonance_imaging` | MRI / IRM and explicit expansions |
| `computed_tomography` | CT scan / scanner / computed tomography |
| `radiotherapy` | Radiotherapy / radiothérapie |
| `immunotherapy` | Immunotherapy / immunothérapie |
| `vincristine` | Vincristine |
| `dactinomycin` | Dactinomycin / dactinomycine / actinomycin D |
| `doxorubicin` | Doxorubicin / doxorubicine |
| `clinical_trial` | Clinical trial / clinical study / essai clinique / étude clinique |
| `adverse_event` | Adverse event / effet indésirable / événement indésirable |
| `medical_device` | Medical device / dispositif médical |

### Boundary and overlap rules

- Prefer the most specific disease concept when a span explicitly names it. Do not annotate a nested generic disease span inside the same specific mention.
- The current pipeline selects the longest overlapping alias. Gold annotations must follow the same single-span convention for overlapping aliases.
- Repeated mentions are annotated separately with their own offsets.
- Acronyms are annotated only when the context makes their meaning unambiguous (for example, GBM as glioblastoma; MRI as magnetic resonance imaging).
- Negation, uncertainty and temporality are not currently represented. Annotate the entity mention regardless of whether the text says “no evidence of glioblastoma” or “possible glioblastoma”; do not add inferred attributes.
- Do not annotate synonyms that are not in the current lexicon until the vocabulary change is reviewed.

## 4. Topic labels

Topics are document-level multi-label annotations. Use only:

- `oncology`
- `medical_imaging`
- `clinical_research`
- `regulatory_safety`

Assign a topic only when it is a substantive subject of the text, not merely because a passing word appears. Multiple topics may apply. An empty list is valid when none applies. The current rule-based classifier uses keyword evidence, so record disagreements between annotators rather than forcing labels to match its predictions.

## 5. JSONL record format

Each line must be one JSON object with:

- `text`: exact text unit;
- `entities`: array of objects containing `concept_id`, `start`, `end`;
- `topics`: array of topic strings.

Optional provenance fields may be kept in a restricted internal manifest, or included in JSONL only if redistribution is permitted: `doc_id`, `source_id`, `language`, `split`, `annotator_id`, `review_status`. Never include names, emails or other annotator identifiers in a public release.

Validate the structure with `data/annotations/schema.json`. Validate offsets by checking that `text[start:end]` is the intended surface form. The evaluation loader currently requires the three core fields and checks basic offset bounds; it does not yet enforce the full schema or ontology.

## 6. Annotation and adjudication workflow

1. Freeze a version of the source list and annotation guidelines.
2. Run a small pilot (approximately 20–50 text units) and discuss ambiguous cases.
3. Revise and version the guidelines before scaling up.
4. Have two annotators independently label the same evaluation subset; do not let one annotator see the other's labels before submission.
5. Adjudicate disagreements with a third reviewer or a documented consensus process.
6. Record the reason for each guideline change and re-check earlier annotations affected by it.
7. Keep annotator instructions, corpus version, source snapshot and adjudication log together.

Report inter-annotator agreement separately from model precision/recall/F1. Agreement is not itself proof of clinical validity.

## 7. Train / validation / test split

- Split by source document or patient/source group, never by sentence alone, to prevent near-duplicate leakage.
- Keep all passages derived from one source document in the same split.
- Freeze the test set before model selection. Do not tune rules, thresholds or prompts on test examples.
- Use train for fitting, validation for model and hyperparameter selection, and test once for final reporting.
- Record split assignments in a versioned manifest. If the dataset is small, prefer grouped cross-validation and report its limitations.
- Keep language and document-type distributions visible in the report; do not claim broad bilingual performance if one language is underrepresented.

## 8. Quality-control checklist

Before accepting a corpus release, verify:

- [ ] Every row parses as UTF-8 JSONL and has the three required fields.
- [ ] Every entity has a known concept ID and valid non-empty offsets.
- [ ] `text[start:end]` matches the annotated surface form.
- [ ] Duplicate rows and duplicate source documents have been reviewed.
- [ ] Repeated mentions and overlap rules are applied consistently.
- [ ] Topic labels follow the document-level definitions.
- [ ] Train/validation/test groups do not overlap.
- [ ] Licence, provenance and redistribution permissions are documented.
- [ ] Sensitive or identifying information has been excluded or approved under a documented governance process.
- [ ] Corpus version, annotation guide version and adjudication decisions are recorded.

## Limitations

This protocol is a starting point for research annotation. The existing lexicon is small and not a validated medical terminology. It does not cover relations, negation, experiencer, temporality, dosage, anatomy in depth or clinical context. The synthetic demo corpus is only a software smoke test. No score from it is evidence of model quality or clinical performance.
