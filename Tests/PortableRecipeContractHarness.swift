import Foundation

enum IntelliFoldModel: String, Codable, Hashable { case v2flash = "v2-flash", v2 }
enum NHError: Error { case message(String) }

@main struct PortableRecipeContractHarness {
    static func main() throws {
        let pipeline = URL(fileURLWithPath: "Sources/iProteinStudio/Resources/pipeline")
        let policy = try PortableDesignRecipe.policy(in: pipeline)
        let coder = JSONEncoder()
        var rfd4 = RecommendedDesign.request(intention: .minibinder, hard: true, minutes: 60)
        rfd4.source = "/confidential/target.cif"
        rfd4.target_msa = "/confidential/target.a3m"
        rfd4.ligand_smiles = "TestPrivateMolecule"
        rfd4.starting_structures = ["/confidential/start.cif"]
        rfd4.hotspot_residues = ["B19"]
        rfd4.cycles = 5
        rfd4.beam_width = 3
        rfd4.selectPredictor("boltz")
        rfd4.selection_metric = "iptm"
        var rfd3 = RFD3Request()
        rfd3.targetKind = .protein
        rfd3.targetStructurePath = "/confidential/target.cif"
        rfd3.sequenceModel = .proteinmpnn
        var hunter = DesignRequest()
        hunter.targetSequence = "NotAShareableSequence"
        hunter.sourceBinderSequence = "PrivateInputSequence"
        hunter.designer = .solublempnn
        var nise = NISERequest()
        nise.smiles = "TestPrivateMolecule"
        nise.max_cycles = 11
        let presets: [(DesignWorkflowRoute, DesignIntention, Data)] = [
            (.rfd4, .minibinder, try coder.encode(rfd4)),
            (.rfd3, .minibinder, try coder.encode(rfd3)),
            (.proteinHunter, .minibinder, try coder.encode(hunter)),
            (.rfd3Monomer, .monomer, try coder.encode(hunter)),
            (.nise, .smallMolecule, try coder.encode(nise))
        ]
        for (route, intention, data) in presets {
            let local = SavedDesignWorkflow(name: "confidential name", intention: intention, route: route, parameters: data)
            let file = try PortableDesignRecipe.export(local, named: "Shareable", policy: policy)
            let text = String(decoding: file, as: UTF8.self)
            for forbidden in ["confidential", "Private", "NotAShareable", "hotspot", "local name"] {
                if forbidden != "hotspot" || route == .rfd4 { precondition(!text.contains(forbidden)) }
            }
            let restored = try PortableDesignRecipe.read(file, policy: policy)
            precondition(restored.name == "Shareable" && restored.route == route && restored.id != local.id)
            let again = try PortableDesignRecipe.export(restored, named: "Shareable", policy: policy)
            // Missing imported alignment becomes a local editable field. A
            // subsequent export still excludes that private reference.
            precondition(file == again)
            if route == .rfd4 {
                let model = try JSONDecoder().decode(RFD4Request.self, from: restored.parameters)
                precondition(model.task == .protein && model.search == .beam && model.cycles == 5 && model.beam_width == 3)
                precondition(model.source.isEmpty && model.starting_structures.isEmpty && model.predictor == "boltz" && model.selectedMetric == "iptm")
                var contaminated = try JSONSerialization.jsonObject(with: file) as! [String: Any]
                var settings = contaminated["settings"] as! [String: Any]
                settings["predictor"] = "/confidential/predictor"
                contaminated["settings"] = settings
                let attempted = try JSONSerialization.data(withJSONObject: contaminated)
                precondition((try? PortableDesignRecipe.read(attempted, policy: policy)) == nil)
            }
        }
        print("PASS five settings-only recipe routes, reviewed input reset and private field rejection")
    }
}
