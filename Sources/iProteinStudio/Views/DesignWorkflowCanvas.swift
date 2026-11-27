import SwiftUI

/// Each slot has typed choices. The graph edits the existing request rather
/// than generating commands or a second executable workflow format.
struct DesignWorkflowCanvas: View {
    enum Slot: String, Hashable {
        case generator = "Starting method"
        case initializer = "Starting engine"
        case treatment = "Operation"
        case target = "Target type"
        case policy = "Search method"
        case designer = "Sequence designer"
        case predictor = "Structure assessment"
        case refinement = "Refinement engines"
        case checks = "Independent checks"
        case checkpoint = "Check checkpoints"
        case checkModel = "Checker checkpoint"
        case motifInput = "Motif input"
        case assessmentMode = "Motif assessment"
        case screen = "Sequence screen"
        case shortlistPredictor = "Shortlist predictor"
        case shortlistCheckpoint = "Shortlist checkpoint"
        case apo = "Apo check"
        case objective = "Selection metric"

        var icon: String {
            switch self {
            case .generator, .initializer: return "wand.and.stars"
            case .treatment: return "slider.horizontal.3"
            case .target, .motifInput: return "target"
            case .policy: return "arrow.triangle.branch"
            case .designer: return "textformat"
            case .predictor, .refinement, .shortlistPredictor: return "cube.transparent"
            case .checks, .checkpoint, .checkModel, .assessmentMode, .shortlistCheckpoint, .apo: return "checkmark.seal"
            case .objective, .screen: return "line.3.horizontal.decrease"
            }
        }
    }

    struct Choice: Identifiable {
        let key: String
        let title: String
        var id: String { key }
    }

    struct Stage: Identifiable {
        let slot: Slot
        let selected: String
        let choices: [Choice]
        var activeKeys: Set<String>? = nil
        var detail: String? = nil
        let apply: (String) -> Void
        var id: Slot { slot }

        func isSelected(_ key: String) -> Bool { activeKeys?.contains(key) ?? (selected == key) }
        var summary: String {
            if let activeKeys {
                if activeKeys.isEmpty { return "None selected" }
                if activeKeys.count > 1 { return "\(activeKeys.count) selected" }
                return choices.first { activeKeys.contains($0.key) }?.title ?? selected
            }
            return choices.first { $0.key == selected }?.title ?? selected
        }
    }

    var prefix: [Stage] = []
    var request: Binding<RFD4Request>? = nil
    var motifInputStage: Stage? = nil
    @State private var editSlot: Slot?
    @State private var stageFrames: [Slot: CGRect] = [:]
    @GestureState private var dragPreview: DragPreview?
    @Namespace private var canvasCoordinates

    private struct DragPreview {
        let slot: Slot
        let title: String
        let location: CGPoint
    }

    private struct StageFrames: PreferenceKey {
        static let defaultValue: [Slot: CGRect] = [:]
        static func reduce(value: inout [Slot: CGRect], nextValue: () -> [Slot: CGRect]) {
            value.merge(nextValue()) { _, new in new }
        }
    }

    private var stages: [Stage] {
        guard let request else { return prefix }
        let value = request.wrappedValue
        if value.task == .motif || value.task == .annotated {
            return prefix + (motifInputStage.map { [$0] } ?? []) + Self.motifStages(request)
        }
        guard value.canSearch else { return prefix }
        var result = prefix
        let policy = value.native_search ? "rollout" : value.search == .native && value.assess_native ? "native-scored" : value.search.rawValue
        result.append(Stage(slot: .policy, selected: policy,
            choices: DesignSearchPolicy.allCases.map { Choice(key: $0.rawValue, title: $0.label) }
                + [Choice(key: "native-scored", title: "Generated sequence + scoring"),
                   Choice(key: "rollout", title: value.task == .ligand ? "Native rollout beam · Boltz" : "Native diffusion rollout beam")]) { key in
            var updated = request.wrappedValue
            updated.native_search = key == "rollout"
            updated.search = DesignSearchPolicy(rawValue: key) ?? .native
            updated.assess_native = key == "native-scored"
            if updated.native_search && updated.task == .ligand { updated.selectPredictor("boltz") }
            request.wrappedValue = updated
        })
        if value.search != .native && !value.native_search {
            result.append(Stage(slot: .designer, selected: value.sequence_model,
                                choices: value.availableSequenceDesigners.map { Choice(key: $0.id, title: $0.label) }) {
                request.wrappedValue.sequence_model = $0
            })
        }
        if value.needsPrediction {
            result.append(Stage(slot: .predictor, selected: value.predictor,
                                choices: value.availablePredictors.map { Choice(key: $0.rawValue, title: $0.label) }) {
                request.wrappedValue.selectPredictor($0)
            })
            result.append(Stage(slot: .objective, selected: value.selectedMetric,
                                choices: value.selectionMetrics.map { Choice(key: $0, title: RFD4Request.metricLabel($0)) }) {
                request.wrappedValue.selection_metric = $0
            })
        }
        return result
    }

