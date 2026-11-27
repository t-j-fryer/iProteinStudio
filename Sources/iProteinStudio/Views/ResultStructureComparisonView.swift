import CryptoKit
import SwiftUI
import WebKit

struct ResultStructureComparisonView: View {
    let reference: StudioResultItem
    let mobile: StudioResultItem
    @Environment(\.dismiss) private var dismiss
    @State private var chainIDs = ""
    @State private var alignment: [String]?
    @State private var measured: [String] = []
    @StateObject private var analysis = ResultDiversityAnalysis()

    var body: some View {
        let chains = Self.chains(chainIDs)
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("Compare structures").font(.title2.bold())
                Spacer()
                Button("Done") { dismiss() }.keyboardShortcut(.cancelAction)
            }
            HStack {
                TextField("Reference chain IDs, separated by commas", text: $chainIDs)
                    .textFieldStyle(.roundedBorder)
                    .onSubmit { if !chains.isEmpty { fit(chains, measure: chains) } }
                Button("Fit to reference") { fit(chains, measure: chains) }.disabled(chains.isEmpty)
                if alignment != nil { Button("Side by side") { alignment = nil; analysis.cancel() } }
            }
            if !mobile.recordedDesignChains.isEmpty {
                HStack {
                    Button("Binder shape") { fit(mobile.recordedDesignChains, measure: mobile.recordedDesignChains) }
                    if !mobile.recordedTargetChains.isEmpty {
                        Button("Target-relative pose") { fit(mobile.recordedTargetChains, measure: mobile.recordedDesignChains) }
                    }
                }
            }
            Text("Fits Cα atoms with matching author residue IDs on the specified chains. The left structure is the reference.")
                .font(.caption).foregroundStyle(.secondary)
            if let alignment {
                Label("Fitted on chains \(alignment.joined(separator: ", ")) · use the frame slider or Overlay",
                      systemImage: "scope").font(.caption)
                if let distance = analysis.report?.distances.first {
                    Label("\(distance.rmsd.formatted(.number.precision(.fractionLength(3)))) Å Cα RMSD · \(distance.residues) matched on \(measured.joined(separator: ", "))"
                          + (distance.substitutions.map { " · \($0) substitutions" } ?? ""), systemImage: "equal.circle")
                        .font(.caption).accessibilityIdentifier("comparison-distance")
                } else if let issue = analysis.error ?? analysis.report?.issues.first {
                    Text(issue).font(.caption).foregroundStyle(.orange).lineLimit(2)
                }
                StructureTrajectoryViewer(frames: [
                    .init(id: reference.id, label: "Reference · " + reference.title, structurePath: reference.structureURL.path),
                    .init(id: mobile.id, label: "Comparison · " + mobile.title, structurePath: mobile.structureURL.path)
                ], alignmentChains: alignment)
                .id(alignment)
            } else {
                HSplitView {
                    pose(reference, label: "Reference")
                    pose(mobile, label: "Comparison")
                }
            }
        }
        .padding(18)
        .frame(width: 900, height: 590)
        .onDisappear { analysis.cancel() }
    }

    private func fit(_ chains: [String], measure: [String]) {
        alignment = chains
        measured = measure
        analysis.calculate(poses: [reference, mobile], fit: chains, measure: measure)
    }

    private func pose(_ item: StudioResultItem, label: String) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(label + " · " + item.title).font(.headline).lineLimit(1)
            Text(item.scoreSource + " · " + item.artifactRole.label)
                .font(.caption).foregroundStyle(.secondary)
            StructurePreview(structurePath: item.structureURL.path)
        }.frame(minWidth: 365, maxWidth: .infinity, maxHeight: .infinity)
    }

    static func chains(_ text: String) -> [String] {
        Array(Set(text.split(whereSeparator: { $0 == "," || $0.isWhitespace }).map(String.init))).sorted()
    }
}

struct ResultDiversityView: View {
    let candidates: [ResultCandidate]
    let exportRepresentatives: ([ResultCandidate], ResultShortlistExport.Diversity) -> Void
    @Environment(\.dismiss) private var dismiss
    @StateObject private var analysis = ResultDiversityAnalysis()
    @State private var targetAligned = false
    @State private var binderChains = ""
    @State private var targetChains = ""
    @State private var cutoff = "2.0"
    @State private var fittedLabel = ""
    @State private var fittedChains: [String] = []
    @State private var measuredChains: [String] = []

