import SwiftUI
import AppKit
import Charts

/// One in-app home for successful structures from all three workflows.
/// The loader normalises only the presentation layer; original files remain the
/// source of truth and are always one click away.
struct RunResultsView: View {
    private enum ResultsSection: String, CaseIterable, Identifiable {
        case overview = "Overview"
        case structures = "Structures"
        case hits = "Hits"
        var id: String { rawValue }
    }

    let root: URL
    let workflow: StudioWorkflow
    let title: String
    var embedded = false
    var showsRunTitle = true

    @Environment(\.dismiss) private var dismiss
    @State private var allItems: [StudioResultItem]
    @State private var frameworkFilter = ""
    @State private var engineFilter = ""
    @State private var browserFilter = ResultBrowserFilter()
    private var items: [StudioResultItem] {
        allItems.filter { (frameworkFilter.isEmpty || $0.frameworkID == frameworkFilter) && (engineFilter.isEmpty || $0.designEngine == engineFilter) && browserFilter.includes($0) }
    }
    @State private var selectedID: String?
    @State private var section: ResultsSection = .overview
    @StateObject private var overview = ResultOverviewModel()
    @State private var selectedMetric: StudioResultMetric.Kind?
    @State private var pendingScoreSelection: ResultScoreSelection?

    init(root: URL, workflow: StudioWorkflow, title: String? = nil, embedded: Bool = false, showsRunTitle: Bool = true) {
        self.root = root
        self.embedded = embedded
        self.showsRunTitle = showsRunTitle
        self.workflow = workflow
        self.title = title ?? "\(workflow.label) results"
        _allItems = State(initialValue: [])
        _selectedID = State(initialValue: nil)
    }

