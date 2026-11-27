import SwiftUI
import AppKit
import UniformTypeIdentifiers

struct SaveDesignWorkflowSheet: View {
    @EnvironmentObject var app: AppState
    @Environment(\.dismiss) private var dismiss
    @Binding var name: String
    let save: () -> Bool
    @State private var failed = false
    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("Save workflow").font(.title2.bold())
            StudioFormField("Workflow button name") { TextField("Name", text: $name).textFieldStyle(.roundedBorder) }
            Text("Saves the current settings and input references. Open the button from Design home to review them before starting.").font(.callout).foregroundStyle(.secondary)
            if failed { Text(app.storageMessage ?? "The workflow could not be saved.").foregroundStyle(.red) }
            HStack {
                Button("Cancel", role: .cancel) { dismiss() }
                Spacer()
                Button("Save workflow") { if save() { dismiss() } else { failed = true } }
                    .buttonStyle(.borderedProminent).disabled(name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
        }.padding(24).frame(width: 450)
    }
}

struct DesignHomeView: View {
    @EnvironmentObject var app: AppState
    let project: Project
    @ObservedObject var installer: PipelineInstaller
    let onSelect: (WorkspaceMode) -> Void
    @State private var recommended: Recommendation?
    @State private var custom: DesignIntention?
    @State private var shareRecipe: SavedDesignWorkflow?
    @State private var recipeMessage: String?
    @State private var recipeError: String?

