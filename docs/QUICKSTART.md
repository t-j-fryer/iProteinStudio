# Your first session

Open iProteinStudio and choose **Open a saved example** to inspect the experimental structure of T4 lysozyme. This works before you download a model. To calculate a new structure, choose **Predict a structure** during setup and install a predictor from **Engines**.

## Predict T4 lysozyme

1. Open **Predict** in a workspace and load the bundled T4 lysozyme sequence (164 residues).
2. Choose Boltz-2. For an offline trial, use a single sequence, one seed and one sample. The example coordinates are a reference for comparison. Using them as a template is a separate choice.
3. Choose **Review & Run**. Check the chains, model, alignment and memory estimate before submitting.
4. In **Jobs**, open the completed run. Inspect the structure and confidence record, then use **Files & Settings** to find the mmCIF and the settings used to make it.

## Start a design

In **Design**, choose **Minibinder**, **Nanobody** or **Small-molecule binder**. A preset selects compatible generation, redesign and assessment stages. Review the input, target site, compute budget and planned outputs. Start with a small trial to check that the target and chain assignments appear as intended in the saved complex.

For a custom workflow, use the form or **Drag and drop**. Save the workflow to reuse its settings. **Share recipe…** exports a settings-only JSON file. The recipient uses **Import recipe…**, attaches their own inputs and reviews a new job.

[Install the app](INSTALL_UNSIGNED_BETA.md) · [Predict a structure](PREDICTION.md) · [Design a minibinder](BINDERS.md) · [Review results](RESULTS.md)