    private var batchWarning: String? {
        let file = root.appendingPathComponent("studio_engine_batch.json")
        guard FileManager.default.fileExists(atPath: file.path) else { return nil }
        guard let data = try? Data(contentsOf: file),
              let descriptor = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any],
              let campaigns = descriptor["campaigns"] as? [String], !campaigns.isEmpty else {
            return "The saved batch membership is unreadable. Reveal Run to inspect its files."
        }
        return RunResultsLoader.batchCampaigns(root: root).count == campaigns.count ? nil
            : "Some campaign folders or saved settings are missing. Showing available results; Reveal Run to locate the folders."
    }

    private var selection: StudioResultItem? {
        items.first { $0.id == selectedID } ?? items.first
    }

    private var groups: [StudioResultGroup] { overview.index.groups }

    private var iterativeHitSummary: String? {
        guard workflow == .iterative, !items.isEmpty else { return nil }
        let threshold = RunResultsLoader.iterativeHitThreshold(root: root)
        func passes(_ item: StudioResultItem) -> Bool {
            if let verdict = item.isHit { return verdict }
            return item.metrics.first { $0.kind == .iptm }.map { $0.value >= (item.designHitThreshold ?? threshold) } ?? false
        }
        let design = items.filter { $0.stage == .design && passes($0) }.count
        let checked = items.filter {
            $0.artifactRole == .complexReprediction && passes($0)
        }.count
        let hasSavedVerdicts = items.contains { $0.stage == .postPrediction && $0.isHit != nil }
        if allItems.contains(where: { $0.campaignID != nil }) {
            return "\(design) design-stage hits at saved campaign thresholds · \(checked) independent checks passed saved filters"
        }
        if hasSavedVerdicts {
            return "\(design) design-stage hit\(design == 1 ? "" : "s") at iPTM ≥ \(String(format: "%.2f", threshold)) · \(checked) independent check\(checked == 1 ? "" : "s") passed every saved filter"
        }
        return "\(design) design-stage hit\(design == 1 ? "" : "s") · \(checked) post-check hit\(checked == 1 ? "" : "s") at iPTM ≥ \(String(format: "%.2f", threshold))"
    }

    private var rfd3HitSummary: String? {
        guard workflow == .rfdiffusion3 else { return nil }
        let url = root.appendingPathComponent("analysis/hit_summary.json")
        guard let data = try? Data(contentsOf: url),
              let payload = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let hits = (payload["hits"] as? NSNumber)?.intValue,
              let evaluated = (payload["designs_evaluated"] as? NSNumber)?.intValue
        else { return nil }
        return "\(hits) of \(evaluated) selected design\(evaluated == 1 ? "" : "s") passed every saved filter"
    }

    private var iterativeCountSummary: String? {
        guard workflow == .iterative, !items.isEmpty else { return nil }
        let designs = items.filter { $0.stage == .design }.count
        let starts = items.filter { $0.stage == .startingStructure }.count
        let checks = items.filter { $0.artifactRole == .complexReprediction }.count
        return "\(groups.filter { !$0.id.contains("nesso-verification") }.count) independent trajectories · \(designs) optimized cycle outputs · \(starts) cycle-00 start\(starts == 1 ? "" : "s") · \(checks) independent check\(checks == 1 ? "" : "s")"
    }

    private var predictionCountSummary: String? {
        guard workflow == .prediction else { return nil }
        let rows = RunResultsLoader.predictionRows(root: root)
        let tasks = Dictionary(rows.map { (($0["job"] ?? "") + "|" + ($0["predictor"] ?? ""), $0) }, uniquingKeysWith: { _, last in last }).values
        return "\(tasks.filter { $0["exit_code"] == "0" }.count) prediction tasks completed · \(tasks.filter { $0["exit_code"] != nil && $0["exit_code"] != "0" }.count) failed · \(allItems.count) model structures saved"
    }

    private var savedHitUnitCount: Int {
        let variants = groups.flatMap(\.variants)
        return variants.isEmpty
            ? groups.filter { $0.isHit == true }.count
            : variants.filter { $0.isHit == true }.count
    }

    @ViewBuilder
    var body: some View {
        if workflow == .nise {
            NISEResultsView(root: root, title: title, embedded: embedded, showsRunTitle: showsRunTitle)
        } else {
            standardBody
        }
    }

    private var standardBody: some View {
        VStack(spacing: 0) {
            header
            if let warning = batchWarning {
                Label(warning, systemImage: "exclamationmark.triangle").foregroundStyle(.orange).font(.caption).padding(.horizontal)
            }
            ResultFrameworkFilters(items: allItems, framework: $frameworkFilter, engine: $engineFilter)
            ResultBrowserControls(items: allItems, filter: $browserFilter)
            Divider()
            Group {
                Picker("Results section", selection: $section) {
                    ForEach(ResultsSection.allCases) { Text(workflow == .prediction && $0 == .hits ? "Filter & export" : $0.rawValue).tag($0) }
                }
                .pickerStyle(.segmented)
                .labelsHidden()
                .padding(.horizontal, 14).padding(.vertical, 10)
                Divider()
                switch section {
                case .overview: resultsOverview
                case .structures: GroupedRunResultsBrowser(items: items)
                case .hits: ResultHitReviewView(items: items, root: root, initialMetric: effectiveDistributionMetric, reviewAllByDefault: workflow == .prediction,
                                               progressionItems: workflow == .prediction ? nil : allItems,
                                               pendingScoreSelection: $pendingScoreSelection)
                }
            }
        }
        .frame(minWidth: 760, idealWidth: 1100, minHeight: 560, idealHeight: 780)
        .accessibilityIdentifier("run-results-browser")
        .onChange(of: items, initial: true) { _, value in overview.update(value) }
        .task(id: root.path) {
            while !Task.isCancelled {
                await refresh()
                // Continue refreshing completed/failed runs too: a saved run may
                // resume or write a later shortlist while this window is open.
                try? await Task.sleep(nanoseconds: 3_000_000_000)
            }
        }
    }

    private var header: some View {
        HStack(spacing: 12) {
            if showsRunTitle {
                Image(systemName: workflow.systemImage).font(.title2).foregroundStyle(.tint)
            }
            VStack(alignment: .leading, spacing: 2) {
                if showsRunTitle { Text(title).font(.headline) }
                Text(predictionCountSummary ?? iterativeCountSummary ?? "\(items.count) viewable structure\(items.count == 1 ? "" : "s")")
                    .font(.caption).foregroundStyle(.secondary)
                if let iterativeHitSummary {
                    Text(iterativeHitSummary).font(.caption2).foregroundStyle(.secondary)
                } else if let rfd3HitSummary {
                    Text(rfd3HitSummary).font(.caption2).foregroundStyle(.secondary)
                }
            }
            Spacer()
            Group {
                Button { Task { await refresh(forceReload: true) } } label: {
                    Label("Refresh", systemImage: "arrow.clockwise")
                }
            }
            if showsRunTitle {
                Button {
                    NSWorkspace.shared.activateFileViewerSelecting([root])
                } label: {
                    Label("Reveal Run", systemImage: "folder")
                }
            }
            if !embedded { Button("Done") { dismiss() }.keyboardShortcut(.defaultAction) }
        }
        .padding(14)
    }

    private func resultsBrowser(_ visibleItems: [StudioResultItem], hitsOnly: Bool = false) -> some View {
        Group {
            if visibleItems.isEmpty {
                ContentUnavailableView(
                    hitsOnly ? "No saved hits yet" : "Waiting for structures",
                    systemImage: hitsOnly ? "line.3.horizontal.decrease.circle" : "cube.transparent",
                    description: Text(hitsOnly
                        ? "Hits appear after verification has applied every saved filter. You can still inspect all structures while the campaign runs."
                        : "Accepted backbones and successful verification structures will appear here automatically as they are written.")
                )
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else {
                HSplitView {
                    resultsList(visibleItems).frame(minWidth: 240, idealWidth: 275, maxWidth: 340)
                    if let selected = visibleItems.first(where: { $0.id == selectedID }) ?? visibleItems.first {
                        RunResultDetail(item: selected)
                            .id(selected.id)
                            .frame(minWidth: 620, maxWidth: .infinity, maxHeight: .infinity)
                    }
                }
            }
        }
    }

    private func resultsList(_ visibleItems: [StudioResultItem]) -> some View {
        List(selection: $selectedID) {
            ForEach(visibleItems) { item in
                RunResultRow(item: item).tag(item.id)
            }
        }
        .listStyle(.sidebar)
        .accessibilityLabel("Structures in this run")
    }

    private var availableMetrics: [StudioResultMetric.Kind] {
        StudioResultMetric.Kind.allCases.filter { overview.index.distributions[$0]?.isEmpty == false }
    }

    private func distributionValues(for kind: StudioResultMetric.Kind) -> [Double] {
        overview.index.distributions[kind] ?? []
    }

    /// A campaign can move from backbone-only metrics to predictor metrics
    /// while this sheet is open. Never leave the chart bound to a metric that
    /// disappeared during that stage transition.
    private var effectiveDistributionMetric: StudioResultMetric.Kind? {
        if let selectedMetric, availableMetrics.contains(selectedMetric),
           !distributionValues(for: selectedMetric).isEmpty {
            return selectedMetric
        }
        return overview.index.defaultMetric
    }

    private var resultsOverview: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                if workflow == .prediction {
                    Text("Inputs are grouped by job, with engine and model samples beneath them. Template-conditioned predictions are labelled on each structure; they are not independent validation of the template.")
                        .font(.caption).foregroundStyle(.secondary)
                    let failures = RunResultsLoader.predictionRows(root: root).filter { $0["exit_code"] != nil && $0["exit_code"] != "0" }
                    if !failures.isEmpty {
                        DisclosureGroup("\(failures.count) recorded prediction failures · successful results remain available") {
                            ForEach(Array(failures.enumerated()), id: \.offset) { _, row in
                                let name = row["job"] ?? "Input"
                                let predictor = row["predictor"] ?? "Predictor"
                                let exitCode = row["exit_code"] ?? "unknown"
                                Text("\(name) · \(predictor) · exit \(exitCode)")
                                    .font(.caption).textSelection(.enabled)
                            }
                            Text("Use Reveal Run to inspect the predictor logs or retry failed work from Predict.").font(.caption)
                        }
                    }
                } else if workflow == .rfdiffusion3 {
                    Text("Backbone → MPNN sequence derivative → complex and binder-alone checks. Completed models remain visible even when outside the ranked shortlist; saved hit verdicts remain available alongside custom retrospective filters in Hits.")
                        .font(.caption).foregroundStyle(.secondary)
                } else if workflow == .rfd4 {
                    Text("Families group generated backbones, native refolds and search proposals. Use stage and score-source filters to distinguish generation from prediction. Search gates are not experimental hit verdicts.")
                        .font(.caption).foregroundStyle(.secondary)
                } else {
                    Text("Trajectory → starting structure and design cycles → independent checks. Use stage and score-source filters to separate design confidence from verification.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                HStack(spacing: 12) {
                    SummaryCard(value: groups.count,
                                label: workflow == .rfd4 ? "families" : (workflow == .rfdiffusion3 ? "backbones" : (workflow == .prediction ? "input jobs" : "trajectories")))
                    SummaryCard(value: groups.flatMap(\.variants).count,
                                label: workflow == .rfd4 ? "assessed candidates" : (workflow == .rfdiffusion3 ? "MPNN derivatives" : (workflow == .prediction ? "model samples" : "cycles")))
                    SummaryCard(value: items.count, label: "related structures")
                    if workflow != .prediction { SummaryCard(value: savedHitUnitCount, label: "saved hits") }
                }

                if availableMetrics.isEmpty || effectiveDistributionMetric == nil {
                    ContentUnavailableView(
                        "Waiting for scored structures", systemImage: "chart.bar",
                        description: Text("The dashboard refreshes automatically as design and verification checkpoints arrive.")
                    )
                    .frame(minHeight: 360)
                } else if let metric = effectiveDistributionMetric {
                    HStack {
                        VStack(alignment: .leading, spacing: 3) {
                            Text("Score distribution").font(.headline)
                            Text(metric.explanation + " Choose a score source above to compare one engine and assessment at a time.").font(.caption).foregroundStyle(.secondary)
                                .lineLimit(2)
                        }
                        Spacer()
                        Picker("Metric", selection: Binding(
                            get: { metric }, set: { selectedMetric = $0 })) {
                            ForEach(Array(Set(availableMetrics + [metric])).sorted { $0.label < $1.label }, id: \.self) { kind in Text(kind.label).tag(kind) }
                        }
                        .frame(width: 230)
                    }
                    if distributionValues(for: metric).isEmpty {
                        Text("\(metric.label) has not been recorded for this selection. Choose another metric to inspect available scores.")
                            .font(.callout).foregroundStyle(.secondary)
                    } else {
                        MetricDistributionChart(kind: metric, values: distributionValues(for: metric)) { selection in
                            pendingScoreSelection = selection
                            section = .hits
                        }
                            .id(metric)
                            .frame(minHeight: 320)
                            .padding(14)
                            .background(RoundedRectangle(cornerRadius: 12).fill(.quaternary.opacity(0.20)))
                    }
                    ResultCycleMedianChart(items: [], metric: metric, prepared: overview.index.medians[metric] ?? [])
                }

                HStack {
                    Button { section = .structures } label: {
                        Label("Browse Structures", systemImage: "cube.transparent")
                    }
                    .buttonStyle(.borderedProminent)
                    if workflow != .prediction {
                    Button { section = .hits } label: {
                        Label("Browse Hits", systemImage: "checkmark.seal")
                    }
                    }
                    Spacer()
                    Text("Updates automatically while the campaign is running")
                        .font(.caption).foregroundStyle(.secondary)
                }
            }
            .padding(18)
        }
    }

    private func refresh(forceReload: Bool = false) async {
        let loaded = await ResultsRepository.shared.load(root: root, workflow: workflow, forceReload: forceReload)
        guard !Task.isCancelled else { return }
        if loaded != allItems { allItems = loaded }
        if !loaded.contains(where: { $0.id == selectedID }) { selectedID = loaded.first?.id }
    }
}

