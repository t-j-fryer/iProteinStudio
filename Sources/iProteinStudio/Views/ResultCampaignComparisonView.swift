import CryptoKit
import SwiftUI

struct ResultCampaignComparisonView: View {
    struct Run: Identifiable, Hashable {
        let root: URL
        let title: String
        var id: String { root.standardizedFileURL.path }
    }

    private struct Cohort {
        let run: Run
        let method: String
        let scope: Scope
        let hours: Double?
        let observations: [Observation]
    }

    private struct Scope: Equatable {
        let predictor: String
        let target: [String: String]
        let hotspots: Set<String>
    }

    private struct Observation {
        let family: String
        let sequence: String
        let score: Double
    }

    let current: Run
    let available: [Run]
    @Environment(\.dismiss) private var dismiss
    @State private var selected: Set<String> = []
    @State private var cohorts: [Cohort] = []
    @State private var cutoff = 0.5
    @State private var message: String?
    @State private var busy = false
    @State private var task: Task<Void, Never>?

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("Compare campaigns").font(.title2.bold())
                Spacer()
                Button("Done") { dismiss() }.keyboardShortcut(.cancelAction)
            }
            Text("Compare saved RFD4 protein designs at a common ipSAE(min) threshold. Choose runs with the same target sequences, hotspot specification and assessment engine.")
                .font(.callout).foregroundStyle(.secondary)
            HSplitView {
                ScrollView {
                    VStack(alignment: .leading, spacing: 10) {
                        Label(current.title, systemImage: "checkmark.circle.fill").font(.headline)
                        ForEach(available) { run in
                            Toggle(run.title, isOn: Binding(get: { selected.contains(run.id) }, set: { enabled in
                                if enabled { selected.insert(run.id) } else { selected.remove(run.id) }
                            })).disabled(!selected.contains(run.id) && selected.count >= 2)
                        }
                    }.padding(7).frame(maxWidth: .infinity, alignment: .leading)
                }.frame(minWidth: 213, idealWidth: 255)
                VStack(alignment: .leading, spacing: 10) {
                    HStack {
                        Picker("ipSAE(min)", selection: $cutoff) {
                            Text("≥ 0.50").tag(0.5)
                            Text("≥ 0.65").tag(0.65)
                            Text("≥ 0.80").tag(0.8)
                        }.pickerStyle(.segmented)
                        Button("Compare", action: load).buttonStyle(.borderedProminent)
                            .disabled(selected.isEmpty || busy)
                    }
                    if busy { ProgressView("Reading saved results…") }
                    if let message { Text(message).font(.callout).foregroundStyle(.secondary) }
                    if !cohorts.isEmpty { resultTable }
                    Spacer()
                }.padding(.leading, 10).frame(minWidth: 510, maxWidth: .infinity)
            }
            Text("The screen uses recorded ipSAE only. Counts deduplicate sequences within each run. Hourly rates use sealed active-time accounting when available. Missing timing stays unavailable.")
                .font(.caption).foregroundStyle(.secondary)
        }
        .padding(20).frame(width: 850, height: 470)
        .onChange(of: selected) { _, _ in task?.cancel(); cohorts = []; message = nil; busy = false }
        .onDisappear { task?.cancel() }
    }

    private var resultTable: some View {
        Grid(alignment: .leading, horizontalSpacing: 14, verticalSpacing: 12) {
            GridRow {
                Text("Campaign")
                Text("Sequences / h").help("Unique qualifying sequences per active hour")
                Text("Families / h").help("Qualifying starting families per active hour")
            }.font(.caption.weight(.semibold)).foregroundStyle(.secondary)
            ForEach(cohorts, id: \.run.id) { cohort in
                let passing = cohort.observations.filter { $0.score >= cutoff }
                GridRow {
                    VStack(alignment: .leading, spacing: 3) {
                        Text(cohort.run.title).lineLimit(2)
                        Text(cohort.method + " · \(cohort.observations.count) scored")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    rate(Set(passing.map(\.sequence)).count, hours: cohort.hours)
                    rate(Set(passing.map(\.family)).count, hours: cohort.hours)
                }
            }
        }
    }

    private func rate(_ count: Int, hours: Double?) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(hours.map { (Double(count) / $0).formatted(.number.precision(.fractionLength(1))) } ?? "Unavailable")
                .monospacedDigit()
            Text(hours.map { "\(count) / \($0.formatted(.number.precision(.fractionLength(2)))) h" } ?? "\(count) qualifying")
                .font(.caption).foregroundStyle(.secondary)
        }
    }

    private func load() {
        let runs = [current] + available.filter { selected.contains($0.id) }
        busy = true
        task = Task {
            do {
                let worker = Task.detached(priority: .utility) {
                    try runs.map { run in
                        try Task.checkCancellation()
                        return try Self.cohort(run)
                    }
                }
                let found = try await withTaskCancellationHandler { try await worker.value } onCancel: { worker.cancel() }
                guard !Task.isCancelled else { return }
                guard let first = found.first, found.allSatisfy({ $0.scope == first.scope }) else {
                    throw CocoaError(.fileReadCorruptFile, userInfo: [NSLocalizedDescriptionKey: "The selected runs use different targets, hotspots or assessment engines."])
                }
                cohorts = found
                message = first.scope.predictor + " · design-stage predictions"
            } catch {
                guard !Task.isCancelled else { return }
                cohorts = []
                message = error.localizedDescription
            }
            busy = false
        }
    }

    nonisolated private static func cohort(_ run: Run) throws -> Cohort {
        func json(_ name: String) -> [String: Any]? {
            guard let bytes = try? Data(contentsOf: run.root.appendingPathComponent(name)) else { return nil }
            return (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any]
        }
        func issue(_ text: String) -> CocoaError {
            CocoaError(.fileReadCorruptFile, userInfo: [NSLocalizedDescriptionKey: run.title + " · " + text])
        }
        guard json("search_completed.json") != nil || json("budget_result.json") != nil,
              let config = json("rfd4_config.json"), let settings = config["settings"] as? [String: Any],
              let task = settings["task"] as? String, ["protein", "nanobody"].contains(task),
              let target = config["target_sequences"] as? [String: String], !target.isEmpty,
              let predictor = settings["predictor"] as? String,
              let method = settings["search"] as? String, settings["native_search"] as? Bool != true else {
            throw issue("A completed protein campaign with saved inputs and predictions is required.")
        }
        let items = RunResultsLoader.load(root: run.root, workflow: .rfd4)
        let observations = items.compactMap { item -> Observation? in
            guard item.stage == .design, item.artifactRole == .designedComplex,
                  let sequence = item.sequence, !sequence.isEmpty,
                  let score = item.metrics.first(where: { $0.kind == .ipsaeMinimum }).flatMap(ResultAnalysis.value)
            else { return nil }
            return Observation(family: item.groupID, sequence: sequence, score: score)
        }
        guard !observations.isEmpty else { throw issue("No sequence-linked design-stage ipSAE measurements.") }
        let hotspotIDs = Set((settings["hotspots"] as? [Int] ?? []).map(String.init) + (settings["hotspot_residues"] as? [String] ?? []))
        let scope = Scope(predictor: predictor, target: target, hotspots: hotspotIDs)
        let url = run.root.appendingPathComponent("active_time.json").resolvingSymlinksInPath()
        let receipts = json("completed.json")?["files"] as? [String: String]
        var hours: Double?
        if url.deletingLastPathComponent() == run.root.resolvingSymlinksInPath(),
           let expected = receipts?[url.path], let bytes = try? Data(contentsOf: url),
           SHA256.hash(data: bytes).map({ String(format: "%02x", $0) }).joined() == expected,
           let record = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
           let seconds = record["active_seconds"] as? Double, seconds.isFinite, seconds > 0 {
            hours = seconds / 3600
        }
        return Cohort(run: run, method: method.capitalized, scope: scope, hours: hours, observations: observations)
    }
}
