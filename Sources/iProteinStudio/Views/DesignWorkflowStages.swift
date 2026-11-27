import SwiftUI

extension DesignWorkflowCanvas {
    static func motifInputStage(_ request: RFD4Request, sequence: (() -> Void)? = nil,
                                choose: @escaping () -> Void, edit: @escaping () -> Void) -> Stage? {
        guard [.motif, .annotated].contains(request.task) else { return nil }
        let annotated = request.annotated_input
        let input = Choice(key: "structure", title: annotated ? "Choose annotated CIF…" : "Choose PDB or CIF…")
        var choices = [input]
        if !annotated, sequence != nil { choices.append(.init(key: "sequence", title: "Predict from sequence")) }
        if !annotated, !request.source.isEmpty { choices.append(.init(key: "edit", title: "Choose residues and atoms…")) }
        let summary = request.motif.map { "\($0.residues.count) motif residues" }
            ?? (request.source.isEmpty ? "Choose input" : URL(fileURLWithPath: request.source).lastPathComponent)
        return Stage(slot: .motifInput, selected: summary, choices: choices, detail: annotated ? nil :
            "Choose the motif atoms, scaffold segments and any partners to retain.") { key in
                switch key {
                case "structure": choose()
                case "sequence": sequence?()
                case "edit": edit()
                default: break
                }
            }
    }

    static func motifStages(_ request: Binding<RFD4Request>) -> [Stage] {
        let value = request.wrappedValue
        guard value.task == .motif && !value.annotated_input else { return [] }
        guard value.motif != nil else {
            return [Stage(slot: .assessmentMode, selected: "After motif selection", choices: [],
                detail: "Choose the motif atoms to enable RMSD hit filtering after apo prediction. Retain a chain or ligand to enable holo prediction too.") { _ in }]
        }
        let assessment = value.motif_assessment
        let hasPartners = !(value.motif?.partner_chains ?? []).isEmpty || !(value.motif?.ligand_ids ?? []).isEmpty
        let modes: [Choice] = [.init(key: "none", title: "No prediction"), .init(key: "apo", title: "Apo")]
        let choices = hasPartners ? modes + [.init(key: "holo", title: "Holo"), .init(key: "both", title: "Apo and holo")] : modes
        let selected = assessment.map { $0.apo && $0.holo ? "both" : $0.holo ? "holo" : "apo" } ?? "none"
        var stages = [Stage(slot: .assessmentMode, selected: selected, choices: choices,
            detail: hasPartners ? nil : "Select retained partners in the motif form to enable holo prediction.") { key in
                var updated = request.wrappedValue
                if key == "none" { updated.motif_assessment = nil }
                else {
                    updated.enableMotifAssessment()
                    updated.motif_assessment?.apo = key == "apo" || key == "both"
                    updated.motif_assessment?.holo = key == "holo" || key == "both"
                    if updated.motif_assessment?.holo == false { updated.motif_assessment?.placement_rmsd_max = nil }
                }
                request.wrappedValue = updated
            }]
        if assessment != nil {
            stages.append(Stage(slot: .predictor, selected: value.predictor,
                choices: value.motifAssessmentPredictors.map { .init(key: $0.rawValue, title: $0.label) }) {
                    request.wrappedValue.predictor = $0
                })
        }
        return stages
    }