private struct SummaryCard: View {
    let value: Int
    let label: String
    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text("\(value)").font(.title2.bold()).monospacedDigit()
            Text(label).font(.caption).foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(12)
        .background(RoundedRectangle(cornerRadius: 10).fill(.quaternary.opacity(0.25)))
    }
}

struct MetricDistributionChart: View {
    let kind: StudioResultMetric.Kind
    let values: [Double]
    let onViewSelection: (ResultScoreSelection) -> Void
    @State private var selected = Set<Int>()

    private var sortedValues: [Double] { values.sorted() }

    private var median: Double? {
        let values = sortedValues
        guard !values.isEmpty else { return nil }
        let middle = values.count / 2
        return values.count.isMultiple(of: 2)
            ? (values[middle - 1] + values[middle]) / 2
            : values[middle]
    }

    private func display(_ value: Double?) -> String {
        guard let value else { return "—" }
        if [.plddt, .binderPLDDT].contains(kind) { return String(format: "%.1f", value) }
        let raw = kind == .pocketFractionWithinCutoff ? value / 100 : value
        return StudioResultMetric(kind: kind, value: raw).displayValue
    }

    var body: some View {
        let bins = ResultScoreBin.make(values)
        let chosen = bins.filter { selected.contains($0.id) && $0.count > 0 }
        VStack(alignment: .leading, spacing: 12) {
            Chart(bins) { bin in
                BarMark(x: .value(kind.label, String(bin.id)),
                        y: .value("Structures", bin.count), width: .ratio(0.82))
                    .foregroundStyle(Color.accentColor.opacity(selected.isEmpty ? 0.78 : selected.contains(bin.id) ? 1 : 0.35))
                    .annotation(position: .top, spacing: 3) {
                        if bin.count > 0 {
                            Text("\(bin.count)").font(.caption2).foregroundStyle(.primary)
                        }
                    }
            }
            .chartXAxis {
                AxisMarks(position: .bottom) { tick in
                    AxisTick(stroke: StrokeStyle(lineWidth: 1)).foregroundStyle(.primary)
                    AxisValueLabel {
                        if let id = tick.as(String.self).flatMap(Int.init), bins.indices.contains(id) {
                            Text(bins[id].range.label)
                        }
                    }.foregroundStyle(.primary)
                }
            }
            .chartYAxis {
                AxisMarks(position: .leading) { _ in
                    AxisTick(stroke: StrokeStyle(lineWidth: 1)).foregroundStyle(.primary)
                    AxisValueLabel().foregroundStyle(.primary)
                }
            }
            .chartYScale(domain: 0...max(1, (bins.map(\.count).max() ?? 0) + 1))
            .chartOverlay { proxy in
                GeometryReader { geometry in
                    if let frame = proxy.plotFrame {
                        let plot = geometry[frame]
                        Rectangle().fill(.clear).contentShape(Rectangle())
                            .frame(width: plot.width, height: plot.height)
                            .gesture(SpatialTapGesture().onEnded { event in
                                let point = event.location
                                if let category: String = proxy.value(atX: point.x),
                                   let id = Int(category), bins.indices.contains(id), bins[id].count > 0,
                                   point.y >= (proxy.position(forY: bins[id].count) ?? 0) {
                                    toggle(id)
                                }
                            })
                            .position(x: plot.midX, y: plot.midY)
                            .accessibilityHidden(true)
                    }
                }
            }
            .accessibilityLabel("Distribution of \(kind.label) across \(values.count) designs")

            HStack(spacing: 20) {
                DistributionStatistic(label: "n", value: "\(values.count)")
                DistributionStatistic(label: "minimum", value: display(values.min()))
                DistributionStatistic(label: "median", value: display(median))
                DistributionStatistic(label: "maximum", value: display(values.max()))
                Spacer()
                Menu("Score ranges") {
                    ForEach(bins.filter { $0.count > 0 }) { bin in
                        Toggle("\(bin.range.label) (\(bin.count.formatted()))", isOn: Binding(
                            get: { selected.contains(bin.id) }, set: { _ in toggle(bin.id) }
                        ))
                    }
                    Button("Clear selection") { selected.removeAll() }.disabled(selected.isEmpty)
                }
                .fixedSize()
                .help("Click one or more bars, or choose their score ranges here.")
                Button(chosen.isEmpty ? "View in Hits" : "View \(chosen.reduce(0) { $0 + $1.count }.formatted()) in Hits") {
                    onViewSelection(.init(metric: kind, ranges: chosen.map(\.range)))
                }
                .disabled(chosen.isEmpty)
                .help("Open a custom review for the selected score ranges.")
            }
        }
        .onChange(of: bins.map(\.range)) { _, _ in selected.removeAll() }
    }

