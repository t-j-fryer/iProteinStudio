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

## First minibinder run

Use the [bundled T4 lysozyme target](../Sources/iProteinStudio/Resources/examples/t4_lysozyme/target.pdb) to try a small protein design job. This file contains the 164-residue target as chain B. The example explores a user-selected surface site and carries no experimental binding claim.

1. Install RFD4, SolubleMPNN and ESMFold2 Full in **Engines**. Open **Design → Minibinder** and select RFD4. Supply the bundled target structure.
2. Select source chain B, with B as the target and A as the designed binder. Set the length to 75 residues and request one starting family. For this example enter target residue 144 as a hotspot. In a new target, use the numbering on the structure you supplied and inspect the intended site in the viewer.
3. Select **Iterative**, SolubleMPNN and ESMFold2 Full. Set two cycles. For this small single-sequence example choose an empty target alignment. A target MSA is a separate scientific choice. The expected budget is one generation and two candidate assessments.
4. Review the plan, memory estimate and installed components, then submit. Open the completed job in **Run Results**, compare both cycles within the family, and inspect the predicted binder pose against the selected residue. Export the scored candidate and its matching coordinates.

The [command-line requests](../examples/README.md) describe the same inputs.
