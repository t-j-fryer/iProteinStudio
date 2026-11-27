import Foundation
import Combine

/// Prepared off the UI actor once for each changed selection of result records.
struct ResultOverviewIndex {
    var groups: [StudioResultGroup] = []
    var distributions: [StudioResultMetric.Kind: [Double]] = [:]
    var medians: [StudioResultMetric.Kind: [ResultAnalysis.CycleMedian]] = [:]
    var defaultMetric: StudioResultMetric.Kind?

    init(items: [StudioResultItem] = [], includeScores: Bool = true) {
        groups = RunResultsLoader.groups(from: items)
        guard includeScores else { return }
        defaultMetric = ResultAnalysis.defaultMetric(in: items)
        for candidate in ResultAnalysis.candidates(in: groups) {
            if Task.isCancelled { return }
            for kind in candidate.metricKinds {
                if let value = candidate.metric(kind) { distributions[kind, default: []].append(value) }
            }
        }
        for kind in distributions.keys {
            if Task.isCancelled { return }
            medians[kind] = ResultAnalysis.cycleMedians(items: items, metric: kind)
        }
    }
}

@MainActor
final class ResultOverviewModel: ObservableObject {
    @Published private(set) var index = ResultOverviewIndex()
    private var task: Task<Void, Never>?
    private var generation = 0

    func update(_ items: [StudioResultItem], includeScores: Bool = true) {
        generation += 1
        let expected = generation
        task?.cancel()
        task = Task { [weak self] in
            let worker = Task.detached(priority: .userInitiated) { ResultOverviewIndex(items: items, includeScores: includeScores) }
            let next = await withTaskCancellationHandler { await worker.value } onCancel: { worker.cancel() }
            guard !Task.isCancelled, let self, self.generation == expected else { return }
            self.index = next
        }
    }

    deinit { task?.cancel() }
}

struct ResultReviewIndex {
    var source: [StudioResultItem] = []
    var candidates: [ResultCandidate] = []
    var progressionSource: [StudioResultItem] = []
    var itemsByBackbone: [String: [StudioResultItem]] = [:]
    var metrics: [StudioResultMetric.Kind] = []
    var preferred: StudioResultMetric.Kind?

    init(items: [StudioResultItem] = []) {
        source = items
        progressionSource = items
        itemsByBackbone = Dictionary(grouping: items, by: \.groupID)
        candidates = ResultAnalysis.candidates(from: items)
        let available = candidates.reduce(into: Set<StudioResultMetric.Kind>()) { $0.formUnion($1.metricKinds) }
        metrics = StudioResultMetric.Kind.allCases.filter { available.contains($0) }
        preferred = ResultAnalysis.defaultMetric(in: items)
    }
}

struct ResultHitMatches {
    let shown: [ResultCandidate]
    let backbones: [ResultBackboneGroup]
    let backbonePositions: [String: Int]
    let designPositions: [String: Int]
    let childPositions: [String: Int]

    init(_ shown: [ResultCandidate] = []) {
        self.shown = shown
        backbones = ResultBackboneGroup.grouping(shown)
        backbonePositions = Dictionary(uniqueKeysWithValues: backbones.enumerated().map { ($0.element.id, $0.offset) })
        designPositions = Dictionary(uniqueKeysWithValues: shown.enumerated().map { ($0.element.id, $0.offset) })
        childPositions = Dictionary(uniqueKeysWithValues: backbones.flatMap { backbone in
            backbone.matches.enumerated().map { ($0.element.id, $0.offset) }
        })
    }

    func design(_ id: String?) -> ResultCandidate? {
        guard let id, let position = designPositions[id] else { return nil }
        return shown[position]
    }

    func backbone(_ id: String) -> ResultBackboneGroup? {
        backbonePositions[id].map { backbones[$0] }
    }
}

@MainActor
final class ResultHitReviewModel: ObservableObject {
    private struct Snapshot {
        let index: ResultReviewIndex
        let matches: ResultHitMatches
    }

    @Published private var snapshot = Snapshot(index: ResultReviewIndex(), matches: ResultHitMatches())
    var index: ResultReviewIndex { snapshot.index }
    var matches: ResultHitMatches { snapshot.matches }
    var shown: [ResultCandidate] { matches.shown }
    @Published private(set) var revision = 0
    @Published private(set) var busy = false
    private var task: Task<Void, Never>?
    private var generation = 0

    func update(items: [StudioResultItem], policy: ResultHitPolicy, preferred: StudioResultMetric.Kind?,
                spatialRows: [String: ResultSpatialRow] = [:], progressionItems: [StudioResultItem]? = nil) {
        generation += 1
        let expected = generation
        let cached = index
        task?.cancel()
        busy = true
        task = Task { [weak self] in
            let worker = Task.detached(priority: .userInitiated) {
                var index = cached.source == items ? cached : ResultReviewIndex(items: items)
                let progressionSource = progressionItems ?? items
                if index.progressionSource != progressionSource {
                    index.progressionSource = progressionSource
                    index.itemsByBackbone = Dictionary(grouping: progressionSource, by: \.groupID)
                }
                // Only candidates with supplemental data can change here.
                if !spatialRows.isEmpty || index.candidates.contains(where: { $0.spatial != nil }) {
                    let key = policy.spatial?.digest
                    index.candidates = index.candidates.map { candidate in
                        var valid: ResultSpatialRow?
                        if let row = spatialRows[candidate.id], row.policy_sha256 == key,
                           let source = candidate.analysisSource, source.id == row.source_item_id,
                           source.structureURL.path == row.source, source.coordinateStamp == row.source_stamp,
                           ResultFileStamp.read(source.structureURL) == row.source_stamp { valid = row }
                        if valid == candidate.spatial { return candidate }
                        return ResultCandidate(id: candidate.id, name: candidate.name, family: candidate.family, cycle: candidate.cycle,
                            sequence: candidate.sequence, savedHit: candidate.savedHit, items: candidate.items, group: candidate.group, spatial: valid)
                    }
                    let available = index.candidates.reduce(into: Set<StudioResultMetric.Kind>()) { $0.formUnion($1.metricKinds) }
                    index.metrics = StudioResultMetric.Kind.allCases.filter { available.contains($0) }
                }
                let shown = policy.select(index.candidates, defaultMetric: preferred ?? index.preferred)
                return Snapshot(index: index, matches: ResultHitMatches(shown))
            }
            let next = await withTaskCancellationHandler { await worker.value } onCancel: { worker.cancel() }
            guard !Task.isCancelled, let self, self.generation == expected else { return }
            self.snapshot = next
            self.revision = expected
            self.busy = false
        }
    }

    deinit { task?.cancel() }
}