    private func toggle(_ id: Int) {
        if selected.remove(id) == nil { selected.insert(id) }
    }
}

private struct DistributionStatistic: View {
    let label: String
    let value: String

    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(label).font(.caption2).foregroundStyle(.secondary)
            Text(value).font(.callout.monospacedDigit().weight(.medium))
        }
    }
}

private struct RunResultRow: View {
    let item: StudioResultItem

    var body: some View {
        HStack(spacing: 9) {
            Image(systemName: "cube.transparent.fill")
                .foregroundStyle(.tint).frame(width: 20)
            VStack(alignment: .leading, spacing: 2) {
                Text(item.title).font(.callout.weight(.semibold)).lineLimit(1)
                Text(item.subtitle).font(.caption2).foregroundStyle(.secondary).lineLimit(1)
            }
            Spacer(minLength: 4)
            if let isHit = item.isHit {
                Image(systemName: isHit ? "checkmark.seal.fill" : "xmark.circle")
                    .foregroundStyle(isHit ? .green : .secondary)
                    .help(isHit ? "Passed every saved hit filter" : "Did not pass every saved hit filter")
            }
            if let metric = item.primaryMetric {
                VStack(alignment: .trailing, spacing: 0) {
                    Text(metric.displayValue).font(.caption.monospacedDigit().weight(.medium))
                    Text(metric.kind.label).font(.caption2).foregroundStyle(.secondary)
                }
            }
        }
        .padding(.vertical, 4)
        .accessibilityElement(children: .combine)
        .accessibilityLabel(rowAccessibilityLabel)
    }