    var body: some View {
        let binder = ResultStructureComparisonView.chains(binderChains)
        let target = ResultStructureComparisonView.chains(targetChains)
        let fit = targetAligned ? target : binder
        let validChains = !binder.isEmpty && !fit.isEmpty && (!targetAligned || Set(binder).isDisjoint(with: target))
        let value = Double(cutoff).flatMap { $0.isFinite && $0 > 0 ? $0 : nil }
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("Structure diversity").font(.title2.bold())
                Spacer()
                Button("Done") { dismiss() }.keyboardShortcut(.cancelAction)
            }
            Picker("Compare", selection: $targetAligned) {
                Text("Binder backbone shape").tag(false)
                Text("Target-aligned binder pose").tag(true)
            }.pickerStyle(.segmented)
            HStack {
                TextField("Binder chain IDs", text: $binderChains)
                    .accessibilityLabel("Binder chain IDs")
                if targetAligned {
                    TextField("Target chain IDs", text: $targetChains)
                        .accessibilityLabel("Target chain IDs")
                }
                Button("Calculate distances") {
                    fittedLabel = (targetAligned ? "Target-aligned" : "Binder-only")
                        + " · fit " + fit.joined(separator: ", ") + " · measure " + binder.joined(separator: ", ")
                    fittedChains = fit
                    measuredChains = binder
                    analysis.calculate(candidates: candidates, fit: fit, measure: binder)
                }
                .buttonStyle(.borderedProminent)
                .disabled(!validChains || analysis.busy)
            }.textFieldStyle(.roundedBorder)
            Text("Compares the shortlisted poses with identical author Cα residue IDs on selected chains. Each group contains only pairs within the cutoff. Representatives follow the review ranking.")
                .font(.caption).foregroundStyle(.secondary)
            if analysis.busy { ProgressView("Comparing \(candidates.count) poses…") }
            if let message = analysis.error { Text(message).foregroundStyle(.orange) }
            if let report = analysis.report {
                HStack {
                    Text(fittedLabel).font(.callout.weight(.semibold))
                    Spacer()
                    Text("Cutoff (Å)")
                    TextField("Å", text: $cutoff).textFieldStyle(.roundedBorder).frame(width: 70)
                }
                if let value {
                    let groups = report.groups(cutoff: value, count: candidates.count)
                    let compared = Set(groups.flatMap { $0 })
                    HStack {
                        Text("\(groups.count) groups · \(compared.count) of \(candidates.count) poses compared")
                            .font(.caption.monospacedDigit())
                        Spacer()
                        Button("Export representatives…") {
                            let receipt = ResultShortlistExport.Diversity(fitChains: fittedChains,
                                measuredChains: measuredChains, cutoffAngstrom: value,
                                minimumMatchedResidues: report.distances.map(\.residues).min(),
                                orderedCohort: candidates.map(\.id),
                                clusters: groups.map { $0.map { candidates[$0].id } })
                            exportRepresentatives(groups.compactMap(\.first).map { candidates[$0] }, receipt)
                        }.disabled(groups.isEmpty)
                    }
                    List {
                        ForEach(Array(groups.enumerated()), id: \.offset) { _, members in
                            if let first = members.first {
                                DisclosureGroup {
                                    ForEach(members, id: \.self) { index in Text(candidates[index].name) }
                                } label: {
                                    Text(candidates[first].name + " · \(members.count) member\(members.count == 1 ? "" : "s")").lineLimit(1)
                                }
                            }
                        }
                        if compared.count < candidates.count {
                            Section("Excluded poses") {
                                ForEach(candidates.indices.filter { !compared.contains($0) }, id: \.self) { Text(candidates[$0].name) }
                            }
                        }
                    }
                    if let coverage = report.distances.map(\.residues).min() {
                        Text("At least \(coverage) matched Cα atoms per evaluated pair.").font(.caption)
                    }
                }
                if !report.issues.isEmpty {
                    DisclosureGroup("Unavailable comparisons (\(report.issues.count))") {
                        ScrollView {
                            VStack(alignment: .leading) {
                                ForEach(Array(report.issues.enumerated()), id: \.offset) { Text($0.element) }
                            }
                        }.frame(maxHeight: 90)
                    }.font(.caption)
                }
            } else { Spacer() }
        }
        .padding(18)
        .frame(width: 740, height: 510)
        .onDisappear { analysis.cancel() }
    }
}

@MainActor
private final class ResultDiversityAnalysis: NSObject, ObservableObject, WKNavigationDelegate {
    struct Report: Decodable {
        struct Distance: Decodable {
            let i: Int; let j: Int; let rmsd: Double; let residues: Int
            let substitutions: Int?
        }
        let distances: [Distance]
        let issues: [String]

