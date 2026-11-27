import Foundation

extension AppState {
    @discardableResult
    func importWorkflow(_ workflow: SavedDesignWorkflow) -> Bool {
        guard storageAvailable else { return false }
        var copy = workflow
        copy.name = WorkspaceNaming.uniqueName(base: workflow.name, existing: savedWorkflows.map(\.name))
        savedWorkflows.append(copy)
        return save()
    }

    @discardableResult
    func saveWorkflow(name: String, project: Project, route: DesignWorkflowRoute) -> Bool {
        guard storageAvailable else { return false }
        let name = name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !name.isEmpty else { return false }
        do {
            let encoder = JSONEncoder()
            let data: Data
            switch route {
            case .rfd4: data = try encoder.encode(project.rfd4)
            case .rfd3: data = try encoder.encode(project.rfd3)
            case .proteinHunter, .rfd3Monomer: data = try encoder.encode(project.request)
            case .nise: data = try encoder.encode(project.nise)
            }
            savedWorkflows.append(SavedDesignWorkflow(name: name, intention: project.designIntention ?? .minibinder,
                                                      route: route, parameters: data))
            return save()
        } catch { storageMessage = "Could not save this workflow: \(error.localizedDescription)"; return false }
    }

    @discardableResult
    func openWorkflow(_ workflow: SavedDesignWorkflow, projectID: UUID) -> Bool {
        guard storageAvailable else { return false }
        guard workflow.schema == 1 else { storageMessage = "This saved workflow needs a newer Studio version. Its settings were preserved."; return false }
        guard let index = projects.firstIndex(where: { $0.id == projectID }) else { return false }
        do {
            var project = projects[index]
            let decoder = JSONDecoder()
            switch workflow.route {
            case .rfd4: project.rfd4 = try decoder.decode(RFD4Request.self, from: workflow.parameters); project.diffusionEngine = "rfd4"
            case .rfd3: project.rfd3 = try decoder.decode(RFD3Request.self, from: workflow.parameters); project.diffusionEngine = "rfd3"
            case .proteinHunter, .rfd3Monomer: project.request = try decoder.decode(DesignRequest.self, from: workflow.parameters)
            case .nise: project.nise = try decoder.decode(NISERequest.self, from: workflow.parameters)
            }
            project.designIntention = workflow.intention; project.preferredMode = workflow.route.mode
            projects[index] = project
            return save()
        } catch {
            storageMessage = "This workflow could not be opened. Its saved settings were preserved: \(error.localizedDescription)"
            return false
        }
    }
}

extension AppState {
    func canResumeSavedRun(_ record: StudioRunRecord) -> Bool {
        let jobs = JobCenter.shared
        guard record.isResumable, !jobs.active.contains(where: { $0.id == record.managedJobID }) else { return false }
        if isSavedEngineBatch(record) || record.managedJobID == nil { return run.canStartAnother }
        if record.workflow == .nise { return nise.canStartAnother }
        return true
    }

    func resumeSavedRun(_ record: StudioRunRecord) {
        guard canResumeSavedRun(record) else { return }
        let jobs = JobCenter.shared
        selectedProjectID = record.projectID
        if isSavedEngineBatch(record) {
            guard run.prepareNewRun() else { return }
            updateSelected { $0.preferredMode = .iterative }
            run.resume(record)
        } else if record.workflow == .nise, let id = record.managedJobID {
            guard nise.prepareNewRun() else { return }
            updateSelected { $0.preferredMode = .nise }
            nise.reattach(root: record.root, jobID: id, resume: true)
        } else if let id = record.managedJobID {
            if let job = jobs.jobs.first(where: { $0.id == id }) { jobs.resume(job) }
            else {
                Task {
                    do {
                        let job = try await BrokerClient.call(["job-status", id], as: ManagedJob.self)
                        if !job.isActive { jobs.resume(job) }
                    } catch { jobs.reportOperationError(error.localizedDescription) }
                }
            }
        } else {
            guard run.prepareNewRun() else { return }
            run.resume(record)
            if let root = run.campaignRoot { metrics.start(root: root) }
        }
    }

    private func isSavedEngineBatch(_ record: StudioRunRecord) -> Bool {
        FileManager.default.fileExists(atPath: record.root.appendingPathComponent("studio_engine_batch.json").path)
            || JobCenter.shared.jobs.contains { $0.id == record.managedJobID && $0.kind == "desktop_iterative_batch" }
    }
}
