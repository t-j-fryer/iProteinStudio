import Foundation

/// Read-only analysis units. A cycle/derivative receives one row, with its own
/// associated assessments. Original hit verdicts and structures are immutable.
struct ResultCandidate: Identifiable {
    let id: String
    let name: String
    let family: String
    let cycle: Int?
    let sequence: String?
    let savedHit: Bool?
    let items: [StudioResultItem]
    let group: StudioResultGroup
    let spatial: ResultSpatialRow?

    private let scores: [StudioResultMetric.Kind: Double]
    private let scoreOrigins: [StudioResultMetric.Kind: String]
    var metricKinds: Set<StudioResultMetric.Kind> { Set(scores.keys) }

    init(id: String, name: String, family: String, cycle: Int?, sequence: String?,
         savedHit: Bool?, items: [StudioResultItem], group: StudioResultGroup, spatial: ResultSpatialRow? = nil) {
        self.id = id; self.name = name; self.family = family; self.cycle = cycle
        self.sequence = sequence; self.savedHit = savedHit; self.items = items; self.group = group
        let priority: [StudioResultArtifactRole] = [.complexReprediction, .designedComplex, .generatedBackbone, .prediction, .binderAlone, .startingStructure]
        let ordered = items.sorted {
            let a = priority.firstIndex(of: $0.artifactRole) ?? 99
            let b = priority.firstIndex(of: $1.artifactRole) ?? 99
            return a == b ? $0.id < $1.id : a < b
        }
        var values: [StudioResultMetric.Kind: Double] = [:]
        var origins: [StudioResultMetric.Kind: String] = [:]
        for item in ordered {
            for metric in item.metrics where values[metric.kind] == nil {
                if let value = ResultAnalysis.value(metric) {
                    values[metric.kind] = value
                    origins[metric.kind] = item.scoreSource + " · " + item.artifactRole.label
                }
            }
        }
        self.spatial = spatial
        if let spatial {
            values.merge(spatial.scores) { _, new in new }
            for kind in spatial.scores.keys { origins[kind] = "Spatial measurement · exact pose" }
        }
        scores = values
        scoreOrigins = origins
    }

    var analysisSource: StudioResultItem? {
        let roles: [StudioResultArtifactRole] = [.complexReprediction, .designedComplex, .generatedBackbone, .prediction]
        return items.filter { roles.contains($0.artifactRole) }.sorted {
            let a = roles.firstIndex(of: $0.artifactRole)!, b = roles.firstIndex(of: $1.artifactRole)!
            return a == b ? $0.id < $1.id : a < b
        }.first
    }

    func metric(_ kind: StudioResultMetric.Kind) -> Double? { scores[kind] }
    func scoreOrigin(_ kind: StudioResultMetric.Kind) -> String? { scoreOrigins[kind] }
}

enum ResultAnalysis {
    static func value(_ metric: StudioResultMetric) -> Double? {
        guard metric.value.isFinite else { return nil }
        switch metric.kind {
        case .plddt, .binderPLDDT: return metric.value <= 1.000001 ? metric.value * 100 : metric.value
        case .pocketFractionWithinCutoff: return metric.value * 100
        default: return metric.value
        }
    }

    static func defaultMetric(in items: [StudioResultItem]) -> StudioResultMetric.Kind? {
        if items.contains(where: \.smallMoleculeDesign) { return .boltzCombinedScore }
        let order: [StudioResultMetric.Kind] = [.ipsaeMinimum, .iptm, .ptm, .plddt]
        return order.first { kind in items.contains { $0.metrics.contains { $0.kind == kind && $0.value.isFinite } } }
            ?? items.flatMap(\.metrics).first { $0.value.isFinite }?.kind
    }

    static func candidates(from items: [StudioResultItem]) -> [ResultCandidate] {
        let groups = Dictionary(grouping: items, by: \.groupID).map { id, members in
            StudioResultGroup(id: id, title: members.first?.groupTitle ?? id, items: members)
        }
        return candidates(in: groups)
    }

