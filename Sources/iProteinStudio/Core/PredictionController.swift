import Foundation
import Combine

/// Runs a batch of folds and reports progress.
///
/// Studio contributes the batching policy here rather than the folding: which
/// alignments already exist, how jobs group into shapes, and how many processes
/// each engine wants. The folding itself is the same backends the design tabs use.
@MainActor
final class PredictionController: ObservableObject {
    @Published var phase: RunPhase = .idle
    @Published var progress: Double = 0
    @Published var currentMessage = ""
    @Published var log: [String] = []
    @Published var outputRoot: URL?
    /// Set once the run reports it, so the UI can say how much network work was avoided.
    @Published var cacheHits: String?

    private var runner: ProcessRunner?
    private var configURL: URL?
    private let job = ManagedJobSession()
    private(set) var projectSlug = ""

    var isRunning: Bool { if case .running = phase { return true }; return false }
    var canStartAnother: Bool { !isRunning || job.id != nil }
    var observedJobID: String? { job.id }

    @discardableResult
    func prepareNewRun() -> Bool {
        guard canStartAnother else { return false }
        job.detach()
        phase = .idle; outputRoot = nil; configURL = nil; projectSlug = ""
        progress = 0; currentMessage = ""; log = []; cacheHits = nil
        return true
    }

    // MARK: Parsing sequences

    /// Turn pasted text or a chosen file into jobs, without running anything.
    func buildJobs(request: PredictionRequest, workDir: URL,
                   completion: @escaping ([FoldJob], [String], String?) -> Void) {
        let python = ControlPython.executable(root: AppPaths.support)
        guard AppPaths.fm.fileExists(atPath: python.path) else {
            completion([], [], "The macOS Python runtime is unavailable. Re-run Setup so the command-line tools can be repaired.")
            return
        }
        AppPaths.stageRFD3Scripts()

        // Pasted text is written to a file so one parser handles both routes and
        // there is exactly one definition of what a valid input looks like.
        let source: URL
        if !request.sequenceFile.isEmpty {
            source = URL(fileURLWithPath: request.sequenceFile)
        } else {
            do {
                try AppPaths.fm.createDirectory(at: workDir, withIntermediateDirectories: true)
            } catch {
                completion([], [], "Could not create the prediction input folder: \(error.localizedDescription)")
                return
            }
            source = workDir.appendingPathComponent("pasted.fasta")
            do {
                try Self.asFASTA(request.pastedSequences).write(to: source, atomically: true, encoding: .utf8)
            } catch {
                completion([], [], "Could not save the pasted sequences: \(error.localizedDescription)")
                return
            }
        }

        var args = [AppPaths.parseSequencesScript.path, source.path,
                    "--mode", request.pairing.rawValue,
                    "--binder-msa", request.binderMSA.rawValue,
                    "--partner-msa", request.partnerMSA.rawValue]
        if request.pairing == .shared {
            if !request.partnerSmiles.trimmingCharacters(in: .whitespaces).isEmpty {
                args += ["--partner-smiles", request.partnerSmiles]
            } else {
                args += ["--partner", request.partnerSequence]
            }
        }

        var buffer: [String] = []
        let runner = ProcessRunner()
        self.runner = runner
        runner.launch(
            executable: python, arguments: args,
            environment: CommandBuilder.environment(),
            workingDir: AppPaths.support,
            onLine: { line in buffer.append(line) },
            onExit: { _ in
                Task { @MainActor in
                    for line in buffer.reversed() {
                        guard let data = line.data(using: .utf8),
                              let payload = try? JSONSerialization.jsonObject(with: data) as? [String: Any]
                        else { continue }
                        if let message = payload["error"] as? String {
                            completion([], [], message); return
                        }
                        guard let rawJobs = payload["jobs"] as? [[String: Any]] else { continue }
                        let jobs = rawJobs.compactMap(Self.job(from:))
                        completion(jobs, payload["warnings"] as? [String] ?? [], nil)
                        return
                    }
                    completion([], [], "Those sequences could not be read.")
                }
            })
    }

    /// Accept bare sequences, one per line, as well as real FASTA.
    static func asFASTA(_ text: String) -> String {
        if text.contains(">") { return text }
        var out: [String] = []
        for (index, line) in text.split(whereSeparator: \.isNewline).enumerated() {
            let clean = line.trimmingCharacters(in: .whitespaces)
            guard !clean.isEmpty else { continue }
            out.append(">sequence_\(index + 1)")
            out.append(clean)
        }
        return out.joined(separator: "\n") + "\n"
    }

    private static func job(from raw: [String: Any]) -> FoldJob? {
        guard let name = raw["name"] as? String,
              let chains = raw["chains"] as? [[String: Any]] else { return nil }
        return FoldJob(name: name, chains: chains.map { chain in
            FoldJob.Chain(id: chain["id"] as? String ?? "A",
                          kind: chain["kind"] as? String ?? "protein",
                          sequence: chain["sequence"] as? String ?? "",
                          smiles: chain["smiles"] as? String ?? "",
                          msa: chain["msa"] as? String ?? "auto")
        })
    }