    struct Recommendation: Identifiable {
        let intention: DesignIntention
        let hard: Bool
        var id: String { intention.rawValue + (hard ? "hard" : "easy") }
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 24) {
                HStack(spacing: 16) {
                    StudioArtwork(name: "design-object").frame(width: 68, height: 68)
                    VStack(alignment: .leading, spacing: 5) {
                        Text("What would you like to design?").font(.largeTitle.weight(.semibold))
                        Text("Start with a recommended workflow, or build your own.").foregroundStyle(.secondary)
                    }
                }
                Text("Recommended workflows").font(.title2.weight(.semibold))
                ForEach([DesignIntention.minibinder, .nanobody, .smallMolecule]) { intention in
                    HStack(spacing: 18) {
                        StudioArtwork(name: intention.artwork).frame(width: 88, height: 88)
                        VStack(alignment: .leading, spacing: 8) {
                            Text(intention.label).font(.title3.weight(.semibold))
                            Text(intention == .smallMolecule
                                 ? "RFD4 → Boltz binding probability + ligand confidence"
                                 : "RFD4 → ESMFold2 Full").font(.callout).foregroundStyle(.secondary)
                            HStack {
                                Button("Set up native design") { recommended = .init(intention: intention, hard: false) }
                                    .accessibilityLabel("\(intention.label) · set up native design")
                                    .accessibilityIdentifier("recommended-\(intention.rawValue)-easy")
                                Button("Explore with beam search") { recommended = .init(intention: intention, hard: true) }
                                    .accessibilityLabel("\(intention.label) · explore with beam search")
                                    .accessibilityIdentifier("recommended-\(intention.rawValue)-hard")
                            }.buttonStyle(.bordered)
                        }
                        Spacer(minLength: 0)
                    }.padding(18).frame(maxWidth: .infinity, alignment: .leading).modifier(StudioSurface())
                }
                HStack {
                    Text("Your workflows").font(.title2.weight(.semibold))
                    Spacer()
                    Button("Import recipe…", action: importRecipe)
                }
                if !app.savedWorkflows.isEmpty {
                    LazyVGrid(columns: [GridItem(.adaptive(minimum: 240))], spacing: 12) {
                        ForEach(app.savedWorkflows) { workflow in
                            Button {
                                if app.openWorkflow(workflow, projectID: project.id) { onSelect(workflow.route.mode) }
                            } label: {
                                HStack {
                                    StudioArtwork(name: workflow.intention.artwork).frame(width: 46, height: 46)
                                    VStack(alignment: .leading) {
                                        Text(workflow.name).font(.headline)
                                        Text(workflow.intention.label + " · " + workflow.route.label).font(.caption).foregroundStyle(.secondary)
                                    }
                                    Spacer()
                                }.padding(12).modifier(StudioSurface())
                            }.buttonStyle(.plain)
                                .contextMenu {
                                    Button("Share recipe…") { shareRecipe = workflow }
                                }
                        }
                    }
                    Text("Open a saved workflow to review it. Control-click its button to share a settings-only recipe.").font(.caption).foregroundStyle(.secondary)
                } else {
                    Text("Save a configured workflow to add a button here.").font(.caption).foregroundStyle(.secondary)
                }
                if let recipeMessage { Text(recipeMessage).font(.callout) }
                Text("Build a custom workflow").font(.title2.weight(.semibold))
                HStack {
                    Button("NISE · small-molecule search") { openDirect(.nise, intention: .smallMolecule) }
                    Button("Original Protein Hunter · Boltz hallucination + iteration") { openDirect(.proteinHunter, intention: .minibinder) }
                }.buttonStyle(.bordered)
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 240))], spacing: 12) {
                    ForEach(DesignIntention.allCases) { intention in
                        Button { custom = intention } label: {
                            VStack(alignment: .leading, spacing: 8) {
                                StudioArtwork(name: intention.artwork).frame(width: 64, height: 64)
                                Text(intention.label).font(.headline)
                                Text(intention.introduction).font(.callout).foregroundStyle(.secondary)
                                    .fixedSize(horizontal: false, vertical: true)
                            }.frame(maxWidth: .infinity, minHeight: 155, alignment: .topLeading)
                                .padding(18).modifier(StudioSurface())
                        }.buttonStyle(.plain)
                    }
                }
            }.padding(28).frame(maxWidth: 920).frame(maxWidth: .infinity)
        }.background(StudioPalette.canvas)
            .accessibilityIdentifier("design-method-chooser")
            .sheet(item: $recommended) { choice in
                RecommendedDesignSheet(project: project, installer: installer, intention: choice.intention,
                                       hard: choice.hard, onSelect: onSelect)
            }
            .sheet(item: $custom) { intention in
                CustomWorkflowSheet(project: project, intention: intention, onSelect: onSelect)
            }
            .sheet(item: $shareRecipe) { workflow in
                ShareDesignRecipeSheet(workflow: workflow)
            }
            .alert("Could not import recipe", isPresented: Binding(get: { recipeError != nil }, set: { if !$0 { recipeError = nil } })) {
                Button("OK") { recipeError = nil }
            } message: { Text(recipeError ?? "") }
    }

    private func importRecipe() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.json]
        panel.canChooseDirectories = false
        guard panel.runModal() == .OK, let url = panel.url else { return }
        do {
            let handle = try FileHandle(forReadingFrom: url)
            defer { try? handle.close() }
            let data = try handle.read(upToCount: PortableDesignRecipe.maximumBytes + 1) ?? Data()
            let policy = try PortableDesignRecipe.policy(in: AppPaths.bundledPipeline)
            let recipe = try PortableDesignRecipe.read(data, policy: policy)
            if app.importWorkflow(recipe) {
                recipeMessage = "Recipe added. Open its button to attach inputs and review settings."
            } else {
                recipeError = app.storageMessage ?? "The workflow library is unavailable."
            }
        } catch { recipeError = error.localizedDescription }
    }
    private func openDirect(_ route: DesignWorkflowRoute, intention: DesignIntention) {
        app.updateProject(id: project.id) { p in
            p.designIntention = intention; p.preferredMode = route.mode
            if route == .proteinHunter {
                p.request = DesignRequest(); p.request.designType = .minibinder
                p.request.designer = .solublempnn; p.request.designPredictor = .boltz; p.request.postPredictors = [.esmfold2Full]
            }
        }
        onSelect(route.mode)
    }
}

