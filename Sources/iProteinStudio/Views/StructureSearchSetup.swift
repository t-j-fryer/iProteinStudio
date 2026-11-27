import SwiftUI
import UniformTypeIdentifiers

func chooseDesignStructures(annotated: Bool = false, multiple: Bool = false) -> [String] {
    let panel = NSOpenPanel()
    panel.canChooseDirectories = false
    panel.allowsMultipleSelection = multiple
    panel.allowedContentTypes = (annotated ? ["cif", "mmcif"] : ["pdb", "cif", "mmcif"])
        .compactMap { UTType(filenameExtension: $0) }
    panel.prompt = "Use structure\(multiple ? "s" : "")"
    return panel.runModal() == .OK ? panel.urls.map(\.path) : []
}

struct StructureSearchSetup: View {
    static let policies: [DesignSearchPolicy] = [.greedy, .beam]
    let policy: DesignSearchPolicy
    @Binding var paths: [String]

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(policy == .greedy ? "Greedy search advances the best proposal in each family."
                 : "Beam search advances several high-scoring proposals in each family.")
            Text("Choose one completed binder–target complex per starting family. Then set the sequence designer, prediction engine, ranking metric and search budget.")
                .font(.caption).foregroundStyle(.secondary)
            HStack {
                Button("Choose starting complexes…") {
                    let selected = chooseDesignStructures(multiple: true)
                    if !selected.isEmpty { paths = selected }
                }
                if !paths.isEmpty {
                    Text("\(paths.count) selected").foregroundStyle(.secondary)
                    Button("Clear") { paths = [] }
                }
            }
        }
    }
}

struct StructureSearchSheet: View {
    @Environment(\.dismiss) private var dismiss
    let task: RFD4Task
    let initialPolicy: DesignSearchPolicy
    let configure: (RFD4Request) -> Void
    @State private var paths: [String] = []
    @State private var policy: DesignSearchPolicy = .greedy

    var body: some View {
        let draft = RFD4Request.searchFromStructures(task: task, policy: policy, paths: paths)
        VStack(alignment: .leading, spacing: 12) {
            Text("Search from existing structures").font(.title2.bold())
            Picker("Search method", selection: $policy) {
                ForEach(StructureSearchSetup.policies) { Text($0.label).tag($0) }
            }
            StructureSearchSetup(policy: policy, paths: $paths)
            HStack {
                Button("Cancel", role: .cancel) { dismiss() }
                Spacer()
                Button("Configure search") {
                    guard let draft else { return }
                    configure(draft)
                    dismiss()
                }.buttonStyle(.borderedProminent).disabled(draft == nil)
            }
        }.padding(24).frame(width: 510)
            .onAppear { policy = initialPolicy }
    }
}
