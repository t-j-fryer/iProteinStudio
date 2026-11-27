import SwiftUI

/// Summarises the recorded stages for one exact candidate. Unrecorded
/// decisions remain distinct from failed tests.
struct ResultDecisionEvidence: View {
    let candidate: ResultCandidate
    let familyItems: [StudioResultItem]
    let metric: StudioResultMetric.Kind?
    @State private var reference: StudioResultItem?

    private var design: StudioResultItem? { candidate.items.first { $0.stage == .design } }
    private var start: StudioResultItem? {
        familyItems.first { $0.stage == .startingStructure }
    }
    private var parent: StudioResultItem? {
        guard let id = design?.parentVariantID else { return nil }
        return familyItems.first { $0.variantID == id && $0.stage == .design }
            ?? (id == candidate.family ? start : nil)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Why this design?").font(.headline)
            LabeledContent("Starting family", value: candidate.family)
            if let cycle = candidate.cycle { LabeledContent("Cycle", value: String(cycle)) }
            if let parent = design?.parentVariantID { LabeledContent("Recorded parent", value: parent) }
            if let design {
                let label = design.selectionMetricKey.map(RFD4Request.metricLabel)
                let selection = design.selectionMetricKey.flatMap(selectionKind) ?? (label == nil ? metric : nil)
                if let selection, let score = design.metrics.first(where: { $0.kind == selection }).flatMap(ResultAnalysis.value) {
                    LabeledContent(label ?? selection.label,
                        value: score.formatted(.number.precision(.fractionLength(3))) + " · " + design.scoreSource)
                }
                if let retained = design.retainedForSearch {
                    LabeledContent("Search decision", value: retained ? "Retained" : "Discarded")
                }
            }
            ForEach(candidate.items.filter { $0.stage != .startingStructure }) { item in
                VStack(alignment: .leading, spacing: 3) {
                    LabeledContent(item.scoreSource + " · " + item.artifactRole.label,
                                   value: item.isHit.map { $0 ? "Recorded pass" : "Recorded fail" } ?? "Verdict unavailable")
                    if let ipSAE = item.metrics.first(where: { $0.kind == .ipsaeMinimum })?.value {
                        Text("ipSAE(min) " + ipSAE.formatted(.number.precision(.fractionLength(3)))).font(.caption)
                    }
                    ForEach(Array(item.failedFilters.enumerated()), id: \.offset) { _, reason in
                        Label(reason, systemImage: "xmark.circle").font(.caption)
                    }
                }
            }
            HStack {
                if let start { Button("Compare with start…") { reference = start }.disabled(design == nil) }
                if let parent, parent.id != start?.id {
                    Button("Compare with parent…") { reference = parent }.disabled(design == nil)
                }
            }
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .modifier(StudioSurface())
        .sheet(item: $reference) { reference in
            if let design { ResultStructureComparisonView(reference: reference, mobile: design) }
        }
    }

    private func selectionKind(_ key: String) -> StudioResultMetric.Kind? {
        switch key {
        case "ipsae_min": return .ipsaeMinimum
        case "iptm": return .iptm
        case "ptm": return .ptm
        case "complex_plddt": return .plddt
        case "pbind": return .bindingProbability
        case "ligand_plddt": return .ligandPLDDT
        case "pbind_ligand_plddt": return .boltzCombinedScore
        default: return nil
        }
    }
}
