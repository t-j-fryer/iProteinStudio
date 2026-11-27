#!/usr/bin/env python3
"""Compile and execute the existing pure Swift request/result harnesses."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "Sources/iProteinStudio/"
MODELS = ["NumericInputValue.swift", "ProteinSequenceInput.swift", "Predictor.swift", "RFD3Request.swift", "RFD4Request.swift", "DesignRequest.swift", "DesignEngine.swift", "DesignPoint.swift", "RunResult.swift"]
with tempfile.TemporaryDirectory(prefix="studio-swift-contracts-") as raw:
    tmp = Path(raw)
    flags = ["swiftc", "-module-cache-path", str(tmp / "modules")]
    if os.environ.get("SDKROOT"):
        flags += ["-sdk", os.environ["SDKROOT"]]
    cases = {
        "recommended_workflows": [SOURCE + "Models/" + name for name in ["RFD4Request.swift", "WorkspaceOrganization.swift", "RecommendedDesign.swift"]] + ["Tests/RecommendedWorkflowHarness.swift"],
        "target_structure_snapshot": [SOURCE + "Core/TargetStructureSnapshot.swift", "Tests/TargetStructureSnapshotHarness.swift"],
        "workflow_requests": [SOURCE + "Models/" + name for name in [
            "Predictor.swift", "ProteinSequenceInput.swift", "RFD3Request.swift", "PredictionRequest.swift"
        ]] + ["Tests/WorkflowRequestContractHarness.swift"],
        "engine_batch_controller": [SOURCE + "Models/" + name for name in MODELS] + [
            SOURCE + "Models/NISERequest.swift", SOURCE + "Models/PredictionRequest.swift",
            SOURCE + "Models/ExampleTarget.swift",
            SOURCE + "Models/RunNaming.swift",
            SOURCE + "Core/NISEController.swift", SOURCE + "Core/PredictionController.swift",
            SOURCE + "Core/RFD3Controller.swift", SOURCE + "Core/TargetStructureSnapshot.swift", SOURCE + "Core/ProcessRunner.swift",
            SOURCE + "Core/RunController.swift", SOURCE + "Core/RunHistoryStore.swift",
            SOURCE + "Core/TemplateWriter.swift", SOURCE + "Core/CommandBuilder.swift",
            SOURCE + "Core/CDRDetector.swift", SOURCE + "Core/ResumeContract.swift", "Tests/EngineBatchControllerHarness.swift"],
        "prediction_templates": [SOURCE + "Models/Predictor.swift", SOURCE + "Models/PredictionRequest.swift", "Tests/PredictionTemplateContractHarness.swift"],
        "nise": [SOURCE + "Models/" + name for name in ["NISERequest.swift", "RFD4Request.swift", "WorkspaceOrganization.swift", "Project.swift"]] + ["Tests/NISERequestContractHarness.swift"],
        "core": [str(path.relative_to(ROOT)) for path in sorted((ROOT / "Sources/StudioCore").glob("*.swift"))] + ["Tests/StudioCoreContractHarness.swift"],
        "nise_results": ["Tests/NISEResultsContractHarness.swift", SOURCE + "Models/RunResult.swift", SOURCE + "Core/Results/NISEResults.swift", SOURCE + "Core/Results/RunResultsLoader.swift"],
        "results": ["Tests/PredictionResultsContractHarness.swift", SOURCE + "Models/RunResult.swift", SOURCE + "Core/Results/RunResultsLoader.swift", SOURCE + "Core/Results/NISEResults.swift"],
        "iterative": [SOURCE + "Models/" + name for name in MODELS] + [
            SOURCE + "Core/ResumeContract.swift", SOURCE + "Core/TemplateWriter.swift", SOURCE + "Core/CommandBuilder.swift",
            SOURCE + "Core/MetricsWatcher.swift", SOURCE + "Core/Results/RunResultsLoader.swift", SOURCE + "Core/Results/NISEResults.swift", "Tests/IterativeCommandContractHarness.swift"],
    }
    cases["spatial_policy"] = [SOURCE + "Models/RunResult.swift", SOURCE + "Models/ResultSpatialPolicy.swift", SOURCE + "Core/Results/ResultFileStamp.swift", "Tests/ResultSpatialPolicyHarness.swift"]
    cases["chimerax_style"] = [SOURCE + "Core/ChimeraXPublicationStyle.swift", "Tests/ChimeraXStyleHarness.swift"]
    cases["results_presentation"] = [SOURCE + name for name in ["Models/RunResult.swift", "Models/ResultAnalysis.swift", "Models/ResultPage.swift", "Core/Results/RunResultsLoader.swift", "Core/Results/NISEResults.swift", "Core/Results/ResultsRepository.swift", "Core/Results/ResultPresentationModel.swift", "Core/ExternalStructureViewer.swift", "Core/Results/ResultShortlistExport.swift"]] + ["Tests/ResultPresentationHarness.swift"]
    cases["result_analysis"] = [SOURCE + "Models/RunResult.swift", SOURCE + "Models/ResultAnalysis.swift", "Tests/ResultAnalysisHarness.swift"]
    cases['rfd4_configuration'] = [SOURCE + 'Models/RFD4Request.swift', 'Tests/RFD4ConfigurationHarness.swift']
    cases['portable_recipe'] = [SOURCE + 'Models/' + model for model in MODELS
                                if model != "RunResult.swift"] + [SOURCE + 'Models/' + model for model in
                                ["NISERequest.swift", "WorkspaceOrganization.swift", "RecommendedDesign.swift", "PredictionRequest.swift"]] + [
        SOURCE + 'Core/TemplateWriter.swift', SOURCE + 'Core/PortableDesignRecipe.swift', 'Tests/PortableRecipeContractHarness.swift']
    selected = os.environ.get('STUDIO_SWIFT_CASES', '').split(',')
    for name, sources in cases.items():
        if selected != [''] and name not in selected: continue
        if any(SOURCE + 'Models/' + name in sources for name in ('RFD4Request.swift','RFD3Request.swift','NISERequest.swift','DesignRequest.swift')):
            sources.append(SOURCE + 'Models/LigandGeometryFilter.swift')
        if SOURCE + 'Core/Results/RunResultsLoader.swift' in sources or SOURCE + 'Core/Results/NISEResults.swift' in sources:
            sources.append(SOURCE + 'Core/LigandGeometryResult.swift')
        if SOURCE + 'Models/RFD4Request.swift' in sources:
            sources.append(SOURCE + 'Models/RFD4LengthPlan.swift')
        if SOURCE + 'Core/ExternalStructureViewer.swift' in sources:
            sources.append(SOURCE + 'Core/ChimeraXPublicationStyle.swift')
        if SOURCE + 'Models/ResultAnalysis.swift' in sources:
            sources.append(SOURCE + 'Models/ResultSpatialPolicy.swift')
        if SOURCE + 'Core/Results/RunResultsLoader.swift' in sources:
            sources.append(SOURCE + 'Core/Results/ResultFileStamp.swift')
        sources += [SOURCE + "Core/ControlPython.swift"]
        binary = tmp / name
        subprocess.run(flags + ["-parse-as-library"] + sources + ["-o", str(binary)], cwd=ROOT, check=True)
        subprocess.run([str(binary)], cwd=ROOT, check=True)
