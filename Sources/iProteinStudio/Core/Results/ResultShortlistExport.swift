import Foundation
import CryptoKit

enum ResultShortlistExport {
    private struct Entry: Encodable {
        let id: String
        let name: String
        let note: String
        let structure: String?
        let sha256: String?
        let assessment: String?
        let artifactID: String?
        let scoreProvenance: [ScoreSource]?
        let sequence: String?
        let cycle: Int?
        let family: String
        let savedVerdict: Bool?
        let retained: Bool?
        let failures: [String]?
    }

    private struct ScoreSource: Encodable {
        let metric: String
        let value: Double
        let engine: String
        let stage: String
        let role: String
        let artifactID: String
    }

    private struct Manifest: Encodable {
        let schema = 1
        let selection = "manual shortlist"
        let reviewAtExport: ResultHitPolicy?
        let diversity: Diversity?
        let designs: [Entry]
        let includedContent: Content?
        let capturedFiles: [CapturedFile]?
    }

    struct Content: Codable {
        var inputs = false
        var structures = false
        var sequences = false
        var settings = false
        var review = true
        var hasSelection: Bool { inputs || structures || sequences || settings || review }
    }

    private struct CapturedFile: Encodable {
        let path: String
        let sha256: String
    }

    struct Diversity: Encodable {
        let method = "ranked greedy all-pairs RMSD threshold"
        let fitChains: [String]
        let measuredChains: [String]
        let cutoffAngstrom: Double
        let minimumMatchedResidues: Int?
        let orderedCohort: [String]
        let clusters: [[String]]
    }