    var body: some View {
        let available = stages
        let current = available.first { $0.slot == editSlot } ?? available.first
        VStack(alignment: .leading, spacing: 10) {
            Text("Select a stage, then click a choice or drag its handle onto the stage.").font(.callout)
            if available.isEmpty {
                Text("This operation uses its settings in the form.").foregroundStyle(.secondary)
            } else {
                ViewThatFits(in: .horizontal) {
                    HStack(spacing: 6) {
                        ForEach(available) { stage in
                            if stage.id != available.first?.id {
                                Image(systemName: "arrow.right").foregroundStyle(.secondary)
                                    .accessibilityHidden(true)
                            }
                            stageCard(stage, active: current?.id == stage.id)
                        }
                    }.padding(4).fixedSize(horizontal: true, vertical: false)
                    LazyVGrid(columns: [GridItem(.adaptive(minimum: 132), alignment: .leading)], alignment: .leading, spacing: 7) {
                        ForEach(available) { stage in stageCard(stage, active: current?.id == stage.id) }
                    }.padding(4)
                }
                if let current { palette(current) }
                if let value = request?.wrappedValue, value.canSearch, [.beam, .greedy, .iterative].contains(value.search) {
                    Label("Selected children feed the next cycle.", systemImage: "arrow.uturn.backward")
                        .font(.caption).foregroundStyle(.secondary)
                }
            }
        }
        .coordinateSpace(name: canvasCoordinates)
        .onPreferenceChange(StageFrames.self) { stageFrames = $0 }
        .overlay(alignment: .topLeading) {
            if let dragPreview {
                Text(dragPreview.title)
                    .font(.caption.weight(.medium))
                    .padding(.horizontal, 8).padding(.vertical, 5)
                    .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 6))
                    .position(x: dragPreview.location.x, y: dragPreview.location.y + 24)
                    .allowsHitTesting(false).accessibilityHidden(true)
            }
        }
        .accessibilityIdentifier("design-workflow-canvas")
    }

    private func stageCard(_ stage: Stage, active: Bool) -> some View {
        Button { editSlot = stage.slot } label: {
            VStack(alignment: .leading, spacing: 5) {
                Label(stage.slot.rawValue, systemImage: stage.slot.icon).font(.caption)
                    .foregroundStyle(.secondary)
                Text(stage.summary)
                    .font(.callout.weight(.semibold)).lineLimit(2)
            }
            .padding(9)
            .frame(width: 132, height: 66, alignment: .leading)
            .background(.background, in: RoundedRectangle(cornerRadius: 8))
            .overlay {
                let overStage = dragPreview.map { $0.slot == stage.slot && stageFrames[stage.slot]?.contains($0.location) == true } ?? false
                RoundedRectangle(cornerRadius: 8)
                    .strokeBorder(active || overStage ? Color.accentColor : Color.secondary.opacity(0.3), lineWidth: overStage ? 2 : 1)
            }
        }
        .buttonStyle(.plain)
        .accessibilityIdentifier("workflow-slot-\(stage.slot)")
        .accessibilityHint("Choose this stage to see its compatible options.")
        .background {
            GeometryReader { geometry in
                Color.clear.preference(key: StageFrames.self,
                                       value: [stage.slot: geometry.frame(in: .named(canvasCoordinates))])
            }
        }
    }

    private func palette(_ stage: Stage) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(stage.slot.rawValue).font(.headline)
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 148), alignment: .leading)], alignment: .leading, spacing: 5) {
                ForEach(stage.choices) { choice in
                    HStack(spacing: 4) {
                        Image(systemName: stage.isSelected(choice.key) ? "checkmark.circle.fill" : "line.3.horizontal")
                            .foregroundStyle(stage.isSelected(choice.key) ? Color.accentColor : Color.secondary)
                            .frame(width: 22, height: 26).contentShape(Rectangle())
                            .gesture(DragGesture(minimumDistance: 3, coordinateSpace: .named(canvasCoordinates))
                                .updating($dragPreview) { value, state, _ in
                                    state = DragPreview(slot: stage.slot, title: choice.title, location: value.location)
                                }
                                .onEnded { value in
                                    guard stageFrames[stage.slot]?.contains(value.location) == true else { return }
                                    stage.apply(choice.key)
                                })
                            .help("Drag \(choice.title) onto \(stage.slot.rawValue)")
                            .accessibilityHidden(true)
                        Button { stage.apply(choice.key) } label: {
                            Text(choice.title).font(.callout).lineLimit(2)
                        }
                        .buttonStyle(.bordered)
                        .accessibilityHint("Apply to \(stage.slot.rawValue).")
                        .accessibilityAddTraits(stage.isSelected(choice.key) ? .isSelected : [])
                    }
                }
            }
            if let detail = stage.detail { Text(detail).font(.caption).foregroundStyle(.secondary) }
        }.padding(.horizontal, 4)
    }
}