    static func rfd3Stages(_ request: Binding<RFD3Request>, imported: DesignSearchPolicy? = nil,
                           openSearch: ((DesignSearchPolicy?) -> Void)? = nil) -> [Stage] {
        let value = request.wrappedValue
        let partial = value.designMode == .partialDiffusion
        let preserve = partial && value.preservePartialSequence
        let ligand = value.targetKind == .smallMolecule
        let sampling: [Choice] = [.init(key: "sample", title: "Fixed-backbone sampling")]
        let policies = partial ? sampling + [.init(key: "preserve", title: "Keep starting sequence")] : sampling
        var stages = [searchStage(selected: preserve ? "preserve" : "sample", choices: policies,
            detail: "Each generated backbone is used for one sequence-design pass. Sequences per backbone is set in the form.",
            imported: imported, openSearch: openSearch) {
                if partial { request.wrappedValue.preservePartialSequence = $0 == "preserve" }
            }]
        if imported != nil { return stages }
        if !preserve {
            stages.append(Stage(slot: .designer, selected: value.sequenceModel.rawValue,
                choices: value.targetKind.sequenceModels.map { .init(key: $0.rawValue, title: $0.label) }) {
                    if let model = RFD3SequenceModel(rawValue: $0) { request.wrappedValue.selectSequenceModel(model) }
                })
        }
        if ligand {
            let selected = value.nesso.enabled ? value.nesso.engine : value.verification.runAffinityHead ? "combined" : "confidence"
            stages.append(Stage(slot: .objective, selected: selected,
                choices: [.init(key: "combined", title: "Boltz affinity + ligand confidence"),
                          .init(key: "confidence", title: "Boltz ligand confidence"),
                          .init(key: "nesso", title: "NESSO screening"),
                          .init(key: "psichic", title: "PSICHIC screening")]) { key in
                    var next = request.wrappedValue
                    next.nesso.enabled = key == "nesso" || key == "psichic"
                    if next.nesso.enabled { next.nesso.engine = key }
                    else { next.verification.runAffinityHead = key == "combined" }
                    request.wrappedValue = next
                })
        }
        if ligand && value.nesso.enabled {
            stages.append(Stage(slot: .predictor, selected: value.nesso.predictor.rawValue,
                choices: LigandNessoOptions.predictors.map { .init(key: $0.rawValue, title: $0.label) },
                detail: "Fold the sequences advanced by the selected screen.") {
                    if let predictor = Predictor(rawValue: $0) { request.wrappedValue.nesso.predictor = predictor }
                })
            if value.nesso.predictor == .intellifold {
                stages.append(checkpoint(value.nesso.intellifoldModel) { request.wrappedValue.nesso.intellifoldModel = $0 })
            }
            return stages
        }
        let extra = value.verification.effectiveExtraPredictors(for: value.targetKind)
        // Boltz is always included for standard ligand assessment.
        let active = Set(extra.map(\.rawValue) + (ligand ? [Predictor.boltz.rawValue] : []))
        let choices = (ligand ? [Predictor.boltz] : []) + value.verificationPredictorChoices
        stages.append(Stage(slot: .predictor, selected: "", choices: choices.map { .init(key: $0.rawValue, title: $0.label) },
            activeKeys: active, detail: ligand ? "Boltz is included. Click additional engines to toggle them." : "Select one or more independent verification engines.") { key in
                guard let predictor = Predictor(rawValue: key), !ligand || predictor != .boltz else { return }
                let current = request.wrappedValue.verification.effectiveExtraPredictors(for: request.wrappedValue.targetKind)
                request.wrappedValue.setVerificationPredictor(predictor, selected: !current.contains(predictor.checkingVariant))
            })
        if extra.contains(.intellifold) {
            stages.append(checkpoint(value.verification.intellifoldModel) { request.wrappedValue.verification.intellifoldModel = $0 })
        }
        stages.append(Stage(slot: .apo, selected: value.verification.runApoCheck ? "yes" : "no",
            choices: [.init(key: "yes", title: "Fold binder alone"), .init(key: "no", title: "Complex only")]) {
                request.wrappedValue.verification.runApoCheck = $0 == "yes"
            })
        return stages
    }

