import SwiftUI
import AppKit
import CryptoKit
import UniformTypeIdentifiers

/// A personal, retrospective selection. Never rewrites an engine's verdicts.
struct ResultHitReviewView: View {
    let items: [StudioResultItem]
    let root: URL
    var initialMetric: StudioResultMetric.Kind? = nil
    var reviewAllByDefault = false
    var progressionItems: [StudioResultItem]? = nil
    @Binding private var pendingScoreSelection: ResultScoreSelection?
    @StateObject private var spatial = ResultSpatialController()
    @StateObject private var model = ResultHitReviewModel()
    @State private var page = 0
    @AppStorage("results.hits.groupByBackbone") private var groupByBackbone = false
    private enum Selection: Hashable {
        case design(String)
        case backbone(String)
        case plotted(family: String, artifact: String)
    }

    private enum ShortlistTab: String, Identifiable {
        case shortlist, comparison
        var id: Self { self }
    }

    @State private var openedBackbone: String?
    @State private var childPage = 0
    @State private var selection: Selection?
    @State private var preferredArtifactID: String?
    @State private var shortlistTab: ShortlistTab?
    @State private var presetName = ""
    @AppStorage private var shortlistData: Data
    @State private var policy = ResultHitPolicy()
    @State private var draft = ResultHitPolicy()
    @State private var appliedSpatialRows: [String: ResultSpatialRow] = [:]
    @State private var showFilters = false
    @State private var exporting = false
    @State private var exportMessage: String?
    @State private var exportError: String?

    init(items: [StudioResultItem], root: URL, initialMetric: StudioResultMetric.Kind? = nil,
         reviewAllByDefault: Bool = false, progressionItems: [StudioResultItem]? = nil,
         pendingScoreSelection: Binding<ResultScoreSelection?> = .constant(nil)) {
        self.items = items
        self.root = root
        self.initialMetric = initialMetric
        self.reviewAllByDefault = reviewAllByDefault
        self.progressionItems = progressionItems
        _pendingScoreSelection = pendingScoreSelection
        _shortlistData = AppStorage(wrappedValue: Data(), Self.reviewKey(root) + ".shortlist")
    }

    private var shortlist: Binding<ResultShortlist> {
        Binding(
            get: { (try? JSONDecoder().decode(ResultShortlist.self, from: shortlistData)) ?? ResultShortlist() },
            set: { if let data = try? JSONEncoder().encode($0) { shortlistData = data } }
        )
    }

    private var settingsKey: String {
        Self.reviewKey(root)
    }

    private static func reviewKey(_ root: URL) -> String {
        "results.hitReview." + SHA256.hash(data: Data(root.standardizedFileURL.path.utf8)).map { String(format: "%02x", $0) }.joined()
    }

