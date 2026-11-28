# Diagnosis Algorithm

For each topic, mastery begins from recorded evidence and uses a Bayesian-style conservative prior:

`mastery = 100 × (0.35 + 0.65 × correctness_ratio)`

A topic needs at least two attempted questions before `WEAK`, `MEDIUM`, or `STRONG` classification. One easy question cannot create a strong diagnosis.