    static func hunterStages(_ request: Binding<DesignRequest>, lockRFD3Start: Bool = false,
                             offerRFD3Start: Bool = false, imported: DesignSearchPolicy? = nil,
                             openSearch: ((DesignSearchPolicy?) -> Void)? = nil) -> [Stage] {
        let value = request.wrappedValue
        var startingChoices: [Choice] = [.init(key: "same", title: "Same as refinement")]
        if !value.usesNativeRegions {
            if value.selectedDesignEngines.contains(where: { !value.initializationEngineChoices.contains($0) }) {
                startingChoices.removeAll()
            }
            startingChoices += value.initializationEngineChoices.map { .init(key: $0.rawValue, title: $0.label) }
        }
        if !value.usesNativeRegions && value.designType != .nanobody && (offerRFD3Start || lockRFD3Start || value.initializationMethod == "rfd3") {
            startingChoices.append(.init(key: "rfd3", title: "RFdiffusion3"))
        }
        if lockRFD3Start { startingChoices = startingChoices.filter { $0.key == "rfd3" } }
        let starting = value.initializationMethod == "hallucination" ? value.startingEngine.rawValue : value.initializationMethod ?? "same"
        var stages = [Stage(slot: .initializer, selected: starting, choices: startingChoices,
            detail: "Choose a separate X-token starting engine to make complete-sequence refiners available.") { key in
                var next = request.wrappedValue
                if key == "same" || key == "rfd3" { next.initializationMethod = key == "same" ? nil : key }
                else if let engine = DesignEngine(rawValue: key) {
                    next.initializationMethod = "hallucination"
                    next.initializationEngine = engine
                }
                next.reconcilePredictors()
                request.wrappedValue = next
            },
            searchStage(selected: value.numCycles == 1 ? "single" : "iterative",
                choices: [.init(key: "single", title: "One refinement cycle"),
                          .init(key: "iterative", title: "Iterative refinement")],
                detail: "Protein Hunter advances a single sequence per trajectory each cycle. Set the exact cycle count in the form.",
                imported: imported, openSearch: openSearch) {
                    if $0 == "single" { request.wrappedValue.numCycles = 1 }
                    else if request.wrappedValue.numCycles < 2 { request.wrappedValue.numCycles = DesignRequest().numCycles }
                },
            Stage(slot: .designer, selected: value.designer.rawValue,
                choices: value.allowedDesigners.map { .init(key: $0.rawValue, title: $0.label) }) {
                    if let designer = SequenceDesigner(rawValue: $0) { request.wrappedValue.designer = designer }
                }]
        if imported != nil { return stages.filter { $0.slot == .policy } }
        let refiners = DesignEngine.choices.filter { value.refinementPredictorChoices.contains($0.predictor) }
        let selected = value.selectedDesignEngines
        stages.append(Stage(slot: .refinement, selected: "", choices: (refiners + selected.filter { !refiners.contains($0) })
            .map { .init(key: $0.rawValue, title: $0.label) }, activeKeys: Set(selected.map(\.rawValue)),
            detail: "Each selected engine runs a separate refinement campaign.") { key in
                guard let engine = DesignEngine(rawValue: key) else { return }
                request.wrappedValue.setDesignEngine(engine, selected: !request.wrappedValue.selectedDesignEngines.contains(engine))
            })
        let checkers = value.effectivePostPredictors
        if !value.independentCheckChoices.isEmpty {
            stages.append(Stage(slot: .checks, selected: "", choices: value.independentCheckChoices.map { .init(key: $0.rawValue, title: $0.label) },
                activeKeys: Set(checkers.map(\.rawValue)), detail: "These predictors independently refold the requested checkpoints.") { key in
                    guard let predictor = Predictor(rawValue: key) else { return }
                    request.wrappedValue.setIndependentCheck(predictor, selected: !request.wrappedValue.effectivePostPredictors.contains(predictor))
                })
        }
        if !checkers.isEmpty {
            stages.append(Stage(slot: .checkpoint, selected: value.postCheckScope.rawValue,
                choices: [.init(key: PostCheckScope.finalCycle.rawValue, title: "Final cycle"),
                          .init(key: PostCheckScope.allCycles.rawValue, title: "All design cycles")]) {
                    if let scope = PostCheckScope(rawValue: $0) { request.wrappedValue.postCheckScope = scope }
                })
            if checkers.contains(.intellifold) {
                stages.append(checkpoint(value.intellifoldModel ?? .v2flash) { request.wrappedValue.setIndependentIntelliFoldModel($0) })
            }
            if value.designType != .monomer {
                stages.append(Stage(slot: .apo, selected: value.postRunBinderAlone ? "yes" : "no",
                    choices: [.init(key: "yes", title: "Fold binder alone"), .init(key: "no", title: "Complex only")]) {
                        request.wrappedValue.postRunBinderAlone = $0 == "yes"
                    })
            }
        }
        if value.targetKind == .ligand {
            stages.append(Stage(slot: .screen, selected: value.nesso.enabled ? value.nesso.engine : "off",
                choices: [.init(key: "off", title: "Off"), .init(key: "nesso", title: "NESSO"),
                          .init(key: "psichic", title: "PSICHIC")],
                detail: "This optional screen shortlists sequences after each refinement campaign.") { key in
                    var next = request.wrappedValue.nesso
                    next.enabled = key != "off"
                    if next.enabled { next.engine = key }
                    request.wrappedValue.nesso = next
                })
            if value.nesso.enabled {
                stages.append(Stage(slot: .shortlistPredictor, selected: value.nesso.predictor.rawValue,
                    choices: LigandNessoOptions.predictors.map { .init(key: $0.rawValue, title: $0.label) }) {
                        if let predictor = Predictor(rawValue: $0) { request.wrappedValue.nesso.predictor = predictor }
                    })
                if value.nesso.predictor == .intellifold {
                    stages.append(checkpoint(value.nesso.intellifoldModel, slot: .shortlistCheckpoint) {
                        request.wrappedValue.nesso.intellifoldModel = $0
                    })
                }
            }
        }
        return stages
    }

    static let niseFinalPredictors: [Predictor] = [.esmfold2Fast, .esmfold2Full, .esmfold2_600]

