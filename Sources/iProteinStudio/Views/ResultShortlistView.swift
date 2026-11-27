import AppKit
import CryptoKit
import SwiftUI
import UniformTypeIdentifiers

struct ResultShortlist: Codable, Equatable {
    struct Preset: Codable, Identifiable, Equatable {
        var id = UUID()
        let name: String
        let policy: ResultHitPolicy
    }

    /// A present key marks a candidate even before a note is entered.
    var notes: [String: String] = [:]
    var presets: [Preset] = []
}

struct ResultShortlistView: View {
    enum Tab: String {
        case shortlist = "Shortlist"
        case comparison = "Compare & Diversity"
    }

    @State private var tab: Tab
    let candidates: [ResultCandidate]
    let matches: [ResultCandidate]
    let root: URL
    let policy: ResultHitPolicy
    @Binding var shortlist: ResultShortlist
    @Environment(\.dismiss) private var dismiss
    @State private var selected: String?
    @State private var reference: String?
    @State private var comparison: String?
    @State private var more: Int = 25
    @State private var working = false
    @State private var message: String?
    @State private var compare = false
    @State private var diversity = false
    @State private var diversityInputs: [ResultCandidate] = []
    @State private var showRunRecord = false
    @State private var runRecordContent = ResultShortlistExport.Content()
    @State private var shortlistLimit = ""
    @State private var comparisonFromMatches = true
    @State private var comparisonLimit = "24"

    init(candidates: [ResultCandidate], matches: [ResultCandidate], root: URL, policy: ResultHitPolicy,
         initialTab: Tab = .shortlist, shortlist: Binding<ResultShortlist>) {
        self.candidates = candidates
        self.matches = matches
        self.root = root
        self.policy = policy
        _shortlist = shortlist
        _tab = State(initialValue: initialTab)
    }

    private var entries: [ResultCandidate] {
        candidates.filter { shortlist.notes[$0.id] != nil }
            .sorted { $0.name.localizedStandardCompare($1.name) == .orderedAscending }
    }

