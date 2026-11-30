# Predict a structure or complex

Use **Predict** to fold existing sequences. Paste chains separately, use a colon to separate chains in a sequence field, or import FASTA or CSV. Check the parsed chain identities, copy counts and total length before choosing a model.

For a natural protein, use an existing alignment or request one from a supported service. An explicit remote request can send the sequence off the Mac. For a designed chain, use single-sequence input. ESMFold2-Full can use an alignment; Fast and Fast-600M use sequence alone. A required alignment must be available for the job to proceed.

Select the engine and, where supported, a template and its chain mapping. A template guides a prediction. Check the resulting structure against the reference rather than assuming that its coordinates were preserved.

**Prediction accuracy & compute** controls the model-specific inference budget. Seeds and samples are separate controls. Use **Review & Run** to confirm the tasks, templates, alignment choices and estimated memory demand. In **Jobs**, open the completed run to inspect its structure, scores and saved profile.

[Model settings](PREDICTION_PROFILES.md) · [ESMFold2 variants](ESMFOLD2.md) · [Template inputs](reference/PREDICTION_TEMPLATES.md) · [Memory review](PERFORMANCE.md) · [Alignment privacy](../PRIVACY.md)