    static func write(_ candidates: [ResultCandidate], notes: [String: String],
                      policy: ResultHitPolicy, diversity: Diversity? = nil,
                      runRoot: URL? = nil, content: Content? = nil, to destination: URL) throws {
        let fm = FileManager.default
        if let content, !content.hasSelection { throw CocoaError(.fileWriteUnknown) }
        // Stage the archive next to its destination so replacement is atomic.
        let staging = destination.deletingLastPathComponent().appendingPathComponent(".studio-shortlist-" + UUID().uuidString)
        let payload = staging.appendingPathComponent("shortlist")
        let structures = payload.appendingPathComponent("structures")
        try fm.createDirectory(at: structures, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
        defer { try? fm.removeItem(at: staging) }

        var entries: [Entry] = []
        var bytesWritten = 0
        func write(_ bytes: Data, to path: URL) throws -> String {
            bytesWritten += bytes.count
            guard bytesWritten <= 64 * 1024 * 1024 else {
                throw CocoaError(.fileWriteOutOfSpace, userInfo: [NSLocalizedDescriptionKey: "The record exceeds 64 MiB. Select fewer structures or inputs."])
            }
            try bytes.write(to: path, options: .atomic)
            return SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
        }
        for (index, candidate) in candidates.enumerated() {
            let pose = candidate.analysisSource
            var path: String?
            var digest: String?
            if content?.structures != false, let pose {
                let stamp = ResultFileStamp.read(pose.structureURL)
                guard let stamp, pose.coordinateStamp == nil || pose.coordinateStamp == stamp else {
                    throw CocoaError(.fileReadUnknown, userInfo: [NSLocalizedDescriptionKey: "Structure changed for \(candidate.name). Refresh and export it again."])
                }
                let handle = try FileHandle(forReadingFrom: pose.structureURL)
                defer { try? handle.close() }
                let bytes = try handle.read(upToCount: 64 * 1024 * 1024 - bytesWritten + 1) ?? Data()
                guard ResultFileStamp.read(pose.structureURL) == stamp else { throw CocoaError(.fileReadUnknown) }
                let ext = pose.structureURL.pathExtension.lowercased()
                let filename = String(format: "%05d", index + 1) + (["pdb", "cif", "mmcif"].contains(ext) ? "." + ext : ".structure")
                digest = try write(bytes, to: structures.appendingPathComponent(filename))
                path = "structures/" + filename
            }
            let measures = candidate.items.flatMap { item in
                item.metrics.compactMap { metric -> ScoreSource? in
                    guard let value = ResultAnalysis.value(metric) else { return nil }
                    return ScoreSource(metric: metric.kind.rawValue, value: value,
                        engine: item.scoreSource, stage: item.stage.rawValue,
                        role: item.artifactRole.rawValue, artifactID: item.id)
                }
            }
            let includeReview = content?.review != false
            entries.append(Entry(id: candidate.id, name: candidate.name, note: includeReview ? notes[candidate.id] ?? "" : "",
                structure: path, sha256: digest, assessment: pose?.scoreSource, artifactID: pose?.id,
                scoreProvenance: includeReview ? measures : nil,
                sequence: content?.sequences == true ? candidate.sequence : nil,
                cycle: candidate.cycle, family: candidate.family,
                savedVerdict: includeReview ? candidate.savedHit : nil,
                retained: includeReview ? candidate.items.first { $0.stage == .design }?.retainedForSearch : nil,
                failures: includeReview ? candidate.group.failedFilters : nil))
        }
        var captured: [CapturedFile] = []
        if let content, let root = runRoot?.resolvingSymlinksInPath() {
            func capture(_ files: [URL], label: String) throws {
                let folder = payload.appendingPathComponent(label)
                try fm.createDirectory(at: folder, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
                guard files.count <= 128 else {
                    throw CocoaError(.fileWriteUnknown, userInfo: [NSLocalizedDescriptionKey: "The run has more than 128 captured files."])
                }
                for file in files {
                    let handle = try FileHandle(forReadingFrom: file)
                    defer { try? handle.close() }
                    let bytes = try handle.read(upToCount: 64 * 1024 * 1024 - bytesWritten + 1) ?? Data()
                    let sha = try write(bytes, to: folder.appendingPathComponent(file.lastPathComponent))
                    captured.append(.init(path: label + "/" + file.lastPathComponent, sha256: sha))
                }
            }
            if content.settings {
                let names = ["studio_rfd4_request.json", "rfd4_config.json", "studio_rfd3_request.json",
                             "studio_run.json", "nise_config.json", "prediction_config.json", "generation_completed.json",
                             "search_completed.json", "active_time.json", "budget_result.json"]
                try capture(names.map { root.appendingPathComponent($0) }.filter {
                    $0.resolvingSymlinksInPath() == $0 && fm.fileExists(atPath: $0.path)
                }, label: "settings")
            }
            if content.inputs {
                let imports = root.appendingPathComponent("imports")
                let extensions = Set(["pdb", "cif", "mmcif", "a3m", "fa", "fasta", "sdf", "mol", "mol2", "json", "txt", "yaml", "yml"])
                let files = imports.resolvingSymlinksInPath() == imports
                    ? (try? fm.contentsOfDirectory(at: imports, includingPropertiesForKeys: [.isRegularFileKey])) ?? [] : []
                try capture(files.filter {
                    extensions.contains($0.pathExtension.lowercased()) && $0.resolvingSymlinksInPath() == $0
                        && (try? $0.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile) == true
                }.sorted { $0.path < $1.path }, label: "inputs")
            }
        }
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        try encoder.encode(Manifest(reviewAtExport: content?.review == false ? nil : policy, diversity: diversity, designs: entries,
                                    includedContent: content, capturedFiles: content == nil ? nil : captured))
            .write(to: payload.appendingPathComponent("review.json"), options: .atomic)
        if content?.review != false {
            try ResultAnalysis.csv(candidates, mode: "shortlist", includeSequences: content?.sequences != false)
                .write(to: payload.appendingPathComponent("designs.csv"), atomically: true, encoding: .utf8)
        }
        let archive = staging.appendingPathComponent("shortlist.zip")
        let process = Process()
        process.executableURL = URL(fileURLWithPath: "/usr/bin/ditto")
        process.arguments = ["-c", "-k", payload.path, archive.path]
        try process.run()
        process.waitUntilExit()
        guard process.terminationStatus == 0 else { throw CocoaError(.fileWriteUnknown) }
        if fm.fileExists(atPath: destination.path) {
            _ = try fm.replaceItemAt(destination, withItemAt: archive)
        } else { try fm.moveItem(at: archive, to: destination) }
    }
}