private struct ShareDesignRecipeSheet: View {
    let workflow: SavedDesignWorkflow
    @Environment(\.dismiss) private var dismiss
    @State private var name = ""
    @State private var error: String?

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("Share workflow recipe").font(.title2.bold())
            TextField("Shared recipe name", text: $name).textFieldStyle(.roundedBorder)
                .accessibilityLabel("Shared recipe name")
            Text("The JSON contains the selected route and supported reusable settings. Recipients supply their own sequences, molecules, structures, alignments and site-specific settings. Choose a name suitable for sharing.")
                .foregroundStyle(.secondary)
            if let error { Text(error).foregroundStyle(.red) }
            HStack {
                Button("Cancel", role: .cancel) { dismiss() }
                Spacer()
                Button("Save Recipe…", action: save).buttonStyle(.borderedProminent)
            }
        }.padding(22).frame(width: 460)
        .onAppear { name = workflow.intention.label + " workflow" }
    }

    private func save() {
        do {
            let policy = try PortableDesignRecipe.policy(in: AppPaths.bundledPipeline)
            let data = try PortableDesignRecipe.export(workflow, named: name, policy: policy)
            let panel = NSSavePanel()
            panel.nameFieldStringValue = WorkspaceNaming.slugify(name) + ".studio-recipe.json"
            panel.allowedContentTypes = [.json]
            guard panel.runModal() == .OK, let url = panel.url else { return }
            try data.write(to: url, options: .atomic)
            dismiss()
        } catch { self.error = error.localizedDescription }
    }
}

