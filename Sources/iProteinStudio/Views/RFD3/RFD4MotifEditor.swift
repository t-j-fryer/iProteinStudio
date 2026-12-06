import SwiftUI

struct RFD4MotifEditor: View {
    let source: String
    let apply: (RFD4Motif, String?) -> Void
    @Environment(\.dismiss) private var dismiss
    @StateObject private var inspector = RFD4MotifInspector()
    @StateObject private var numericValidation = NumericInputValidation()
    @State private var motif: RFD4Motif
    @State private var filter = ""
    @State private var sourceChanged = false
    private var missingSelections: Bool {
        guard let inventory = inspector.inventory else { return false }
        return motif.residues.contains { selected in
            !inventory.residues.contains { $0.id == selected.id && Set(selected.atoms).isSubset(of: Set($0.atoms)) }
        }
    }

    init(source: String, initial: RFD4Motif?, apply: @escaping (RFD4Motif, String?) -> Void) {
        self.source = source; self.apply = apply; _motif = State(initialValue: initial ?? RFD4Motif())
    }
    private var selected: Binding<[String]> {
        Binding(get: { motif.residues.map(\.id) }, set: { ids in
            guard let inventory = inspector.inventory else { return }
            motif.residues = inventory.residues.filter { ids.contains($0.id) }.map { residue in
                motif.residues.first { $0.id == residue.id } ?? RFD4MotifResidue(chain: residue.chain, residue: residue.residue, atoms: residue.atoms.filter { ["N", "CA", "C", "O"].contains($0) })
            }
        })
    }
    var body: some View {
        ScrollView {
        VStack(alignment: .leading, spacing: 12) {
            Text("Choose what to keep in the new protein").font(.title2)
            Text("Click residues in the structure or select them in the list. Studio starts with the backbone atoms. Amber spheres show which atoms RFD4 will try to preserve.").font(.callout)
            if inspector.running { ProgressView("Reading native residue and atom identities…") }
            if let error = inspector.error { Text(error).foregroundStyle(.red).textSelection(.enabled) }
            if sourceChanged { Text("The source file changed. Choose the motif again on the current structure.").foregroundStyle(.orange) }
            if missingSelections { Text("Some saved residues or atoms are absent. Clear them and select from this structure.").foregroundStyle(.orange) }
            if let inventory = inspector.inventory {
                HStack(alignment: .top) {
                    TargetStructureView(structurePath: inventory.preview, selected: selected, showSurface: false, selectedAtoms: Dictionary(motif.residues.map { ($0.id, $0.atoms) }, uniquingKeysWith: { _, last in last })).frame(minWidth: 460, minHeight: 350)
                    VStack(alignment: .leading) {
                        TextField("Find chain, residue number or name", text: $filter)
                        ScrollView {
                            LazyVStack(alignment: .leading, spacing: 8) {
                                ForEach(inventory.residues.filter { filter.isEmpty || ($0.id + " " + $0.name).localizedCaseInsensitiveContains(filter) }) { residue in
                                    Toggle(residue.id + " · " + residue.name, isOn: Binding(get: { selected.wrappedValue.contains(residue.id) }, set: { on in
                                        selected.wrappedValue = on ? selected.wrappedValue + [residue.id] : selected.wrappedValue.filter { $0 != residue.id }
                                    }))
                                    if let index = motif.residues.firstIndex(where: { $0.id == residue.id }) {
                                        DisclosureGroup("Atoms to preserve · " + motif.residues[index].atoms.joined(separator: ", ")) {
                                            HStack {
                                                Button("Backbone") { motif.residues[index].atoms = residue.atoms.filter { ["N", "CA", "C", "O"].contains($0) } }
                                                Button("All heavy atoms") { motif.residues[index].atoms = residue.atoms }
                                            }
                                            Text("Use Backbone to keep the local shape and let side chains repack. Tick individual side-chain atoms if their positions matter.")
                                                .font(.caption).foregroundStyle(.secondary)
                                            LazyVGrid(columns: [GridItem(.adaptive(minimum: 70))], alignment: .leading) {
                                                ForEach(residue.atoms, id: \.self) { atom in
                                                    Toggle(atom, isOn: Binding(get: { motif.residues[index].atoms.contains(atom) }, set: { on in
                                                        motif.residues[index].atoms.removeAll { $0 == atom }
                                                        if on { motif.residues[index].atoms.append(atom) }
                                                    })).toggleStyle(.checkbox)
                                                }
                                            }
                                        }.padding(.leading, 16)
                                    }
                                }
                            }
                        }.frame(height: 315)
                    }.frame(width: 345)
                }
                HStack {
                    Text("\(motif.residues.count) residues · \(motif.residues.reduce(0) { $0 + $1.atoms.count }) atoms selected")
                    Button("Clear all") { motif.residues = [] }
                }
                DisclosureGroup("Keep binding partners (optional)") {
                    VStack(alignment: .leading, spacing: 6) {
                        Text("Select other protein chains or bound molecules to include while RFD4 builds the new protein. Leave everything clear to design the protein on its own.").font(.caption)
                        ForEach(inventory.chains) { chain in
                            Toggle("Protein chain \(chain.chain) · \(chain.sequence.count) residues", isOn: Binding(get: { (motif.partner_chains ?? []).contains(chain.chain) }, set: { on in
                                var chains = motif.partner_chains ?? []; chains.removeAll { $0 == chain.chain }; if on { chains.append(chain.chain) }; motif.partner_chains = chains
                            })).disabled(motif.residues.contains { $0.chain == chain.chain })
                        }
                        ForEach(inventory.ligands) { ligand in
                            Toggle("Ligand \(ligand.id)", isOn: Binding(get: { (motif.ligand_ids ?? []).contains(ligand.id) }, set: { on in
                                var ids = motif.ligand_ids ?? []; ids.removeAll { $0 == ligand.id }; if on { ids.append(ligand.id) }; motif.ligand_ids = ids
                            }))
                        }
                        Button("Clear partners") { motif.partner_chains = nil; motif.ligand_ids = nil }
                        Text("For a protein partner supplied as a sequence, first predict a structure with both proteins. Covalently attached ligands and nucleic acids require a separate workflow.").font(.caption).foregroundStyle(.secondary)
                    }
                }
                Divider()
                lengthSection
                advancedOptions
            }
            ForEach(motif.issues, id: \.self) { Text($0).font(.caption).foregroundStyle(.orange) }
            HStack {
                Button("Cancel") { dismiss() }
                Spacer()
                Button("Use this motif") {
                    let ligands = inspector.inventory?.ligands.filter { (motif.ligand_ids ?? []).contains($0.id) } ?? []
                    motif.source_sha256 = inspector.inventory?.source_sha256
                    apply(motif, ligands.count == 1 ? ligands[0].smiles : nil)
                    dismiss()
                }.buttonStyle(.borderedProminent)
                    .disabled(inspector.inventory == nil || inspector.running || missingSelections || !motif.issues.isEmpty || !numericValidation.invalidEditors.isEmpty)
            }
        }.padding(20)
        }.frame(width: 900, height: 780)
            .environment(\.numericInputValidation, numericValidation)
            .task(id: source) { inspector.inspect(source: source) }
            .onChange(of: inspector.inventory?.source_sha256) { _, fingerprint in
                if let fingerprint, let saved = motif.source_sha256, fingerprint != saved {
                    motif.residues = []; motif.partner_chains = nil; motif.ligand_ids = nil; sourceChanged = true
                }
            }
            .onDisappear { inspector.cancel() }
    }
    private var lengthSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text("New protein length").font(.headline)
                if let length = motif.scaffoldLength {
                    Text(length.lowerBound == length.upperBound
                         ? "\(length.lowerBound) residues"
                         : "\(length.lowerBound)–\(length.upperBound) residues")
                        .monospacedDigit()
                }
            }
            Text(motif.unindexed
                 ? "RFD4 fits the selected motif residues within this length."
                 : "The total includes the selected residues and the new residues around them.")
                .font(.caption).foregroundStyle(.secondary)

            DisclosureGroup("Edit length settings") {
                VStack(alignment: .leading, spacing: 8) {
                    Text("Enter the same number twice for an exact length, or a minimum and maximum for a range. Enter 0 and 0 to skip a segment.")
                        .font(.caption).foregroundStyle(.secondary)
                    HStack {
                        Spacer()
                        Text("Min").frame(width: 65)
                        Text("/").hidden()
                        Text("Max").frame(width: 65)
                    }.font(.caption).foregroundStyle(.secondary)
                    bounds(motif.unindexed ? "First length contribution" : "Before the first selected stretch", values: $motif.prefix)
                    bounds(motif.unindexed ? "Extra length per gap in the selection" : "Per gap between selected stretches", values: $motif.linker)
                    bounds(motif.unindexed ? "Last length contribution" : "After the last selected stretch", values: $motif.suffix)
                    if !motif.hasSeparatedSegments {
                        Text("The per-gap length applies only when you select two or more separate stretches.")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    if motif.unindexed {
                        Text("These fields size the chain. RFD4 chooses where the motif goes within it.")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                }.padding(.vertical, 4)
            }
        }.frame(maxWidth: 500, alignment: .leading)
    }

    private var advancedOptions: some View {
        DisclosureGroup("Advanced motif options") {
            VStack(alignment: .leading, spacing: 8) {
                Toggle("Keep original amino acids", isOn: $motif.fix_sequence)
                Text("Turn this off to let RFD4 change the amino acids at the selected positions. To do that, select only backbone atoms.")
                    .font(.caption).foregroundStyle(.secondary)

                Picker("Motif in 3D", selection: $motif.coordinate_mode) {
                    Text("Use input coordinates").tag("absolute")
                    Text("Let the motif move as one group").tag("relative")
                }
                Text(motif.coordinate_mode == "absolute"
                     ? "RFD4 uses the selected atoms’ positions from the input structure."
                     : "RFD4 uses the shape of the selected atoms and can move or rotate them together. Any retained partners stay in the same group.")
                    .font(.caption).foregroundStyle(.secondary)

                Toggle("Let RFD4 choose positions in the new sequence", isOn: $motif.unindexed)
                Text(motif.unindexed
                     ? "RFD4 chooses where the motif goes along the sequence. It still uses your selected atoms as a 3D guide."
                     : "The length settings place the selected stretches along the new sequence in their original order.")
                    .font(.caption).foregroundStyle(.secondary)
                if motif.unindexed {
                    Toggle("Keep consecutive motif residues together", isOn: $motif.group_segments)
                }
            }.padding(.vertical, 4)
        }
    }

    private func bounds(_ label: String, values: Binding<[Int]>) -> some View {
        HStack {
            Text(label).frame(maxWidth: .infinity, alignment: .leading)
            if values.wrappedValue.count == 2 {
                EditableIntStepper(value: values[0], in: 0...2000, accessibilityLabel: label + " minimum", showsStepper: false).frame(width: 65)
                Text("/")
                EditableIntStepper(value: values[1], in: 0...2000, accessibilityLabel: label + " maximum", showsStepper: false).frame(width: 65)
            } else { Text("Invalid saved bounds").foregroundStyle(.red) }
        }
    }
}