    private var rowAccessibilityLabel: String {
        guard let metric = item.primaryMetric else { return "\(item.title), \(item.subtitle)" }
        return "\(item.title), \(item.subtitle), \(metric.kind.label) \(metric.displayValue)"
    }
}

private struct RunResultDetail: View {
    let item: StudioResultItem
    @State private var sequenceCopied = false

    private let columns = [GridItem(.adaptive(minimum: 128, maximum: 180), spacing: 10)]

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            detailHeader
            ExternalStructureViewerButton(structureURL: item.structureURL, recordedChains: item.recordedDesignChains).padding(.horizontal, 14).padding(.bottom, 8)
            Divider()
            LigandGeometryStructureViewer(structureURL: item.structureURL)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background(Color.black.opacity(0.025))
                .accessibilityLabel("Interactive py2Dmol structure for \(item.title)")
            Divider()
            ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    if item.metrics.isEmpty {
                        Label("This engine did not emit a supported summary metric for this structure.",
                              systemImage: "info.circle")
                            .font(.callout).foregroundStyle(.secondary)
                    } else {
                        LazyVGrid(columns: columns, alignment: .leading, spacing: 10) {
                            ForEach(item.metrics) { metric in MetricTile(metric: metric) }
                        }
                    }

                    if shouldExplainMissingIPSAE {
                        Text("ipSAE(min) could not be calculated because this run has no supported PAE output. Studio does not substitute minimum PAE or interface PDE for it.")
                            .font(.caption2).foregroundStyle(.secondary)
                            .fixedSize(horizontal: false, vertical: true)
                    }