    static func candidates(in groups: [StudioResultGroup]) -> [ResultCandidate] {
        groups.flatMap { group -> [ResultCandidate] in
            if Task.isCancelled { return [] }
            let variants = group.variants
            let primary = variants.isEmpty ? [] : group.primaryItems
            let units: [(String, String, [StudioResultItem])] = variants.isEmpty
                ? [(group.id, group.title, group.items)]
                : variants.map { ($0.id, group.title + " · " + $0.title, $0.items) }
            return units.compactMap { variant, name, members in
                let eligible = members.filter { $0.stage != .startingStructure }
                guard !eligible.isEmpty, eligible.contains(where: { $0.isHit == true || !$0.metrics.isEmpty }) else { return nil }
                let design = eligible.sorted {
                    let a = $0.artifactRole == .designedComplex ? 0 : 1
                    let b = $1.artifactRole == .designedComplex ? 0 : 1
                    return a == b ? $0.id < $1.id : a < b
                }
                let verdicts = eligible.compactMap(\.isHit)
                return ResultCandidate(id: "\(group.id.utf8.count):\(group.id)\(variant)", name: name,
                    family: group.id, cycle: eligible.compactMap(\.cycle).first ?? legacyCycle(variant),
                    sequence: design.compactMap(\.sequence).first { !$0.isEmpty },
                    savedHit: verdicts.isEmpty ? nil : verdicts.contains(true), items: eligible,
                    group: .init(id: group.id, title: name, items: variants.isEmpty ? eligible : primary + eligible))
            }
        }
    }

    struct CycleMedian: Identifiable {
        let cycle: Int
        let series: String
        let median: Double
        let count: Int
        var id: String { "\(series)|\(cycle)" }
    }

    static func cycleMedians(items: [StudioResultItem], metric: StudioResultMetric.Kind) -> [CycleMedian] {
        // Multiple structure files for one candidate/assessment must not reweight it.
        var observations: [String: [String: Double]] = [:]
        var labels: [String: (Int, String)] = [:]
        for item in items where item.stage != .startingStructure {
            if Task.isCancelled { break }
            let cycle = item.cycle ?? legacyCycle(item.variantID)
            guard let cycle, cycle >= 0,
                  let raw = item.metrics.first(where: { $0.kind == metric }), let v = value(raw) else { continue }
            let series = item.scoreSource + " · " + item.stage.label + " · " + item.artifactRole.label
            let key = "\(cycle)|\(series)"
            let unit = "\(item.groupID.utf8.count):\(item.groupID)\(item.variantID ?? item.id)"
            if observations[key]?[unit] == nil { observations[key, default: [:]][unit] = v }
            labels[key] = (cycle, series)
        }
        return observations.compactMap { key, rows in
            guard let (cycle, series) = labels[key] else { return nil }
            let values = rows.values.sorted(); let m = values.count / 2
            let median = values.count.isMultiple(of: 2) ? (values[m-1] + values[m]) / 2 : values[m]
            return CycleMedian(cycle: cycle, series: series, median: median, count: values.count)
        }.sorted { $0.series == $1.series ? $0.cycle < $1.cycle : $0.series < $1.series }
    }

    private static func legacyCycle(_ id: String?) -> Int? {
        guard let id, id.hasPrefix("cycle|"), let n = Int(id.dropFirst(6)) else { return nil }
        return n
    }

    static func metricLabel(_ kind: StudioResultMetric.Kind) -> String {
        switch kind {
        case .plddt, .binderPLDDT, .ligandPLDDT: return kind.label + " (0–100)"
        case .ligandFreeSASA, .ligandBoundSASA: return kind.label + " (Å²)"
        case .ligandBuriedPercent, .pocketFractionWithinCutoff, .backboneCAValidity: return kind.label + " (%)"
        case .spatialMinimumDistance, .spatialMaximumDistance, .interfacePAEMinimum, .interfacePDE, .pocketMeanDistance,
             .complexRMSD, .binderBackboneRMSD, .binderRMSD, .ligandRMSD, .pocketPreorgRMSD,
             .motifInsertionRMSD, .motifPredictionRMSD, .motifInputRMSD, .motifPartnerRMSD, .motifCandidateRMSD, .motifMaximumDrift:
            return kind.label + " (Å)"
        default: return kind.label
        }
    }