        func groups(cutoff: Double, count: Int) -> [[Int]] {
            var measured: [[Int: Double]] = Array(repeating: [:], count: count)
            for row in distances where measured.indices.contains(row.i) && measured.indices.contains(row.j) {
                measured[row.i][row.j] = row.rmsd
                measured[row.j][row.i] = row.rmsd
            }
            // Use the largest comparable cohort, then retain review rank within it.
            guard let anchor = measured.indices.max(by: {
                measured[$0].count == measured[$1].count ? $0 > $1 : measured[$0].count < measured[$1].count
            }), !measured[anchor].isEmpty else { return [] }
            let candidates = ([anchor] + measured[anchor].keys).sorted()
            var groups: [[Int]] = []
            for candidate in candidates {
                if let index = groups.firstIndex(where: { members in
                    members.allSatisfy { (measured[$0][candidate] ?? .infinity) <= cutoff }
                }) {
                    groups[index].append(candidate)
                } else { groups.append([candidate]) }
            }
            return groups
        }
    }

    @Published private(set) var report: Report?
    @Published private(set) var error: String?
    @Published private(set) var busy = false
    private var web: WKWebView?
    private var request: (payloads: [[String: String]], fit: [String], measure: [String])?
    private var task: Task<Void, Never>?
    private var current = UUID()
    private struct CacheKey: Hashable {
        let sources: [String]
        let fit: [String]
        let measure: [String]
    }
    private var pendingKey: CacheKey?
    private var cache: [CacheKey: Report] = [:]

    func calculate(candidates: [ResultCandidate], fit: [String], measure: [String]) {
        let poses = candidates.compactMap(\.analysisSource)
        guard poses.count == candidates.count else {
            cancel()
            error = "Flag 2–24 designs with recorded structures."
            return
        }
        calculate(poses: poses, fit: fit, measure: measure)
    }

    func calculate(poses: [StudioResultItem], fit: [String], measure: [String]) {
        cancel()
        guard (2...24).contains(poses.count), let directory = AppPaths.webRoot else {
            error = "Select 2–24 recorded structures."
            return
        }
        error = nil
        report = nil
        busy = true
        let id = current
        task = Task {
            do {
                let (payloads, sources) = try await Task.detached(priority: .utility) {
                    var sources: [String] = []
                    var totalBytes = 0
                    let payloads = try poses.map { pose -> [String: String] in
                        guard let stamp = ResultFileStamp.read(pose.structureURL),
                              pose.coordinateStamp == nil || pose.coordinateStamp == stamp else {
                            throw CocoaError(.fileReadUnknown, userInfo: [NSLocalizedDescriptionKey: "Refresh the changed structure for \(pose.title)."])
                        }
                        let data = try Data(contentsOf: pose.structureURL)
                        totalBytes += data.count
                        guard data.count <= 8_000_000, totalBytes <= 32_000_000,
                              ResultFileStamp.read(pose.structureURL) == stamp else {
                            throw CocoaError(.fileReadUnknown, userInfo: [NSLocalizedDescriptionKey: "A structure changed or the cohort exceeds the 32 MB analysis budget."])
                        }
                        let digest = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
                        sources.append(pose.id + "|" + digest)
                        return ["name": pose.title, "encoded": data.base64EncodedString(),
                                "format": pose.structureURL.pathExtension.lowercased()]
                    }
                    return (payloads, sources)
                }.value
                guard current == id, !Task.isCancelled else { return }
                let key = CacheKey(sources: sources, fit: fit, measure: measure)
                if let report = cache[key] {
                    self.report = report
                    busy = false
                    return
                }
                pendingKey = key
                request = (payloads, fit, measure)
                let web = WKWebView(frame: .zero)
                self.web = web
                web.navigationDelegate = self
                web.loadFileURL(directory.appendingPathComponent("py2dmol/viewer.html"), allowingReadAccessTo: directory)
            } catch {
                guard current == id else { return }
                self.error = error.localizedDescription
                busy = false
            }
        }
    }

    func cancel() {
        current = UUID()
        task?.cancel()
        web?.stopLoading()
        web?.navigationDelegate = nil
        web = nil
        request = nil
        pendingKey = nil
        busy = false
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        guard let request, webView === web else { return }
        let id = current
        task = Task {
            do {
                let value = try await webView.callAsyncJavaScript("return studioCompareBackbones(payloads, fit, measure)",
                    arguments: ["payloads": request.payloads, "fit": request.fit, "measure": request.measure],
                    in: nil, contentWorld: .page)
                guard current == id else { return }
                guard let json = value as? String else { throw CocoaError(.coderReadCorrupt) }
                let decoded = try JSONDecoder().decode(Report.self, from: Data(json.utf8))
                report = decoded
                if let pendingKey {
                    if cache.count >= 2 { cache.removeAll() }
                    cache[pendingKey] = decoded
                }
            } catch {
                guard current == id else { return }
                self.error = error.localizedDescription
            }
            cancel()
        }
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        self.error = error.localizedDescription
        cancel()
    }
}