    private static func searchStage(selected: String, choices: [Choice], detail: String,
                                    imported: DesignSearchPolicy?, openSearch: ((DesignSearchPolicy?) -> Void)?,
                                    apply: @escaping (String) -> Void) -> Stage {
        let searchChoices = openSearch == nil ? [] : StructureSearchSetup.policies.map {
            Choice(key: $0.rawValue, title: "\($0.label) from structures")
        }
        return Stage(slot: .policy, selected: imported?.rawValue ?? selected, choices: choices + searchChoices,
            detail: imported == nil ? detail : "Use completed starting complexes for the selected search.") { key in
                if let policy = StructureSearchSetup.policies.first(where: { $0.rawValue == key }) {
                    openSearch?(policy)
                } else {
                    openSearch?(nil)
                    apply(key)
                }
            }
    }

    static func niseStages(_ request: Binding<NISERequest>, imported: Bool = false) -> [Stage] {
        let value = request.wrappedValue
        var stages: [Stage] = []
        if !imported {
            stages.append(Stage(slot: .initializer, selected: value.backbone_method,
                choices: [.init(key: "protein-hunter", title: "Boltz X-token hallucination"),
                          .init(key: "rfdiffusion3", title: "RFdiffusion3")]) {
                    request.wrappedValue.backbone_method = $0
                })
        }
        let maximumBeam = min(64, value.nise_seqs, value.first_cycle_seqs,
                              value.usesNesso ? value.nesso_top_k : 64,
                              value.adaptive_proposals ? value.initial_proposals : 64)
        let minimumBeam = (value.partial_noising ? value.noise_advance : 0) + 1
        let widths = Set([1, 2, 3, 4, 8, 16, value.beam]).sorted().filter { $0 >= minimumBeam && $0 <= maximumBeam }
        stages.append(Stage(slot: .policy, selected: String(value.beam),
            choices: widths.map { .init(key: String($0), title: $0 == 1 ? "One survivor" : "Beam width \($0)") },
            detail: "Choose the number of surviving parents per trajectory. Proposal and cycle budgets are set in the form.") {
                if let width = Int($0) { request.wrappedValue.beam = width }
            })
        stages.append(Stage(slot: .designer, selected: "lasermpnn",
            choices: [.init(key: "lasermpnn", title: "LASErMPNN")], detail: "NISE uses LASErMPNN for sequence proposals.") { _ in })
        stages.append(Stage(slot: .objective, selected: value.usesScreeningObjective ? value.screening_engine : "boltz",
            choices: [.init(key: "boltz", title: "Boltz affinity + ligand confidence"),
                      .init(key: "nesso", title: "NESSO objective"), .init(key: "psichic", title: "PSICHIC objective")]) { key in
                var next = request.wrappedValue
                if key == "boltz" {
                    next.scoring_mode = "boltz"
                    next.folding_engine = "boltz"
                    if next.resident_workers == 0 { next.resident_workers = 1 }
                } else {
                    next.screening_engine = key
                    next.enableScreeningObjective()
                }
                request.wrappedValue = next
            })
        let folds: [Choice] = [.init(key: "boltz", title: "Boltz-2"),
            .init(key: "esmfold2-full-mlx", title: "ESMFold2 Full"), .init(key: "esmfold2-fast-mlx", title: "ESMFold2 Fast"),
            .init(key: "esmfold2-600-mlx", title: "ESMFold2 Fast 600M")]
        stages.append(Stage(slot: .predictor, selected: value.folding_engine,
            choices: value.usesScreeningObjective ? folds : [folds[0]]) { key in
                var next = request.wrappedValue
                next.folding_engine = key
                next.resident_workers = key == "boltz" ? max(1, next.resident_workers) : 0
                request.wrappedValue = next
            })
        stages.append(Stage(slot: .checks, selected: "", choices: niseFinalPredictors.map { .init(key: $0.runnerValue, title: $0.label) },
            activeKeys: Set(value.final_predictors), detail: "Refold completed designs with the ligand present.") { key in
                var next = request.wrappedValue.final_predictors
                if next.contains(key) { next.removeAll { $0 == key } }
                else { next.append(key) }
                request.wrappedValue.final_predictors = next
            })
        stages.append(Stage(slot: .apo, selected: value.preorganisation ? "yes" : "no",
            choices: [.init(key: "yes", title: "Check pocket without ligand"), .init(key: "no", title: "Off")]) {
                request.wrappedValue.preorganisation = $0 == "yes"
            })
        return stages
    }

    private static func checkpoint(_ model: IntelliFoldModel, slot: Slot = .checkModel, apply: @escaping (IntelliFoldModel) -> Void) -> Stage {
        Stage(slot: slot, selected: model.rawValue,
              choices: IntelliFoldModel.allCases.map { .init(key: $0.rawValue, title: $0.label) }) {
            if let next = IntelliFoldModel(rawValue: $0) { apply(next) }
        }
    }
}