    var body: some View {
        let candidates = model.index.candidates
        let preferred = initialMetric ?? model.index.preferred
        let shown = model.shown
        let metrics = model.index.metrics
        let count = grouped ? model.matches.backbones.count : shown.count
        let range = ResultPage(count: count, requested: page).range
        VStack(alignment: .leading, spacing: 0) {
            reviewBar(shown: shown, total: candidates.count, preferred: preferred)
            Divider()
            if shown.isEmpty {
                if model.busy {
                    ProgressView("Finding matches…").frame(maxWidth: .infinity, maxHeight: .infinity)
                } else {
                    ContentUnavailableView {
                        Label("No matching designs", systemImage: "line.3.horizontal.decrease.circle")
                    } description: {
                        Text(emptyMessage)
                    } actions: {
                        Button("Edit Filters", action: editFilters)
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                }
            } else {
                HSplitView {
                    VStack(spacing: 0) {
                        if !reviewAllByDefault {
                            Picker("Group hits", selection: $groupByBackbone) {
                                Text("Designs").tag(false)
                                Text("Backbones").tag(true)
                            }
                            .pickerStyle(.segmented).labelsHidden()
                            .accessibilityLabel("Group hits")
                            .padding(8)
                            Divider()
                        }
                        List(selection: $selection) {
                            if grouped {
                                ForEach(model.matches.backbones[range]) { family in
                                    backboneRows(family, metric: policy.sortMetric ?? preferred)
                                }
                            } else {
                                ForEach(shown[range]) { candidate in
                                    candidateRow(candidate, metric: policy.sortMetric ?? preferred)
                                        .tag(Selection.design(candidate.id))
                                }
                            }
                        }
                        .accessibilityLabel(grouped ? "Matching backbones and their designs" : "Matching designs")
                        if count > ResultPage.size {
                            Divider()
                            ResultPageControls(count: count, page: Binding(
                                get: { page },
                                set: { next in goToPage(next, count: count) }
                            ))
                        }
                    }.frame(minWidth: 220, idealWidth: 240, maxWidth: 285)
                    detail(preferred: policy.sortMetric ?? preferred)
                        .frame(minWidth: 455, maxWidth: .infinity, maxHeight: .infinity)

                }
            }
        }
        .frame(maxHeight: .infinity)
        .sheet(isPresented: $showFilters, onDismiss: { spatial.cancel() }) {
            filterEditor(candidates: candidates, metrics: metrics, preferred: preferred)
        }
        .sheet(item: $shortlistTab) { tab in
            ResultShortlistView(candidates: candidates, matches: shown, root: root, policy: policy,
                                initialTab: tab == .comparison ? .comparison : .shortlist, shortlist: shortlist)
        }
        .onAppear {
            if let scoreSelection = pendingScoreSelection {
                policy = ResultHitPolicy(scoreSelection: scoreSelection, mode: .custom, sortMetric: scoreSelection.metric)
                pendingScoreSelection = nil
                savePolicy()
            } else if let data = UserDefaults.standard.data(forKey: settingsKey),
               let saved = try? JSONDecoder().decode(ResultHitPolicy.self, from: data) { policy = saved }
            else if reviewAllByDefault { policy.mode = .custom }
            update()
        }
        .onDisappear { spatial.cancel() }
        .onChange(of: items) { _, _ in update() }
        .onChange(of: progressionItems) { _, _ in update() }
        .onChange(of: initialMetric) { _, _ in update() }
        .onChange(of: draft.spatial) { _, _ in spatial.cancel() }
        .onChange(of: model.revision) { _, _ in reconcileSelection() }
        .onChange(of: groupByBackbone) { _, _ in reconcileSelection(switchingMode: true) }
        .alert("CSV export failed", isPresented: Binding(get: { exportError != nil }, set: { if !$0 { exportError = nil } })) {
            Button("OK") { exportError = nil }
        } message: { Text(exportError ?? "") }
    }

    private var grouped: Bool { groupByBackbone && !reviewAllByDefault }

    private var selectedDesign: ResultCandidate? {
        guard case .design(let id) = selection else { return nil }
        return model.matches.design(id)
    }

    @ViewBuilder
    private func detail(preferred: StudioResultMetric.Kind?) -> some View {
        if grouped, case .backbone(let id) = selection, let family = model.matches.backbone(id) {
            ResultBackboneProgressionView(title: family.title, matchCount: family.matches.count,
                items: model.index.itemsByBackbone[id] ?? [], preferred: preferred, revision: model.revision) {
                    openPlottedStructure($0, in: family)
                }
                .id(id)
        } else if case .plotted(let family, let artifact) = selection,
                  let item = model.index.itemsByBackbone[family]?.first(where: { $0.id == artifact }) {
            VStack(alignment: .leading, spacing: 0) {
                HStack {
                    Button("Back to backbone", systemImage: "chevron.left") { selection = .backbone(family) }
                    Text("Outside current filters").font(.caption).foregroundStyle(.secondary)
                }.padding(.horizontal, 12).padding(.vertical, 6)
                StudioResultGroupDetail(group: .init(id: family, title: item.variantTitle ?? item.title, items: [item]),
                                       hitsOnly: false, focused: true, preferredArtifactID: artifact)
            }.id(artifact)
        } else if let selected = selectedDesign ?? (grouped ? nil : model.shown.first) {
            let plottedArtifact = selected.items.contains(where: { $0.id == preferredArtifactID }) ? preferredArtifactID : nil
            StudioResultGroupDetail(group: selected.group, hitsOnly: false, focused: true,
                spatial: selected.spatial, preferredArtifactID: plottedArtifact ?? selected.analysisSource?.id,
                flagged: shortlist.wrappedValue.notes[selected.id] != nil,
                toggleFlag: { toggleFlag(selected.id) },
                evidence: reviewAllByDefault ? nil : .init(candidate: selected,
                    familyItems: model.index.itemsByBackbone[selected.family] ?? [], metric: preferred))
                .id(selected.id)
        }
    }

    private func openPlottedStructure(_ artifact: String, in family: ResultBackboneGroup) {
        guard model.index.itemsByBackbone[family.id]?.contains(where: { $0.id == artifact }) == true else { return }
        openedBackbone = family.id
        if let match = family.matches.first(where: { $0.items.contains { $0.id == artifact } }) {
            preferredArtifactID = artifact
            childPage = (model.matches.childPositions[match.id] ?? 0) / ResultPage.size
            selection = .design(match.id)
        } else {
            selection = .plotted(family: family.id, artifact: artifact)
        }
    }

    private func goToPage(_ requested: Int, count: Int) {
        let next = ResultPage(count: count, requested: requested)
        page = next.number
        guard !next.range.isEmpty else { return }
        if grouped {
            selection = .backbone(model.matches.backbones[next.range.lowerBound].id)
        } else {
            selection = .design(model.shown[next.range.lowerBound].id)
        }
    }

    private func reconcileSelection(switchingMode: Bool = false) {
        let matches = model.matches
        guard let first = matches.shown.first else {
            selection = nil
            page = 0
            openedBackbone = nil
            return
        }
        if grouped {
            if case .plotted(let family, let artifact) = selection,
               let position = matches.backbonePositions[family],
               model.index.itemsByBackbone[family]?.contains(where: { $0.id == artifact }) == true {
                page = position / ResultPage.size
                return
            }
            if let openedBackbone, matches.backbonePositions[openedBackbone] == nil {
                self.openedBackbone = nil
                childPage = 0
            }
            if let design = selectedDesign, !switchingMode,
               let position = matches.backbonePositions[design.family] {
                page = position / ResultPage.size
                if openedBackbone == design.family {
                    childPage = (matches.childPositions[design.id] ?? 0) / ResultPage.size
                }
                return
            }
            let current: String?
            if case .backbone(let id) = selection { current = id }
            else { current = selectedDesign?.family }
            let family = current.flatMap(matches.backbone) ?? matches.backbones[0]
            selection = .backbone(family.id)
            page = (matches.backbonePositions[family.id] ?? 0) / ResultPage.size
        } else {
            let design: ResultCandidate
            if case .backbone(let id) = selection { design = matches.backbone(id)?.matches.first ?? first }
            else { design = selectedDesign ?? first }
            selection = .design(design.id)
            page = (matches.designPositions[design.id] ?? 0) / ResultPage.size
        }
    }

    private func toggleBackbone(_ family: ResultBackboneGroup) {
        if openedBackbone == family.id {
            openedBackbone = nil
        } else {
            openedBackbone = family.id
            childPage = selectedDesign.flatMap { design in
                design.family == family.id ? model.matches.childPositions[design.id] : nil
            }.map { $0 / ResultPage.size } ?? 0
        }
    }

    @ViewBuilder
    private func backboneRows(_ family: ResultBackboneGroup, metric: StudioResultMetric.Kind?) -> some View {
        let expanded = openedBackbone == family.id
        HStack(spacing: 6) {
            Button { toggleBackbone(family) } label: {
                Image(systemName: expanded ? "chevron.down" : "chevron.right")
                    .font(.caption.weight(.semibold)).frame(width: 19, height: 24)
            }
            .buttonStyle(.borderless)
            .accessibilityLabel((expanded ? "Collapse " : "Expand ") + family.title)
            Button {
                selection = .backbone(family.id)
                if !expanded { toggleBackbone(family) }
            } label: {
                VStack(alignment: .leading, spacing: 3) {
                    Text(family.title).font(.callout.weight(.semibold)).lineLimit(1).help(family.title)
                    Text("\(family.matches.count.formatted()) \(family.matches.count == 1 ? "match" : "matches")")
                        .font(.caption)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityHint("Show the backbone’s scores and cycle progression")
        }
        .tag(Selection.backbone(family.id))

        if expanded {
            let range = ResultPage(count: family.matches.count, requested: childPage).range
            ForEach(family.matches[range]) { candidate in
                candidateRow(candidate, metric: metric)
                    .padding(.leading, 24)
                    .tag(Selection.design(candidate.id))
            }
            ResultPageControls(count: family.matches.count, page: $childPage)
        }
    }

    private func update() {
        model.update(items: items, policy: policy, preferred: initialMetric, spatialRows: appliedSpatialRows,
                     progressionItems: progressionItems)
    }

    private func savePolicy() {
        if let data = try? JSONEncoder().encode(policy) { UserDefaults.standard.set(data, forKey: settingsKey) }
    }

    private var emptyMessage: String {
        if let message = policy.validationMessage { return message }
        if policy.spatial != nil && appliedSpatialRows.isEmpty {
            return "Open Filters and analyze the spatial criteria for this review."
        }
        return policy.mode == .saved
            ? "No designs in this selection passed the saved run criteria. Use Custom review to browse scored designs."
            : "Try relaxing a score cutoff or checking the search, stage and score source."
    }

    private func toggleFlag(_ id: String) {
        var value = shortlist.wrappedValue
        if let note = value.notes[id], !note.isEmpty {
            shortlistTab = .shortlist
            return
        }
        if value.notes[id] != nil { value.notes.removeValue(forKey: id) }
        else { value.notes[id] = "" }
        shortlist.wrappedValue = value
    }

    private func editFilters() {
        draft = policy
        presetName = ""
        showFilters = true
    }

    private func reviewBar(shown: [ResultCandidate], total: Int,
                           preferred: StudioResultMetric.Kind?) -> some View {
        HStack(spacing: 10) {
            Button(action: editFilters) {
                Label("Filters", systemImage: "line.3.horizontal.decrease.circle")
            }
            .fixedSize()
            .accessibilityIdentifier("hit-review-filters")

            if let chart = policy.scoreSelection {
                Button {
                    policy.scoreSelection = nil
                    savePolicy()
                    update()
                } label: {
                    Label("\(chart.metric.label) · \(chart.ranges.count) \(chart.ranges.count == 1 ? "range" : "ranges")",
                          systemImage: "xmark.circle")
                }
                .controlSize(.small)
                .help("Clear chart ranges: " + chart.ranges.map(\.label).joined(separator: ", "))
                .accessibilityHint("Clear the filter applied from the Overview chart")
            }
            ViewThatFits(in: .horizontal) {
                HStack(spacing: 8) {
                    Text(policy.mode == .saved ? "Saved hits" : "Custom review")
                        .font(.callout.weight(.medium))
                    if policy.mode == .custom && !policy.rules.isEmpty {
                        Text("\(policy.rules.count) score \(policy.rules.count == 1 ? "rule" : "rules")")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    if policy.spatial != nil {
                        Image(systemName: "scope").help("Spatial criteria enabled")
                            .accessibilityLabel("Spatial criteria enabled")
                    }
                    if let kind = policy.sortMetric ?? preferred {
                        Label(kind.label, systemImage: policy.descending ? "arrow.down" : "arrow.up")
                            .font(.caption).foregroundStyle(.secondary)
                            .help(policy.descending ? "Highest score first" : "Lowest score first")
                    }
                }.fixedSize()
                Text(policy.mode == .saved ? "Saved hits" : "Custom review")
                    .font(.callout.weight(.medium)).fixedSize()
                Color.clear.frame(width: 0, height: 0).accessibilityHidden(true)
            }
            Spacer(minLength: 4)
            if model.busy { ProgressView().controlSize(.small).accessibilityLabel("Updating matches") }
            Text("\(shown.count.formatted()) / \(total.formatted())")
                .font(.caption.monospacedDigit()).foregroundStyle(.secondary).fixedSize()
                .accessibilityLabel("\(shown.count) of \(total) designs match")
            Button { shortlistTab = .shortlist } label: {
                Label("Shortlist", systemImage: "flag")
            }
            .fixedSize()
            .help("Add filtered matches, review shortlisted designs, or export.")
            Button { shortlistTab = .comparison } label: {
                Label("Compare & Diversity", systemImage: "square.split.2x1")
            }
            .fixedSize()
            .help("Align or cluster matching structures or your shortlist.")
            .accessibilityLabel("Compare & Diversity")
            Button(exporting ? "Exporting…" : "Export CSV…") { export(shown) }
                .fixedSize()
                .help("Exports all matching designs across pages. Designs without a recorded sequence have an empty sequence cell.")
                .disabled(exporting || model.busy || shown.isEmpty || policy.validationMessage != nil)
                .popover(isPresented: Binding(get: { exportMessage != nil }, set: { if !$0 { exportMessage = nil } })) {
                    Text(exportMessage ?? "").padding()
                }
        }
        .lineLimit(1)
        .padding(.horizontal, 12).padding(.vertical, 8)
    }

    private func candidateRow(_ candidate: ResultCandidate, metric: StudioResultMetric.Kind?) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(candidate.name).font(.callout.weight(.medium)).lineLimit(2).help(candidate.name)
            HStack(spacing: 5) {
                if let metric {
                    if let score = candidate.metric(metric) {
                        Text("\(metric.label) \(score, format: .number.precision(.fractionLength(3)))")
                            .monospacedDigit().help(candidate.scoreOrigin(metric) ?? metric.explanation)
                    } else {
                        Text("Score unavailable").foregroundStyle(.secondary)
                    }
                }
                if candidate.savedHit == true {
                    Image(systemName: "checkmark.seal.fill").foregroundStyle(.tint)
                        .accessibilityLabel("Passed saved criteria").help("Passed saved run criteria")
                }
            }.font(.caption)
            if let metric, let source = candidate.scoreOrigin(metric) {
                Text(source).font(.caption2).foregroundStyle(.secondary).lineLimit(1)
                    .help(source)
            }
        }
        .padding(.vertical, 2)
        .accessibilityElement(children: .combine)
    }

    private func filterEditor(candidates: [ResultCandidate], metrics: [StudioResultMetric.Kind],
                              preferred: StudioResultMetric.Kind?) -> some View {
        let spatialDigest = draft.spatial?.digest
        let spatialDraftRows = spatial.rows.filter { $0.value.policy_sha256 == spatialDigest }
        let hasSpatialResults = draft.spatial == nil || !spatialDraftRows.isEmpty ||
            (draft.spatial == policy.spatial && !appliedSpatialRows.isEmpty)
        return VStack(alignment: .leading, spacing: 0) {
            Text("Review filters").font(.title2.bold()).padding(.horizontal, 18).padding(.vertical, 12)
            Divider()
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Picker("Include", selection: $draft.mode) {
                        Text("Saved hits").tag(ResultHitPolicy.Mode.saved)
                        Text("Custom review").tag(ResultHitPolicy.Mode.custom)
                    }.pickerStyle(.segmented)
                    presets
                    Text(draft.mode == .saved
                         ? "Start with designs that passed the run’s saved criteria."
                         : "Review scored designs using your own cutoffs. Every rule must pass.")
                        .font(.callout).foregroundStyle(.secondary)

                    if draft.mode == .custom {
                        ForEach($draft.rules) { $rule in
                            HStack {
                                Picker("Metric", selection: $rule.metric) {
                                    ForEach(sortedMetrics(metrics + [rule.metric]), id: \.self) { kind in
                                        Text(ResultAnalysis.metricLabel(kind)).tag(kind)
                                    }
                                }.help(rule.metric.explanation)
                                Picker("Comparison", selection: $rule.comparison) {
                                    ForEach(ResultHitPolicy.Comparison.allCases, id: \.self) { Text($0.rawValue).tag($0) }
                                }.labelsHidden().accessibilityLabel("Comparison").frame(width: 58)
                                TextField("Threshold", text: $rule.threshold).frame(width: 100)
                                    .accessibilityLabel("\(rule.metric.label) threshold")
                                Button {
                                    draft.rules.removeAll { $0.id == rule.id }
                                } label: { Image(systemName: "minus.circle") }
                                    .help("Remove rule").accessibilityLabel("Remove \(rule.metric.label) rule")
                            }
                        }
                        Button {
                            draft.rules.append(.init(metric: preferred ?? metrics.first ?? .ipsaeMinimum))
                        } label: { Label("Add score rule", systemImage: "plus") }
                        Text("A design needs a recorded score for each rule. Scores prefer the associated complex check when available.")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    if let chart = draft.scoreSelection {
                        HStack {
                            Text(chart.metric.label + " in " + chart.ranges.map(\.label).joined(separator: " or "))
                                .font(.caption)
                            Spacer()
                            Button("Clear chart ranges") { draft.scoreSelection = nil }
                        }
                    }

                    Divider()
                    HStack {
                        Picker("Sort by", selection: $draft.sortMetric) {
                            Text(preferred.map { "Default (\($0.label))" } ?? "Default").tag(Optional<StudioResultMetric.Kind>.none)
                            ForEach(sortedMetrics(metrics + [draft.sortMetric].compactMap { $0 }), id: \.self) { kind in
                                Text(kind.label).tag(Optional(kind))
                            }
                        }
                        Picker("Order", selection: $draft.descending) {
                            Text("Highest first").tag(true)
                            Text("Lowest first").tag(false)
                        }
                    }
                    HStack {
                        Text("Maximum per family")
                        TextField("Unlimited", text: $draft.maxPerFamily).frame(width: 84)
                            .accessibilityLabel("Maximum designs per family")
                        Text("Blank or 0 keeps every match").font(.caption).foregroundStyle(.secondary)
                    }

                    Divider()
                    ResultSpatialControls(policy: $draft.spatial, candidates: candidates, controller: spatial,
                        selectedPose: selectedDesign?.analysisSource)
                }
                .textFieldStyle(.roundedBorder)
                .padding(18)
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            Divider()
            VStack(alignment: .trailing, spacing: 7) {
                if let message = draft.validationMessage {
                    Text(message).font(.caption).foregroundStyle(.red)
                } else if !hasSpatialResults {
                    Text("Analyze the current spatial criteria before applying them.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                HStack {
                    Button("Reset to Saved Hits") { draft = ResultHitPolicy() }
                    Spacer()
                    Button("Cancel") { showFilters = false }.keyboardShortcut(.cancelAction)
                    Button("Apply Filters") {
                        let rows = draft.spatial == nil ? [:] :
                            (spatialDraftRows.isEmpty ? appliedSpatialRows : spatialDraftRows)
                        policy = draft
                        appliedSpatialRows = rows
                        savePolicy()
                        update()
                        showFilters = false
                    }
                    .buttonStyle(.borderedProminent)
                    .keyboardShortcut(.defaultAction)
                    .disabled(draft.validationMessage != nil || !hasSpatialResults || spatial.busy)
                }
            }.padding(14)
        }
        .frame(width: 720, height: 460)
    }

    private var presets: some View {
        HStack {
            Menu("Saved filters") {
                ForEach(shortlist.wrappedValue.presets) { preset in
                    Button(preset.name) { draft = preset.policy }
                }
                if shortlist.wrappedValue.presets.isEmpty { Text("No saved filters yet") }
                if !shortlist.wrappedValue.presets.isEmpty {
                    Divider()
                    Menu("Delete preset") {
                        ForEach(shortlist.wrappedValue.presets) { preset in
                            Button(preset.name) { shortlist.wrappedValue.presets.removeAll { $0.id == preset.id } }
                        }
                    }
                }
            }.fixedSize()
            TextField("Preset name", text: $presetName)
            Button("Save preset") {
                let name = presetName.trimmingCharacters(in: .whitespacesAndNewlines)
                var value = shortlist.wrappedValue
                value.presets.removeAll { $0.name.compare(name, options: .caseInsensitive) == .orderedSame }
                value.presets.append(.init(name: name, policy: draft))
                shortlist.wrappedValue = value
                presetName = ""
            }.disabled(presetName.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || draft.validationMessage != nil)
        }
    }

    private func sortedMetrics(_ metrics: [StudioResultMetric.Kind]) -> [StudioResultMetric.Kind] {
        Array(Set(metrics)).sorted { $0.label < $1.label }
    }

    private func export(_ candidates: [ResultCandidate]) {
        let panel = NSSavePanel()
        panel.allowedContentTypes = [.commaSeparatedText]
        panel.nameFieldStringValue = root.lastPathComponent + "_hits.csv"
        guard panel.runModal() == .OK, let url = panel.url else { return }
        exporting = true
        let mode = policy.mode.rawValue
        Task {
            let error = await Task.detached(priority: .utility) { () -> String? in
                do {
                    try ResultAnalysis.csv(candidates, mode: mode).write(to: url, atomically: true, encoding: .utf8)
                    return nil
                } catch { return error.localizedDescription }
            }.value
            exporting = false
            if let error { exportError = error }
            else { exportMessage = "Saved \(candidates.count) designs to \(url.lastPathComponent)." }
        }
    }
}