                    if item.isHit == false, !item.failedFilters.isEmpty {
                        Label("Did not pass: \(item.failedFilters.map(filterLabel).joined(separator: ", "))",
                              systemImage: "line.3.horizontal.decrease.circle")
                            .font(.caption).foregroundStyle(.secondary)
                            .fixedSize(horizontal: false, vertical: true)
                    }

                    if !item.motifMapping.isEmpty {
                        DisclosureGroup("Motif correspondence") {
                            VStack(alignment: .leading, spacing: 6) {
                                Text(item.metrics.contains(where: { $0.kind == .motifInputRMSD })
                                     ? "Source residues are mapped to sequence positions. Each RMSD uses the same global fit to the original input motif."
                                     : "Source residues are mapped to sequence positions. Residue values describe the recorded generation or generated-backbone recovery metric; see its metric explanation.")
                                    .font(.caption2).foregroundStyle(.secondary)
                                    .fixedSize(horizontal: false, vertical: true)
                                ForEach(item.motifMapping.keys.sorted(), id: \.self) { source in
                                    HStack {
                                        Text(source).font(.caption.monospaced().weight(.semibold))
                                        Image(systemName: "arrow.right").font(.caption2).foregroundStyle(.secondary)
                                        Text(item.motifMapping[source] ?? "—").font(.caption.monospaced())
                                        Spacer()
                                        if let value = item.motifResidueRMSDs[source] {
                                            Text(String(format: "%.2f Å", value))
                                                .font(.caption.monospacedDigit())
                                                .foregroundStyle(.secondary)
                                        }
                                    }
                                }
                            }
                            .padding(.top, 6)
                        }
                        .font(.callout)
                    }