    var body: some View {
        let available = entries
        let pool = tab == .comparison ? (comparisonFromMatches ? matches : ranking(available)).filter { $0.analysisSource != nil } : []
        let limit = Int(comparisonLimit.trimmingCharacters(in: .whitespacesAndNewlines))
        let eligible = limit.flatMap { (2...24).contains($0) ? Array(pool.prefix($0)) : nil } ?? []
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Picker("Review designs", selection: $tab) {
                    Text(Tab.shortlist.rawValue).tag(Tab.shortlist)
                    Text(Tab.comparison.rawValue).tag(Tab.comparison)
                }.pickerStyle(.segmented).labelsHidden().frame(maxWidth: 290)
                Spacer()
                Text("\(available.count) available · \(shortlist.notes.count) shortlisted")
                    .font(.caption).foregroundStyle(.secondary)
                Button("Done") { dismiss() }.keyboardShortcut(.cancelAction)
            }
            if available.count != shortlist.notes.count {
                Text("Some flagged designs are outside the current run search or have no available records.")
                    .font(.caption).foregroundStyle(.secondary)
            }
            if let message { Text(message).font(.caption).textSelection(.enabled) }
            if tab == .comparison {
                comparisonControls(eligible, availableCount: pool.count)
            } else {
                shortlistControls(available)
            }
        }.padding(18).frame(width: 730, height: 520)
        .sheet(isPresented: $diversity) {
            ResultDiversityView(candidates: diversityInputs) { representatives, provenance in
                export(representatives, diversity: provenance)
            }
        }
        .sheet(isPresented: $compare) {
            if let first = pose(eligible, id: reference), let second = pose(eligible, id: comparison) {
                ResultStructureComparisonView(reference: first, mobile: second)
            }
        }
        .sheet(isPresented: $showRunRecord) {
            VStack(alignment: .leading, spacing: 12) {
                Text("Export run record").font(.title2.bold())
                Text("Choose what to include for the \(available.count) flagged designs.")
                Toggle("Review scores, notes, and saved decisions", isOn: $runRecordContent.review)
                Toggle("Design sequences", isOn: $runRecordContent.sequences)
                Toggle("Selected coordinate files", isOn: $runRecordContent.structures)
                Toggle("Saved run settings and receipts", isOn: $runRecordContent.settings)
                Toggle("Files captured in the run’s Imports folder", isOn: $runRecordContent.inputs)
                Text("Coordinates and settings can contain sequence or target information. Captured inputs may include alignments and local filenames. Review the ZIP before sharing.")
                    .font(.caption).foregroundStyle(.secondary)
                HStack {
                    Button("Cancel", role: .cancel) { showRunRecord = false }
                    Spacer()
                    Button("Save ZIP…") {
                        showRunRecord = false
                        export(available, content: runRecordContent)
                    }.buttonStyle(.borderedProminent).disabled(!runRecordContent.hasSelection)
                }
            }.padding(24).frame(width: 465)
        }
    }

    private func shortlistControls(_ available: [ResultCandidate]) -> some View {
        let raw = shortlistLimit.trimmingCharacters(in: .whitespacesAndNewlines)
        let limit = raw.isEmpty ? matches.count : Int(raw)
        let leading = limit.flatMap { $0 > 0 ? matches.prefix($0) : nil } ?? matches.prefix(0)
        let additions = leading.filter { shortlist.notes[$0.id] == nil }
        return VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("\(matches.count.formatted()) filtered matches").font(.callout)
                Spacer()
                Text("Top matches")
                TextField("All", text: $shortlistLimit).textFieldStyle(.roundedBorder).frame(width: 74)
                    .accessibilityLabel("Maximum matches to shortlist")
                    .help("Blank adds all matches. Matches follow the sort order and per-family limit in Hits.")
                Button("Add \(additions.count.formatted()) to shortlist") {
                    var value = shortlist
                    for candidate in additions { value.notes[candidate.id] = "" }
                    shortlist = value
                }
                .disabled(additions.isEmpty)
            }
            if !raw.isEmpty && (limit ?? 0) < 1 {
                Text("Enter a positive count or leave blank for all matches.")
                    .font(.caption).foregroundStyle(.secondary)
            }
            Divider()
            HStack {
                Text("Shortlisted designs").font(.title2.bold())
                Spacer()
                Button("Export ZIP…") { export(available) }.disabled(working || available.isEmpty)
                Button("Run record…") {
                    runRecordContent = .init()
                    showRunRecord = true
                }.disabled(working || available.isEmpty)
            }
            if available.isEmpty {
                ContentUnavailableView("No shortlisted designs", systemImage: "flag",
                    description: Text("Add filtered matches above or flag a design in Hits."))
            } else {
                List(selection: $selected) {
                    ForEach(available.prefix(more)) { row in
                        HStack {
                            Label(row.name, systemImage: "flag.fill").lineLimit(1)
                            Spacer()
                            Button("Remove") {
                                shortlist.notes.removeValue(forKey: row.id)
                                if selected == row.id { selected = nil }
                            }.buttonStyle(.borderless)
                        }.tag(row.id)
                    }
                    if available.count > more {
                        Button("Show next 25") { more += 25 }.buttonStyle(.borderless)
                    }
                }
                if let selected, let note = shortlist.notes[selected] {
                    TextField("Note for selected design", text: Binding(
                        get: { shortlist.notes[selected] ?? note },
                        set: { shortlist.notes[selected] = $0 }
                    ), axis: .vertical)
                    .textFieldStyle(.roundedBorder).lineLimit(2...4)
                }
            }
        }
    }

    private func comparisonControls(_ eligible: [ResultCandidate], availableCount: Int) -> some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack {
                Picker("Use", selection: $comparisonFromMatches) {
                    Text("Filtered matches").tag(true)
                    Text("Shortlist").tag(false)
                }
                Spacer()
                Text("Top structures")
                TextField("24", text: $comparisonLimit).textFieldStyle(.roundedBorder).frame(width: 65)
                    .accessibilityLabel("Maximum structures to compare")
                    .help("Enter 2–24. Filtered matches follow the sort order and per-family limit in Hits.")
                Text("\(eligible.count.formatted()) of \(availableCount.formatted())")
                    .font(.caption).foregroundStyle(.secondary).monospacedDigit()
            }
            if eligible.count < 2 {
                ContentUnavailableView("Choose at least two structures", systemImage: "square.split.2x1",
                    description: Text(availableCount < 2
                        ? "Adjust the Hits filters or choose a shortlist with two or more structures."
                        : "Enter a count from 2 to 24."))
            } else {
                VStack(alignment: .leading, spacing: 9) {
                    Text("Compare two structures").font(.headline)
                    Text("View them side by side or fit them to selected reference chains.")
                        .font(.callout).foregroundStyle(.secondary)
                    HStack {
                        posePicker("Reference", selection: $reference, candidates: eligible)
                        posePicker("Comparison", selection: $comparison, candidates: eligible)
                    }
                    Button("Compare structures") { compare = true }
                        .buttonStyle(.borderedProminent)
                        .disabled(reference == comparison || pose(eligible, id: reference) == nil || pose(eligible, id: comparison) == nil)
                }
                Divider()
                VStack(alignment: .leading, spacing: 9) {
                    Text("Structure diversity").font(.headline)
                    Text("Group the selected structures by binder shape or target-aligned pose.")
                        .font(.callout).foregroundStyle(.secondary)
                    Button("Open diversity analysis") {
                        diversityInputs = eligible
                        diversity = true
                    }
                }
                Spacer(minLength: 0)
            }
        }
        .task(id: eligible.map(\.id)) {
            if pose(eligible, id: reference) == nil { reference = eligible.first?.id }
            if pose(eligible, id: comparison) == nil || comparison == reference {
                comparison = eligible.first(where: { $0.id != reference })?.id
            }
        }
    }

    private func ranking(_ available: [ResultCandidate]) -> [ResultCandidate] {
        let metric = policy.sortMetric ?? ResultAnalysis.defaultMetric(in: available.flatMap(\.items))
        return available.sorted { a, b in
            let x = metric.flatMap(a.metric), y = metric.flatMap(b.metric)
            if let x, let y, x != y { return policy.descending ? x > y : x < y }
            if (x == nil) != (y == nil) { return x != nil }
            return a.id < b.id
        }
    }

    private func posePicker(_ title: String, selection: Binding<String?>, candidates: [ResultCandidate]) -> some View {
        Picker(title, selection: selection) {
            Text("Choose a design").tag(String?.none)
            ForEach(candidates.prefix(250)) { row in
                Text(row.name).tag(Optional(row.id)).disabled(row.analysisSource == nil)
            }
        }
    }

    private func pose(_ items: [ResultCandidate], id: String?) -> StudioResultItem? {
        items.first { $0.id == id }?.analysisSource
    }

    private func export(_ candidates: [ResultCandidate], diversity: ResultShortlistExport.Diversity? = nil,
                        content: ResultShortlistExport.Content? = nil) {
        let panel = NSSavePanel()
        panel.allowedContentTypes = [.zip]
        panel.nameFieldStringValue = root.lastPathComponent + (content == nil ? "_shortlist.zip" : "_run-record.zip")
        guard panel.runModal() == .OK, let destination = panel.url else { return }
        let currentNotes = shortlist.notes
        working = true
        message = nil
        Task {
            do {
                try await Task.detached(priority: .utility) {
                    try ResultShortlistExport.write(candidates, notes: currentNotes, policy: policy, diversity: diversity,
                                                    runRoot: root, content: content, to: destination)
                }.value
                message = "Saved \(candidates.count) designs to \(destination.lastPathComponent)."
            } catch {
                message = "Export failed. \(error.localizedDescription)"
            }
            working = false
        }
    }
}
