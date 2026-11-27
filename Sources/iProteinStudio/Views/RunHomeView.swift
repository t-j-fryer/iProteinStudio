import SwiftUI

/// A stable destination for live and saved runs. Run-specific actions stay
/// together while the results browser owns the structure and filter state.
struct RunHomeView: View {
    let request: RunResultsWindowRequest
    @EnvironmentObject private var app: AppState
    @ObservedObject private var jobs = JobCenter.shared
    @ObservedObject var history: RunHistoryStore
    @State private var logJob: ManagedJob?
    @State private var showFiles = false
    @State private var showReuse = false
    @State private var workflowName = ""
    @State private var message: String?
    @State private var availableFiles: [URL] = []
    @State private var reusable: SavedDesignWorkflow?
    @State private var loadingLog = false
    @State private var showComparison = false

    private var root: URL { request.root }
    private var job: ManagedJob? {
        jobs.jobs.first { $0.output?.standardizedFileURL.path == root.standardizedFileURL.path }
    }
    private var record: StudioRunRecord? {
        history.runs.first { $0.root.standardizedFileURL.path == root.standardizedFileURL.path }
    }

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 10) {
                Image(systemName: record?.state.systemImage ?? "rectangle.portrait.and.arrow.forward")
                    .foregroundStyle(.tint)
                VStack(alignment: .leading, spacing: 3) {
                    Text(record?.name ?? request.title).font(.headline).lineLimit(1)
                    if let status = job?.displayStatus ?? record?.state.label {
                        Text(status + ((job?.stage).map { " · " + $0 } ?? ""))
                            .font(.caption).foregroundStyle(.secondary)
                    }
                }
                Spacer()
                if job != nil || record?.managedJobID != nil {
                    Button("Progress & Logs", action: openLogs).disabled(loadingLog)
                }
                if let record, record.isResumable {
                    Button("Resume") { app.resumeSavedRun(record) }
                        .disabled(!app.canResumeSavedRun(record))
                        .help("Continue this run from its saved settings and checkpoints.")
                }
                Menu("Files & Settings") {
                    Button("Reveal run folder") { NSWorkspace.shared.activateFileViewerSelecting([root]) }
                    ForEach(availableFiles, id: \.self) { file in
                        Button("Copy " + file.lastPathComponent) { copy(file) }
                    }
                    if reusable != nil {
                        Button("Use settings from this run…") {
                            workflowName = record?.name ?? root.lastPathComponent
                            showReuse = true
                        }
                    }
                }.fixedSize()
                if request.workflow == .rfd4 && !comparisonRuns.isEmpty && (job?.status == "completed" || record?.state == .completed) {
                    Button("Compare campaigns…") { showComparison = true }
                }
            }.padding(.horizontal, 14).padding(.vertical, 8)
            if let detail = job?.error ?? job?.message, job?.isActive == true || job?.status == "failed" {
                Text(detail).font(.caption).textSelection(.enabled).lineLimit(2)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.horizontal, 14).padding(.bottom, 6)
            }
            Divider()
            RunResultsView(root: root, workflow: request.workflow, title: record?.name ?? request.title,
                           embedded: true, showsRunTitle: false)
        }
        .task {
            jobs.start()
            await jobs.refresh()
            history.refresh(projects: app.projects)
            loadSettings()
        }
        .sheet(item: $logJob) { JobProgressView(job: $0) }
        .sheet(isPresented: $showComparison) {
            ResultCampaignComparisonView(current: .init(root: root, title: record?.name ?? request.title), available: comparisonRuns)
        }
        .alert("Save a reusable workflow", isPresented: $showReuse) {
            TextField("Workflow name", text: $workflowName)
            Button("Save") { reuse() }
            Button("Cancel", role: .cancel) {}
        } message: { Text("The workflow will appear in Design. Open it to review and edit its inputs before starting a separate run.") }
        .alert("Run settings", isPresented: Binding(get: { message != nil }, set: { if !$0 { message = nil } })) {
            Button("OK") { message = nil }
        } message: { Text(message ?? "") }
    }

    private var comparisonRuns: [ResultCampaignComparisonView.Run] {
        history.runs.filter {
            $0.root.standardizedFileURL.path != root.standardizedFileURL.path
                && $0.workflow == .rfd4 && $0.state == .completed && $0.hasViewableResults
        }.map { .init(root: $0.root, title: $0.projectName + " · " + $0.name) }
    }

    private func openLogs() {
        if let job { logJob = job; return }
        guard let id = record?.managedJobID else { return }
        loadingLog = true
        Task {
            do { logJob = try await BrokerClient.call(["job-status", id], as: ManagedJob.self) }
            catch { message = error.localizedDescription }
            loadingLog = false
        }
    }

    private func copy(_ file: URL) {
        guard let text = try? String(contentsOf: file, encoding: .utf8) else {
            message = "Could not read the saved settings."
            return
        }
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(text, forType: .string)
    }

    private func loadSettings() {
        let names = ["studio_rfd4_request.json", "rfd4_config.json", "studio_run.json",
                     "prediction_config.json", "nise_config.json", "studio_rfd3_request.json"]
        availableFiles = names.map { root.appendingPathComponent($0) }
            .filter { FileManager.default.fileExists(atPath: $0.path) }
        reusable = reusableSettings()
    }

    private func reusableSettings() -> SavedDesignWorkflow? {
        func data(_ name: String) -> Data? { try? Data(contentsOf: root.appendingPathComponent(name)) }
        let decoder = JSONDecoder()
        let name = record?.name ?? root.lastPathComponent
        switch request.workflow {
        case .rfd4:
            guard let bytes = data("studio_rfd4_request.json"),
                  let form = try? decoder.decode(RFD4Request.self, from: bytes) else { return nil }
            let intention: DesignIntention
            switch form.task {
            case .monomer: intention = .monomer
            case .protein: intention = .minibinder
            case .ligand: intention = .smallMolecule
            case .nanobody: intention = .nanobody
            case .motif, .annotated: intention = .motif
            case .partial, .inverse: intention = .optimize
            }
            return .init(name: name, intention: intention, route: .rfd4, parameters: bytes)
        case .iterative:
            guard let bytes = data("studio_run.json"),
                  let form = (try? decoder.decode(StudioRunManifest.self, from: bytes))?.request,
                  let encoded = try? JSONEncoder().encode(form) else { return nil }
            let intention: DesignIntention = form.targetKind == .ligand ? .smallMolecule :
                form.designType == .nanobody ? .nanobody : .minibinder
            return .init(name: name, intention: intention, route: .proteinHunter, parameters: encoded)
        case .nise:
            struct Saved: Decodable { let request: NISERequest }
            guard let bytes = data("nise_config.json"),
                  let form = (try? decoder.decode(Saved.self, from: bytes))?.request,
                  let encoded = try? JSONEncoder().encode(form) else { return nil }
            return .init(name: name, intention: .smallMolecule, route: .nise, parameters: encoded)
        default: return nil
        }
    }

    private func reuse() {
        guard app.storageAvailable, let template = reusable else { return }
        let name = workflowName.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !name.isEmpty else { message = "Enter a name for the saved workflow."; return }
        app.savedWorkflows.append(.init(name: name, intention: template.intention,
                                        route: template.route, parameters: template.parameters))
        if app.save() { message = "Saved “\(name)” in Design." }
    }
}