    // MARK: Running

    func start(request: PredictionRequest, outputDir: URL, name: String = "") {
        guard canStartAnother, !isRunning || request.isRunnable else { return }
        guard prepareNewRun() else { return }
        guard request.isRunnable else {
            phase = .failed(request.validationIssues.first
                            ?? "Read the current sequences and select at least one engine.")
            return
        }
        guard request.validationIssues.isEmpty else {
            phase = .failed(request.validationIssues[0]); return
        }
        let python = ControlPython.executable(root: AppPaths.support)
        guard AppPaths.fm.fileExists(atPath: python.path) else {
            phase = .failed("The managed Python runtime is not installed. Run Setup from Engines."); return
        }
        AppPaths.stageRFD3Scripts()
        let runDir = uniqueRunDirectory(in: outputDir)
        do {
            try AppPaths.fm.createDirectory(at: runDir, withIntermediateDirectories: true)
            try RunNaming.write(name, to: runDir)
        }
        catch { phase = .failed("Could not create the prediction folder: \(error.localizedDescription)"); return }
        projectSlug = outputDir.deletingLastPathComponent().lastPathComponent
        outputRoot = runDir

        var config = Self.config(request: request, outputDir: runDir)
        if let template = config.template {
            do {
                let source = URL(fileURLWithPath: template.path)
                let directory = runDir.appendingPathComponent("templates", isDirectory: true)
                try AppPaths.fm.createDirectory(at: directory, withIntermediateDirectories: true)
                let destination = directory.appendingPathComponent("source.\(source.pathExtension.lowercased())")
                try AppPaths.fm.copyItem(at: source, to: destination)
                config.template?.path = destination.path
            } catch {
                phase = .failed("Could not preserve the template for this run: \(error.localizedDescription)"); return
            }
        }
        let configURL = runDir.appendingPathComponent("prediction_config.json")
        do {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
            try encoder.encode(config).write(to: configURL, options: .atomic)
        } catch {
            phase = .failed("Could not write the settings: \(error.localizedDescription)"); return
        }

        phase = .running
        progress = 0
        log = []
        cacheHits = nil
        currentMessage = "Starting…"
        self.configURL = configURL
        launch(configURL, reviewSummary: Self.reviewSummary(request))
    }

    func retry() {
        guard !isRunning, let configURL else { return }
        phase = .running
        progress = 0
        currentMessage = "Retrying failed work…"
        log.append("Retrying from the saved prediction settings; completed outputs are reused.")
        launch(configURL)
    }

    private func launch(_ configURL: URL, reviewSummary: String = "") {
        let root = configURL.deletingLastPathComponent()
        if let id = BrokerClient.savedJobID(at: root) {
            job.attach(id: id, resume: true, update: receive, failure: { [weak self] in self?.phase = .failed($0) })
        } else {
            job.submit(project: projectSlug, workflow: "prediction", output: root, reviewSummary: reviewSummary,
                       preparing: { [weak self] in self?.currentMessage = $0 },
                       update: receive, failure: { [weak self] in self?.phase = .failed($0) })
        }
    }

    func reattach(root: URL, jobID: String) {
        guard !isRunning else { return }
        outputRoot = root
        configURL = root.appendingPathComponent("prediction_config.json")
        projectSlug = root.deletingLastPathComponent().deletingLastPathComponent().lastPathComponent
        phase = .running
        job.attach(id: jobID, update: receive, failure: { [weak self] in self?.phase = .failed($0) })
    }

    private func receive(_ state: ManagedJob) {
        currentMessage = state.message ?? state.status
        log = state.pipeline_log_tail ?? log
        if state.isActive { phase = .running }
        else if state.status == "completed" { phase = .finished; progress = 1 }
        else if state.status == "cancelled" { phase = .cancelled }
        else { phase = .failed(currentMessage + " Saved outputs were kept. Retry resumes from the recorded settings.") }
        if let line = log.last(where: { $0.hasPrefix("PBSTAGE|") }) {
            let parts = line.components(separatedBy: "|")
            if parts.count >= 3 { progress = (Double(parts[2]) ?? 0) / 100 }
        }
    }

    private func uniqueRunDirectory(in root: URL) -> URL {
        let formatter = DateFormatter()
        formatter.dateFormat = "yyyyMMdd-HHmmss"
        let base = "prediction-\(formatter.string(from: Date()))"
        var candidate = root.appendingPathComponent(base, isDirectory: true)
        var suffix = 1
        while AppPaths.fm.fileExists(atPath: candidate.path) {
            suffix += 1
            candidate = root.appendingPathComponent("\(base)-\(suffix)", isDirectory: true)
        }
        return candidate
    }

    func cancel() {
        guard isRunning else { return }
        currentMessage = "Stopping; waiting for worker processes to exit…"
        job.cancel()
    }