    static func csv(_ candidates: [ResultCandidate], mode: String, includeSequences: Bool = true) -> String {
        let metrics = StudioResultMetric.Kind.allCases.filter { k in candidates.contains { $0.metric(k) != nil } }
        func text(_ value: String) -> String {
            let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
            let safe = trimmed.first.map { "=+-@".contains($0) } == true ? "'" + value : value
            return "\"" + safe.replacingOccurrences(of: "\"", with: "\"\"") + "\""
        }
        let hasSpatial = candidates.contains { $0.spatial != nil }
        let spatialHeaders = hasSpatial ? ["spatial_structure", "spatial_structure_sha256", "spatial_policy_sha256", "spatial_receipt"] : []
        let header = ["design_name"] + (includeSequences ? ["design_sequence"] : [])
            + ["family_id", "design_id", "cycle", "saved_hit", "selection_mode", "score_sources"]
            + spatialHeaders + metrics.map { metricLabel($0) }
        var lines = [header.map(text).joined(separator: ",")]
        for candidate in candidates {
            let fields = [candidate.name] + (includeSequences ? [candidate.sequence ?? ""] : []) + [candidate.family, candidate.id,
                          candidate.cycle.map(String.init) ?? "", candidate.savedHit.map { $0 ? "true" : "false" } ?? "",
                          mode, Array(Set(candidate.items.map(\.scoreSource))).sorted().joined(separator: "; ")]
            let extra = hasSpatial ? [candidate.spatial?.source ?? "", candidate.spatial?.source_sha256 ?? "", candidate.spatial?.policy_sha256 ?? "", candidate.spatial?.receipt ?? ""] : []
            lines.append(((fields + extra).map(text) + metrics.map { candidate.metric($0).map { String($0) } ?? "" }).joined(separator: ","))
        }
        return lines.joined(separator: "\r\n") + "\r\n"
    }
}

struct ResultScoreSelection: Codable, Equatable {
    struct Range: Codable, Equatable {
        let lower: Double
        let upper: Double
        let includesUpper: Bool

        func contains(_ score: Double) -> Bool {
            score >= lower && (score < upper || (includesUpper && score == upper))
        }

        var label: String { String(format: "%.3g–%.3g", lower, upper) }
    }

    let metric: StudioResultMetric.Kind
    let ranges: [Range]

    func passes(_ candidate: ResultCandidate) -> Bool {
        guard let value = candidate.metric(metric) else { return false }
        return ranges.contains { $0.contains(value) }
    }
}

struct ResultScoreBin: Identifiable {
    let id: Int
    let range: ResultScoreSelection.Range
    let count: Int

    static func make(_ values: [Double]) -> [Self] {
        guard let minimum = values.min(), let maximum = values.max() else { return [] }
        if minimum == maximum {
            return [.init(id: 0, range: .init(lower: minimum, upper: maximum, includesUpper: true), count: values.count)]
        }
        let count = min(12, max(1, Int(ceil(sqrt(Double(values.count))))))
        let width = (maximum - minimum) / Double(count)
        let boundaries = (0..<count).map { minimum + Double($0) * width } + [maximum]
        return (0..<count).map { index in
            let range = ResultScoreSelection.Range(lower: boundaries[index], upper: boundaries[index + 1],
                                                   includesUpper: index == count - 1)
            return Self(id: index, range: range, count: values.filter(range.contains).count)
        }
    }
}

struct ResultHitPolicy: Codable, Equatable {
    enum Mode: String, Codable { case saved, custom }
    enum Comparison: String, Codable, CaseIterable { case minimum = "≥", maximum = "≤", greater = ">", less = "<" }
    struct Rule: Codable, Identifiable, Equatable {
        var id = UUID()
        var metric: StudioResultMetric.Kind
        var comparison: Comparison = .minimum
        var threshold = ""
        var number: Double? { Double(threshold.trimmingCharacters(in: .whitespacesAndNewlines)).flatMap { $0.isFinite ? $0 : nil } }
        func passes(_ candidate: ResultCandidate) -> Bool {
            guard let limit = number, let value = candidate.metric(metric) else { return false }
            switch comparison {
            case .minimum: return value >= limit
            case .maximum: return value <= limit
            case .greater: return value > limit
            case .less: return value < limit
            }
        }
    }
    var spatial: ResultSpatialPolicy? = nil
    var scoreSelection: ResultScoreSelection? = nil
    var mode: Mode = .saved
    var rules: [Rule] = []
    var sortMetric: StudioResultMetric.Kind?
    var descending = true
    var maxPerFamily = "0"
    var limit: Int? {
        let text = maxPerFamily.trimmingCharacters(in: .whitespacesAndNewlines)
        return text.isEmpty ? 0 : Int(text).flatMap { $0 >= 0 ? $0 : nil }
    }
    var validationMessage: String? {
        if let message = spatial?.validationMessage { return message }
        if limit == nil { return "Enter a nonnegative whole number for the family limit (0 means unlimited)." }
        if mode == .custom && rules.contains(where: { $0.number == nil }) { return "Enter a finite number for each score threshold." }
        return nil
    }