struct RecommendedDesignSheet: View {
    @EnvironmentObject var app: AppState
    @Environment(\.dismiss) private var dismiss
    let project: Project
    @ObservedObject var installer: PipelineInstaller
    let intention: DesignIntention
    let hard: Bool
    let onSelect: (WorkspaceMode) -> Void
    @State private var target = ""
    @State private var useSequence = false
    @State private var sequence = ""
    @State private var pendingStart = false
    @StateObject private var targetPredictor = TargetPredictor()
    @State private var molecule = ""
    @State private var hotspots = ""
    @State private var chain = ""
    @State private var minutes = 60.0
    private var parsedHotspots: RecommendedDesign.Hotspots? { RecommendedDesign.hotspots(hotspots) }
    private var sequenceChains: [ProteinChainInput]? {
        guard case .success(let chains) = ProteinSequenceInput.parse(sequence, startingAt: 1, minimumLength: 5) else { return nil }
        return chains
    }
    private var request: RFD4Request {
        var value = RecommendedDesign.request(intention: intention, hard: hard, minutes: minutes)
        value.source = target; value.ligand_smiles = molecule.trimmingCharacters(in: .whitespacesAndNewlines)
        value.hotspots = parsedHotspots?.numbers ?? []
        value.hotspot_residues = parsedHotspots?.qualified
        value.source_target_chain = useSequence ? "" : chain
        return value
    }
    private var issues: [String] {
        var check = request
        if useSequence && intention != .smallMolecule && target.isEmpty { check.source = "pending-target.cif" }
        var issues = check.validationIssues
        if useSequence && sequenceChains == nil { issues.append("Enter complete protein sequences separated by a colon.") }
        if useSequence, let chains = sequenceChains, let hotspots = parsedHotspots {
            issues += RecommendedDesign.hotspotIssues(hotspots, chainLengths: Dictionary(uniqueKeysWithValues: chains.map { ($0.id, $0.sequence.count) }))
        }
        return issues
    }
    private var requiredComponents: [InstallComponent] {
        request.requiredComponents + (useSequence ? [.esmfold2Full, .boltz] : [])
    }
    private var ready: Bool { installer.missingRequirements(for: requiredComponents).isEmpty }
    @StateObject private var numericValidation = NumericInputValidation()
    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            HStack {
                StudioArtwork(name: intention.artwork).frame(width: 72, height: 72)
                VStack(alignment: .leading) {
                    Text(intention.label).font(.title2.bold())
                    Text(hard ? "Hard target · seven-cycle beam search" : "Easy target · native RFD4 + scoring").foregroundStyle(.secondary)
                }
            }
            ScrollView {
                configuration
            }
            actions
        }.padding(28).frame(width: 580, height: 700)
            .interactiveDismissDisabled(targetPredictor.isRunning)
            .environment(\.numericInputValidation, numericValidation)
            .onChange(of: targetPredictor.phase) { _, phase in
                if case .done(let path) = phase {
                    target = path
                    apply()
                    if pendingStart { pendingStart = false; startDesign() }
                }
                if case .failed = phase { pendingStart = false }
            }
    }
    private var configuration: some View {
        VStack(alignment: .leading, spacing: 18) {
            if intention == .smallMolecule {
                StudioFormField("Molecule SMILES") { TextField("SMILES", text: $molecule).textFieldStyle(.roundedBorder) }
                Text("Paste one molecule, including its intended stereochemistry and charge. Studio prepares and checks its 3D structure.").font(.caption).foregroundStyle(.secondary)
            } else {
                proteinTargetInput
            }
            HStack {
                Text("Design time")
                NumericTextField("Minutes", value: $minutes).frame(width: 90).textFieldStyle(.roundedBorder)
                Text("minutes").foregroundStyle(.secondary)
            }
            Text("Counts active run time. The current operation finishes before stopping; completed candidates are saved. Time in the queue does not count.")
                .font(.caption).foregroundStyle(.secondary)
            Text(hard ? (intention == .smallMolecule ? "RFD4 → LASErMPNN → Boltz, keeping four parents for up to seven cycles."
                         : "RFD4 → \(intention == .nanobody ? "AbMPNN" : "SolubleMPNN") → ESMFold2 Full, keeping four parents for up to seven cycles.")
                 : "Generate with RFD4 and score each native sequence.").font(.callout)
            if intention != .smallMolecule {
                Text("Target alignments are reused or requested from the MSA server. \(intention == .nanobody ? "Uses the 7XL0 framework with CDR1, CDR2 and CDR3 redesigned." : "Uses 120-residue binders.")")
                    .font(.caption).foregroundStyle(.secondary)
            }
            ForEach(issues, id: \.self) { Text($0).font(.caption).foregroundStyle(.orange) }
            EngineRequirementWarning(issues: installer.missingRequirements(for: requiredComponents))
            DisclosureGroup("Mac power mode") { MacPowerModeControl() }
            DisclosureGroup("Memory admission") { MemoryPolicyControl() }
        }.frame(maxWidth: .infinity, alignment: .leading)
    }
    private var actions: some View {
        HStack {
                Button("Cancel", role: .cancel) { dismiss() }.disabled(targetPredictor.isRunning)
                Spacer()
                Button("Customize") { apply(); dismiss(); onSelect(.rfdiffusion) }.disabled(!numericValidation.invalidEditors.isEmpty || targetPredictor.isRunning || (useSequence && target.isEmpty))
                Button(useSequence && target.isEmpty ? "Predict target & start" : "Start design") {
                    if useSequence && target.isEmpty {
                        pendingStart = true
                        targetPredictor.predict(targetKind: .protein, sequence: sequence, smiles: "", engine: .esmfold2Full)
                    } else { startDesign() }
                }.buttonStyle(.borderedProminent)
                    .disabled(!numericValidation.invalidEditors.isEmpty || !ready || !issues.isEmpty || parsedHotspots == nil || targetPredictor.isRunning || !app.rfd4.canStartAnother)
        }
    }
    private var proteinTargetInput: some View {
        VStack(alignment: .leading, spacing: 10) {
            Picker("Provide target as", selection: $useSequence) {
                Text("Structure file").tag(false)
                Text("Sequence").tag(true)
            }.pickerStyle(.segmented).disabled(targetPredictor.isRunning)
                .onChange(of: useSequence) { _, _ in target = ""; targetPredictor.reset() }
            if useSequence {
                ProteinChainInputView(text: $sequence, startingAt: 1,
                                      placeholder: "Target B[:target C…]", minimumLength: 5)
                    .disabled(targetPredictor.isRunning)
                    .onChange(of: sequence) { _, _ in target = ""; targetPredictor.reset() }
                Text("Separate chains with : . ESMFold2 Full predicts the complete target assembly first. Targets keep chains B, C, D…; chain A is reserved for your design.")
                    .font(.caption).foregroundStyle(.secondary)
                Text("Uses Boltz's shared per-sequence MSA cache and server lookup. Missing requested alignments stop the run. Target preparation is separate from the design-time budget.")
                    .font(.caption).foregroundStyle(.secondary)
                if targetPredictor.isRunning {
                    HStack { ProgressView().controlSize(.small); Text("Preparing target through the job queue…") }
                    Button("Stop target preparation") { pendingStart = false; targetPredictor.cancel() }
                }
                if case .failed(let message) = targetPredictor.phase { Text(message).font(.caption).foregroundStyle(.red) }
            } else {
                HStack {
                    Text(target.isEmpty ? "Target structure" : URL(fileURLWithPath: target).lastPathComponent).lineLimit(1)
                    Spacer()
                    Button("Choose PDB or CIF…") {
                        let panel = NSOpenPanel(); panel.canChooseDirectories = false
                        panel.allowedContentTypes = [.init(filenameExtension: "pdb")!, .init(filenameExtension: "cif")!, .init(filenameExtension: "mmcif")!]
                        if panel.runModal() == .OK, let url = panel.url { target = url.path }
                    }
                }
                DisclosureGroup("Select target chains") {
                    TextField("All protein chains, or a comma-separated selection", text: $chain)
                }
            }
            StudioFormField("Epitope residues / hotspots (optional)", explanation: "Input chain and residue number, e.g. B32 C55") { TextField("Hotspots", text: $hotspots).textFieldStyle(.roundedBorder) }
                .disabled(targetPredictor.isRunning)
            Text("Use source residue numbering. Bare numbers are accepted for a single target chain.").font(.caption).foregroundStyle(.secondary)
            if parsedHotspots == nil { Text("Use positive residue numbers or chain-qualified residues such as B32 C55.").foregroundStyle(.orange) }
        }
    }
    private func startDesign() {
        guard numericValidation.invalidEditors.isEmpty, ready, issues.isEmpty else { return }
        apply()
        let current = app.projects.first { $0.id == project.id } ?? project
        app.rfd4.start(request: request, project: current, name: "\(intention.label) · \(hard ? "hard" : "easy")")
        dismiss(); onSelect(.rfdiffusion)
    }

    private func apply() {
        app.updateProject(id: project.id) {
            $0.rfd4 = request; $0.diffusionEngine = "rfd4"; $0.designIntention = intention; $0.preferredMode = .rfdiffusion
        }
    }
}