    static func reviewSummary(_ request: PredictionRequest) -> String {
        let engines = request.effectivePredictors
        let engineNames = engines.map(\.label).joined(separator: ", ")
        let tasks = request.jobs.count * engines.count
        let largest = request.jobs.max {
            $0.chains.reduce(0) { $0 + $1.sequence.count } < $1.chains.reduce(0) { $0 + $1.sequence.count }
        }
        let largestLine = largest.map { "Largest protein assembly: \($0.name) · \($0.summary)" }
        let template = request.hasTemplate ? "Template guidance for chains \(request.templateChainIDs.joined(separator: ", "))." : "Template guidance off."
        let hasAlignments = request.jobs.contains { $0.chains.contains { $0.kind == "protein" && $0.msa == "auto" } }
        let alignments: String
        if !hasAlignments { alignments = "Single-sequence inputs." }
        else if request.offlineOnly { alignments = "Alignments must be available locally. Server lookup is off." }
        else { alignments = "The configured alignment service may receive sequences on a cache miss." }
        return ["\(request.jobs.count) input assemblies · \(tasks) input/engine tasks", "Engines: " + engineNames,
                largestLine ?? "", template, alignments].filter { !$0.isEmpty }.joined(separator: "\n")
    }

    static func config(request: PredictionRequest, outputDir: URL) -> PredictionConfig {
        var config = PredictionConfig()
        let boltzSelected = request.includesBoltz
        if request.hasTemplate {
            config.template = PredictionConfig.Template(path: request.templatePath, chains: request.templateChainIDs)
        }
        config.root = AppPaths.support.path
        config.output = outputDir.path
        config.predictors = request.effectivePredictors.map(\.runnerValue)
        config.intellifold_model = request.usesIntelliFold ? request.intellifoldModel.rawValue : nil
        // Defense in depth: old project files may contain switches selected
        // before the UI made their Boltz-only scope explicit.
        config.use_potentials = boltzSelected && request.useBoltzPotentials
        config.affinity = boltzSelected && request.containsLigand && request.runAffinityHead
        config.prediction_settings = request.prediction_settings
        config.num_seeds = request.numberOfSeeds
        config.diffusion_samples = request.diffusionSamples
        config.max_parallel = request.maxParallel
        config.batch_size = request.batchSize
        config.msa = sharedMSAConfig(allowServer: !request.offlineOnly)
        config.jobs = request.jobs.map { job in
            PredictionConfig.Job(name: job.name, chains: job.chains.map {
                PredictionConfig.Chain(id: $0.id, kind: $0.kind,
                                       sequence: $0.sequence.isEmpty ? nil : $0.sequence,
                                       smiles: $0.smiles.isEmpty ? nil : $0.smiles,
                                       msa: $0.kind == "ligand" ? nil : $0.msa)
            })
        }
        return config
    }

    /// The one alignment search policy used by Predict and Target Prep.
    /// Keeping this here prevents a convenience fold in another tab from
    /// silently becoming a single-sequence prediction.
    static func sharedMSAConfig(allowServer: Bool) -> PredictionConfig.MSA {
        PredictionConfig.MSA(
            cache_dir: AppPaths.msaCache.path,
            // Everywhere an alignment might already exist: this app's own cache,
            // its projects, and any NanoHunter checkout on the machine. Indexing
            // is one record per file, so breadth costs almost nothing.
            index_roots: [
                AppPaths.msaCache.path,
                AppPaths.objectStore.appendingPathComponent("sha256", isDirectory: true).path,
                AppPaths.scaffoldMSACache.path,
                AppPaths.projects.path,
                AppPaths.fm.homeDirectoryForCurrentUser.appendingPathComponent("NanoHunter/output").path,
            ],
            allow_server: allowServer)
    }

}

/// The on-disk settings `predict_batch.py` reads. Written next to the results so
/// a batch can be re-run from a terminal without the app.
struct PredictionConfig: Codable {
    var prediction_settings: [String: [String: Int]] = [:]
    struct Template: Codable {
        var path: String
        var chains: [String]
        var mode: String = "guide"
    }
    var template: Template?
    struct Chain: Codable {
        var id: String
        var kind: String
        var sequence: String?
        var smiles: String?
        var msa: String?
    }
    struct Job: Codable { var name: String; var chains: [Chain] }
    struct MSA: Codable {
        var cache_dir: String = ""
        var index_roots: [String] = []
        var allow_server: Bool = true
    }

    var root: String = ""
    var output: String = ""
    var predictors: [String] = ["boltz"]
    var intellifold_model: String?
    var use_potentials: Bool = false
    var affinity: Bool = false
    var seed: Int = 42
    var num_seeds: Int = 1
    /// 0 preserves established per-engine defaults: five samples for Protenix
    /// v2/Mini and one for Boltz, IntelliFold, Constraint and OpenFold-3.
    var diffusion_samples: Int = 0
    var max_parallel: Int = 0
    var batch_size: Int = 0
    var msa = MSA()
    var jobs: [Job] = []
}
