import Foundation

extension RFD4Request {
    var requiredComponents: [InstallComponent] {
        var result: [InstallComponent] = starting_structures.isEmpty || native_search || task == .protein || task == .nanobody ? [.rfd4] : []
        if needsPrediction {
            if task == .ligand && predictor != "boltz" { result.append(.rfd4) }
            if let option = RFD4Predictor(rawValue: predictor) { result.append(option.component) }
            if task == .ligand && predictor == "boltz" { result.append(.boltzAffinity) }
            if target_msa == "auto" || scaffold_msa == "auto" { result.append(.boltz) }
        }
        if search != .native {
            switch sequence_model {
            case "lasermpnn": result.append(.lasermpnn)
            case "abmpnn": result.append(.abmpnn)
            case "antifold": result.append(.antifold)
            default: result.append(.mpnn)
            }
        }
        return Array(Set(result))
    }
}