    func select(_ candidates: [ResultCandidate], defaultMetric: StudioResultMetric.Kind?) -> [ResultCandidate] {
        guard validationMessage == nil, let limit else { return [] }
        let kind = sortMetric ?? defaultMetric
        let spatialKey = spatial?.digest
        let sorted = candidates.filter { candidate in
            let scorePass = mode == .saved ? candidate.savedHit == true : rules.allSatisfy { $0.passes(candidate) }
            guard scorePass, scoreSelection?.passes(candidate) != false else { return false }
            if spatialKey != nil { return candidate.spatial?.policy_sha256 == spatialKey && candidate.spatial?.passed == true }
            return true
        }
        // Written separately to keep comparator and missing-value handling deterministic.
        let ordered = sorted.sorted { a, b in
            let av = kind.flatMap { a.metric($0) }, bv = kind.flatMap { b.metric($0) }
            if let av, let bv, av != bv { return descending ? av > bv : av < bv }
            if av != nil && bv == nil { return true }
            if av == nil && bv != nil { return false }
            return a.id < b.id
        }
        guard limit > 0 else { return ordered }
        var counts: [String: Int] = [:]
        return ordered.filter { candidate in
            guard counts[candidate.family, default: 0] < limit else { return false }
            counts[candidate.family, default: 0] += 1
            return true
        }
    }
}

struct ResultBackboneGroup: Identifiable {
    let id: String
    let title: String
    var matches: [ResultCandidate]

    /// The previous ranking determines both family and candidate order.
    static func grouping(_ matches: [ResultCandidate]) -> [Self] {
        var groups: [Self] = []
        var positions: [String: Int] = [:]
        for candidate in matches {
            if let index = positions[candidate.family] {
                groups[index].matches.append(candidate)
            } else {
                positions[candidate.family] = groups.count
                groups.append(Self(id: candidate.family,
                    title: candidate.items.first?.groupTitle ?? candidate.family, matches: [candidate]))
            }
        }
        return groups
    }
}

enum ResultProgression {
    struct Assessment: Hashable, Identifiable {
        let engine: String
        let stage: StudioResultStage
        let role: StudioResultArtifactRole
        var id: Self { self }
        var label: String { "\(engine) · \(role.label)" }

        init(_ item: StudioResultItem) {
            engine = item.scoreSource
            stage = item.stage
            role = item.artifactRole
        }
    }

    struct Candidate: Identifiable {
        let id: String
        let title: String
        let cycle: Int
        let value: Double?
        let passed: Bool?
        let retained: Bool?
        let isStart: Bool
        var artifactID: String? = nil
    }

    static func assessments(_ items: [StudioResultItem]) -> [Assessment] {
        Array(Set(items.filter { $0.stage != .startingStructure && cycle($0) != nil }.map(Assessment.init)))
            .sorted { ($0.stage == .design ? 0 : 1, $0.label, $0.role.rawValue) <
                      ($1.stage == .design ? 0 : 1, $1.label, $1.role.rawValue) }
    }

    static func cycle(_ item: StudioResultItem) -> Int? {
        if let cycle = item.cycle, cycle >= 0 { return cycle }
        if let variant = item.variantID, variant.hasPrefix("cycle|"), let n = Int(variant.dropFirst(6)), n >= 0 { return n }
        return nil
    }