                    if let sequence = item.sequence, !sequence.isEmpty {
                        DisclosureGroup("Sequence") {
                            HStack(alignment: .top) {
                                Text(sequence)
                                    .font(.system(.caption, design: .monospaced))
                                    .textSelection(.enabled)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                Button {
                                    NSPasteboard.general.clearContents()
                                    NSPasteboard.general.setString(sequence, forType: .string)
                                    sequenceCopied = true
                                } label: {
                                    Label(sequenceCopied ? "Copied" : "Copy", systemImage: sequenceCopied ? "checkmark" : "doc.on.doc")
                                }
                                .controlSize(.small)
                            }
                            .padding(.top, 6)
                        }
                        .font(.callout)
                    }
                }
                .padding(14)
            }
            .frame(maxHeight: 220)
            .background(.quaternary.opacity(0.18))
        }
    }

    private var detailHeader: some View {
        HStack(alignment: .center, spacing: 12) {
            VStack(alignment: .leading, spacing: 2) {
                Text(item.title).font(.headline)
                Text(item.subtitle).font(.caption).foregroundStyle(.secondary)
                Label(provenanceLabel,
                      systemImage: "checkmark.seal")
                    .font(.caption2).foregroundStyle(.secondary)
            }
            Spacer()
            if let confidence = item.confidenceURL {
                Button {
                    NSWorkspace.shared.activateFileViewerSelecting([confidence])
                } label: {
                    Label("Confidence File", systemImage: "chart.bar.doc.horizontal")
                }
                .controlSize(.small)
            }
            Button {
                NSWorkspace.shared.activateFileViewerSelecting([item.structureURL])
            } label: {
                Label("Structure File", systemImage: "doc")
            }
            .controlSize(.small)
        }
        .padding(12)
    }

    private var shouldExplainMissingIPSAE: Bool {
        !item.metrics.contains { $0.kind == .ipsaeMinimum }
            && item.metrics.contains { [.iptm, .interfacePAEMinimum, .interfacePDE].contains($0.kind) }
    }

    private var provenanceLabel: String {
        if item.stage == .generatedBackbone {
            return "Generated by \(item.scoreSource) · \(item.stage.label)"
        }
        return "Predicted and scored by \(item.scoreSource) · \(item.stage.label)"
    }


    private func filterLabel(_ raw: String) -> String {
        raw.replacingOccurrences(of: "_unavailable", with: " unavailable")
            .replacingOccurrences(of: "_", with: " ")
    }
}

private struct MetricTile: View {
    let metric: StudioResultMetric

    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(metric.displayValue)
                .font(.title3.bold()).monospacedDigit()
                .foregroundStyle(tint)
            Text(metric.kind.label).font(.caption).foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(10)
        .background(RoundedRectangle(cornerRadius: 9).fill(tint.opacity(0.10)))
        .help(metric.kind.explanation)
        .accessibilityElement(children: .combine)
        .accessibilityLabel("\(metric.kind.label), \(metric.displayValue). \(metric.kind.explanation)")
    }

    private var tint: Color {
        switch metric.kind {
        case .ligandPLDDT: return .blue
        case .ligandRMSD, .pocketPreorgRMSD: return .orange
        case .preorgScore: return .purple
        case .plddt, .ptm, .binderPLDDT: return .blue
        case .iptm, .meanIPTM, .minimumIPTM: return .green
        case .ipsaeMinimum: return .teal
        case .interfacePAEMinimum, .interfacePDE, .pocketMeanDistance,
             .complexRMSD, .binderBackboneRMSD, .binderRMSD,
             .motifInsertionRMSD, .motifPredictionRMSD, .motifInputRMSD, .motifPartnerRMSD, .motifCandidateRMSD, .motifMaximumDrift: return .orange
        case .pocketFractionWithinCutoff: return .indigo
        case .spatialMinimumDistance, .spatialMaximumDistance: return .orange
        case .ligandBuriedPercent, .ligandFreeSASA, .ligandBoundSASA, .recordedGeometryPass: return .purple
        case .bindingProbability, .boltzCombinedScore: return .purple
        case .psichicBindingProxy, .psichicAffinity, .psichicNonbinder, .psichicAntagonist, .psichicAgonist, .nessoBindingProbability, .nessoAffinity, .nessoPlacementEntropy, .nessoInterfaceEntropy, .nessoScreeningScore: return .indigo
        case .backboneCAValidity: return .cyan
        case .rankingScore: return .secondary
        }
    }
}