struct CustomWorkflowSheet: View {
    @EnvironmentObject var app: AppState
    @Environment(\.dismiss) private var dismiss
    let project: Project
    let intention: DesignIntention
    let onSelect: (WorkspaceMode) -> Void
    @State private var route: DesignWorkflowRoute = .rfd4
    @State private var draft = RFD4Request()
    @AppStorage("design.workflowEditor.visual") private var visual = false
    @State private var rfd3Draft = RFD3Request()
    @State private var hunterDraft = DesignRequest()
    @State private var rfd3RefinementDraft = DesignRequest()
    @State private var niseDraft = NISERequest()
    @State private var showMotifBeta = false
    @State private var showMotifEditor = false
    @State private var importPolicy: DesignSearchPolicy?
    @State private var startingComplexes: [String] = []

    private var offersStructureSearch: Bool {
        intention.structureSearchTask != nil && (route == .rfd3 || route == .proteinHunter)
    }
    private var importedDraft: RFD4Request? {
        guard let importPolicy, let task = intention.structureSearchTask else { return nil }
        return RFD4Request.searchFromStructures(task: task, policy: importPolicy, paths: startingComplexes)
    }
    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            HStack {
                StudioArtwork(name: intention.artwork).frame(width: 72, height: 72)
                VStack(alignment: .leading) {
                    Text(intention.label).font(.title2.bold())
                    Text("Build your workflow").foregroundStyle(.secondary)
                }
            }
            Picker("Workflow editor", selection: $visual) {
                Text("Form").tag(false)
                Text("Drag and drop").tag(true)
            }.pickerStyle(.segmented).frame(maxWidth: 310)
            if visual {
                DesignWorkflowCanvas(prefix: canvasStages, request: route == .rfd4 ? $draft : nil,
                    motifInputStage: route == .rfd4 ? DesignWorkflowCanvas.motifInputStage(draft,
                        sequence: configureWorkflow, choose: chooseMotifSource, edit: { showMotifEditor = true }) : nil)
            } else {
                Picker("Starting method", selection: Binding(get: { route == .rfd3 ? .rfd4 : route }, set: { route = $0 })) {
                    ForEach(intention.routes.filter { $0 != .rfd3 }, id: \.self) { option in
                        Text(option == .rfd4 ? "Backbone generation" : option.label).tag(option)
                    }
                }
                if route == .rfd4 || route == .rfd3 {
                    Picker("Backbone generator", selection: $route) {
                        Text("RFD4").tag(DesignWorkflowRoute.rfd4)
                        if intention.routes.contains(.rfd3) { Text("RFdiffusion3").tag(DesignWorkflowRoute.rfd3) }
                    }
                    Text("The generator determines the available conditioning and search options.").font(.caption).foregroundStyle(.secondary)
                }
                if route == .rfd4 {
                    if intention.rfd4Tasks.count > 1 {
                        Picker("Operation", selection: Binding(get: { draft.task }, set: setTask)) {
                            ForEach(intention.rfd4Tasks) { Text($0.label).tag($0) }
                        }
                    }
                    if draft.canSearch {
                        Picker("Sequence exploration", selection: $draft.search) {
                            ForEach(DesignSearchPolicy.allCases) { Text($0.label).tag($0) }
                        }
                        if draft.search == .native { Toggle("Score generated sequences", isOn: $draft.assess_native) }
                        Text(draft.task == .ligand ? "Boltz assesses binding probability and ligand confidence."
                             : "ESMFold2 Full refolds candidates. Choose another supported predictor in the next step.").font(.caption).foregroundStyle(.secondary)
                    }
                    if intention == .motif {
                        Button(draft.annotated_input ? "Choose annotated CIF…" : "Choose motif PDB or CIF…", action: chooseMotifSource)
                        if !draft.annotated_input {
                            HStack {
                                Button("Predict from sequence…", action: configureWorkflow)
                                Button("Choose residues and atoms…") { showMotifEditor = true }.disabled(draft.source.isEmpty)
                            }
                            if let motif = draft.motif { Text("\(motif.residues.count) motif residues selected").font(.caption) }
                        }
                    }
                }
            }
            if offersStructureSearch {
                if !visual {
                    Picker("Search method", selection: $importPolicy) {
                        Text("\(route.label) workflow").tag(nil as DesignSearchPolicy?)
                        ForEach(StructureSearchSetup.policies) { Text("\($0.label) from structures").tag(Optional($0)) }
                    }
                }
                if let importPolicy { StructureSearchSetup(policy: importPolicy, paths: $startingComplexes) }
            }
            if intention == .motif && route == .proteinHunter {
                Text("Boltz X-token scaffolding preserves motif sequences; coordinates can move. Use RFD3 or RFD4 to constrain the motif's structure.").font(.caption).foregroundStyle(.secondary)
            }
            if intention == .motif {
                Button("Template-guided Boltz benchmark…") { showMotifBeta = true }
                Text("Run fixed, iterative, greedy or beam search on motifs from the benchmark catalog.")
                    .font(.caption).foregroundStyle(.secondary)
            }
            Text("Continue to configure inputs, conditioning, search depth and assessment. Save your configured workflow as a button from the design toolbar.")
                .font(.callout).foregroundStyle(.secondary)
            HStack {
                Button("Cancel", role: .cancel) { dismiss() }
                Spacer()
                Button(importPolicy == nil ? "Configure workflow" : "Configure search", action: configureWorkflow)
                    .buttonStyle(.borderedProminent).disabled(importPolicy != nil && importedDraft == nil)
            }
        }.padding(28).frame(width: visual ? 790 : 560)
            .onAppear {
                setTask(intention.rfd4Tasks[0])
                rfd3Draft.targetKind = intention == .smallMolecule ? .smallMolecule : .protein
                rfd3Draft.designMode = intention == .motif ? .motifScaffolding : intention == .optimize ? .partialDiffusion : .deNovo
                rfd3Draft.reconcileSequenceModel()
                rfd3Draft.reconcileVerification()
                hunterDraft = initialHunterRequest()
                rfd3RefinementDraft = initialHunterRequest()
                rfd3RefinementDraft.initializationMethod = "rfd3"
                rfd3RefinementDraft.designPredictor = .esmfold2Full
                niseDraft = project.nise
            }
            .onChange(of: route) { _, _ in importPolicy = nil; startingComplexes = [] }
            .sheet(isPresented: $showMotifBeta) { MotifBetaView(project: project) }
            .sheet(isPresented: $showMotifEditor) {
                RFD4MotifEditor(source: draft.source, initial: draft.motif) { motif, smiles in
                    draft.applyGuidedMotif(motif, ligandSMILES: smiles)
                }
            }
    }

    private var canvasStages: [DesignWorkflowCanvas.Stage] {
        let generator = DesignWorkflowCanvas.Stage(slot: .generator, selected: route.rawValue,
            choices: intention.routes.map { .init(key: $0.rawValue, title: $0.label) }) {
                if let method = DesignWorkflowRoute(rawValue: $0) { route = method }
            }
        if route == .rfd4 {
            let operation = DesignWorkflowCanvas.Stage(slot: .treatment, selected: draft.task.rawValue,
                choices: intention.rfd4Tasks.map { .init(key: $0.rawValue, title: $0.label) }) {
                    if let task = RFD4Task(rawValue: $0) { setTask(task) }
                }
            return [generator, operation]
        }
        switch route {
        case .rfd3:
            return [generator] + DesignWorkflowCanvas.rfd3Stages($rfd3Draft, imported: importPolicy,
                openSearch: offersStructureSearch ? { importPolicy = $0 } : nil)
        case .proteinHunter:
            return [generator] + DesignWorkflowCanvas.hunterStages($hunterDraft, imported: importPolicy,
                openSearch: offersStructureSearch ? { importPolicy = $0 } : nil)
        case .rfd3Monomer:
            return [generator] + DesignWorkflowCanvas.hunterStages($rfd3RefinementDraft, lockRFD3Start: true)
        case .nise:
            return [generator] + DesignWorkflowCanvas.niseStages($niseDraft)
        case .rfd4:
            return [generator]
        }
    }

    private func initialHunterRequest() -> DesignRequest {
        var request = DesignRequest()
        request.designType = intention == .nanobody ? .nanobody : [.monomer, .motif].contains(intention) ? .monomer : .minibinder
        request.targetKind = intention == .smallMolecule ? .ligand : .protein
        request.designer = intention == .nanobody ? .abmpnn : intention == .smallMolecule ? .lasermpnn : .solublempnn
        request.postPredictors = [.esmfold2Full]
        if request.designType == .monomer {
            request.applyTypeDefaults()
            request.postPredictors = []
        }
        if intention == .optimize { request.nativeBinderMode = "partialRedesign" }
        if intention == .motif { request.nativeBinderMode = "motifScaffolding" }
        return request
    }

    private func setTask(_ task: RFD4Task) {
        if draft.task == task { return }
        var request = RFD4Request()
        if [.protein, .nanobody, .ligand].contains(task) {
            request = RecommendedDesign.request(intention: task == .nanobody ? .nanobody : task == .ligand ? .smallMolecule : .minibinder,
                                                hard: false, minutes: 60)
            request.count = 1
            request.time_budget_minutes = nil
            request.search = draft.search
            request.assess_native = draft.assess_native
        }
        request.task = task
        request.annotated_input = task == .annotated
        draft = request
    }

    private func chooseMotifSource() {
        guard let path = chooseDesignStructures(annotated: draft.annotated_input).first, path != draft.source else { return }
        draft.source = path
        draft.motif = nil
        draft.motif_assessment = nil
    }

    private func configureWorkflow() {
        if let importedDraft {
            app.configureStructureSearch(importedDraft, projectID: project.id, intention: intention)
            dismiss()
            onSelect(.rfdiffusion)
        } else if importPolicy == nil {
            configure()
            dismiss()
            onSelect(route.mode)
        }
    }

    private func configure() {
        app.updateProject(id: project.id) { p in
            p.designIntention = intention; p.preferredMode = route.mode
            switch route {
            case .rfd4:
                p.rfd4 = draft; p.diffusionEngine = "rfd4"
            case .rfd3:
                p.rfd3 = rfd3Draft; p.diffusionEngine = "rfd3"
            case .proteinHunter:
                p.request = hunterDraft
            case .rfd3Monomer:
                p.request = rfd3RefinementDraft
            case .nise:
                p.nise = niseDraft
            }
        }
    }
}