    static func candidates(_ items: [StudioResultItem], assessment: Assessment,
                           metric: StudioResultMetric.Kind) -> [Candidate] {
        var records: [String: Candidate] = [:]
        let selection = items.filter { $0.stage == .design && $0.retainedForSearch != nil }
        let retained = Dictionary(selection.map { ($0.variantID ?? $0.id, $0.retainedForSearch!) },
                                   uniquingKeysWith: { current, _ in current })
        for item in items.sorted(by: { $0.id < $1.id }) {
            let isStart = item.stage == .startingStructure || (item.artifactRole == .generatedBackbone && item.cycle == nil)
            guard Assessment(item) == assessment || (isStart && item.scoreSource == assessment.engine),
                  let cycle = cycle(item) ?? (isStart ? 0 : nil) else { continue }
            let variant = item.variantID ?? item.id
            let id = "\(cycle)|\(variant)"
            let score = item.metrics.first(where: { $0.kind == metric }).flatMap(ResultAnalysis.value)
            if isStart && score == nil { continue }
            let old = records[id]
            records[id] = Candidate(id: id, title: old?.title ?? item.variantTitle ?? item.title,
                cycle: cycle, value: old?.value ?? score, passed: old?.passed ?? item.passedSearchChecks ?? item.isHit,
                retained: old?.retained ?? item.retainedForSearch ?? retained[variant], isStart: isStart,
                artifactID: old?.value == nil && score != nil ? item.id : old?.artifactID ?? item.id)
        }
        return records.values.sorted { ($0.cycle, $0.title, $0.id) < ($1.cycle, $1.title, $1.id) }
    }
}

extension ResultProgression {
    struct Index {
        let assessmentOptions: [Assessment]
        let metrics: [Assessment: [StudioResultMetric.Kind]]
        let recordCount: Int

        init(items: [StudioResultItem]) {
            var available: [Assessment: Set<StudioResultMetric.Kind>] = [:]
            for item in items where item.stage != .startingStructure && cycle(item) != nil {
                let valid = item.metrics.lazy.filter { $0.value.isFinite }.map(\.kind)
                available[Assessment(item), default: []].formUnion(valid)
            }
            metrics = available.mapValues { kinds in StudioResultMetric.Kind.allCases.filter(kinds.contains) }
            assessmentOptions = assessments(items).filter { available[$0]?.isEmpty == false }
            recordCount = Set(items.lazy.filter {
                $0.stage != .startingStructure && !($0.artifactRole == .generatedBackbone && $0.cycle == nil)
            }
                .map { $0.variantID ?? $0.id }).count
        }
    }

    struct Series {
        struct Cycle: Identifiable {
            let number: Int
            let rows: [Candidate]
            let mean: Double?
            let scored: Int
            let passed: Int
            let checksRecorded: Int
            let retained: Int
            let decisionsRecorded: Int

            var id: Int { number }

            init(number: Int, rows: [Candidate]) {
                self.number = number
                self.rows = rows
                let designs = rows.filter { !$0.isStart }
                let values = designs.compactMap(\.value)
                scored = values.count
                mean = values.isEmpty ? nil : values.reduce(0) { $0 + $1 / Double(values.count) }
                passed = designs.filter { $0.passed == true }.count
                checksRecorded = designs.filter { $0.passed != nil }.count
                retained = designs.filter { $0.retained == true }.count
                decisionsRecorded = designs.filter { $0.retained != nil }.count
            }
        }

        struct Dot {
            let design: Candidate
            let score: Double
            let x: Double
        }

        struct Mean: Identifiable {
            let cycle: Int
            let score: Double
            let segment: Int
            var id: Int { cycle }
        }

        let cycles: [Cycle]
        let dots: [Dot]
        let means: [Mean]

        init(rows: [Candidate]) {
            let byCycle = Dictionary(grouping: rows, by: \.cycle)
            cycles = byCycle.keys.sorted().compactMap { number in
                byCycle[number].map { Cycle(number: number, rows: $0) }
            }
            dots = cycles.flatMap { cycle -> [Dot] in
                var repeats: [Double: Int] = [:]
                var sizes: [Double: Int] = [:]
                let scored = cycle.rows.compactMap { row in row.value.map { (row, $0) } }
                for (_, score) in scored { sizes[score, default: 0] += 1 }
                return scored.map { design, score in
                    // Spread only coincident points, bounded to the cycle's band.
                    let count = sizes[score, default: 1]
                    let index = repeats[score, default: 0]
                    repeats[score] = index + 1
                    let spread = min(0.36, Double(count - 1) * 0.07)
                    let offset = count == 1 ? 0 : spread * (Double(index) / Double(count - 1) - 0.5)
                    return Dot(design: design, score: score, x: Double(cycle.number) + offset)
                }
            }
            var segment = 0
            var previous: Int?
            means = cycles.compactMap { cycle in
                guard let mean = cycle.mean else { return nil }
                if let previous, cycle.number - previous > 1 { segment += 1 }
                previous = cycle.number
                return Mean(cycle: cycle.number, score: mean, segment: segment)
            }
        }
    }
}
