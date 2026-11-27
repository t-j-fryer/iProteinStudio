import Charts
import SwiftUI

struct ResultBackboneProgressionView: View {
    let title: String
    let matchCount: Int
    let items: [StudioResultItem]
    let preferred: StudioResultMetric.Kind?
    let revision: Int
    let openStructure: (String) -> Void

    @State private var index: ResultProgression.Index?
    @State private var assessment: ResultProgression.Assessment?
    @State private var metric: StudioResultMetric.Kind?
    @State private var renderedSeries: (Query, ResultProgression.Series)?
    @State private var cycle: Int?
    @State private var showRows = false
    @State private var page = 0

    private struct Query: Equatable {
        let revision: Int
        let assessment: ResultProgression.Assessment
        let metric: StudioResultMetric.Kind
    }

    var body: some View {
        let assessments = index?.assessmentOptions ?? []
        let active = assessments.first { $0 == assessment } ?? assessments.first
        let metrics = active.flatMap { index?.metrics[$0] } ?? []
        let chosen = metrics.first { $0 == metric } ?? metrics.first { $0 == preferred } ?? metrics.first
        let query = active.flatMap { assessment in chosen.map { Query(revision: revision, assessment: assessment, metric: $0) } }
        let series = renderedSeries.flatMap { $0.0 == query ? $0.1 : nil }
        VStack(alignment: .leading, spacing: 0) {
            VStack(alignment: .leading, spacing: 4) {
                Text(title).font(.headline).lineLimit(1).help(title)
                Text("\(matchCount) matching designs" + (index.map { " · \($0.recordCount) recorded" } ?? ""))
                    .font(.caption).foregroundStyle(.secondary)
            }.padding(.horizontal, 12).padding(.vertical, 8)
            Divider()
            if let active, let chosen {
                GeometryReader { viewport in
                    let plotHeight = min(350, max(210, viewport.size.height - 128))
                    ScrollView {
                        VStack(alignment: .leading, spacing: 14) {
                            HStack {
                                Picker("Assessment", selection: Binding(get: { active }, set: { assessment = $0 })) {
                                    ForEach(assessments) { Text($0.label).tag($0) }
                                }
                                Picker("Score", selection: Binding(get: { chosen }, set: { metric = $0 })) {
                                    ForEach(metrics, id: \.self) { Text($0.label).tag($0) }
                                }
                            }
                            if let series, !series.dots.isEmpty {
                                BackboneScoreChart(series: series, metric: chosen,
                                    accessibilityNote: "Click a point or a design in the cycle table to open its structure.",
                                    openStructure: openStructure).frame(height: plotHeight)
                                legend(series)
                                cycleSummary(series)
                            } else if let series {
                                Text("No scores recorded for this assessment and metric.")
                                    .foregroundStyle(.secondary)
                                cycleSummary(series)
                            } else {
                                ProgressView("Preparing cycle scores…").frame(maxWidth: .infinity, minHeight: plotHeight)
                            }
                        }
                        .padding(14)
                    }
                }
            } else if index == nil {
                ProgressView("Loading backbone summary…").frame(maxWidth: .infinity, maxHeight: .infinity)
            } else {
                ContentUnavailableView("No recorded cycle scores", systemImage: "chart.xyaxis.line",
                    description: Text("Select a design in the list to open its structure."))
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .task(id: revision) {
            let worker = Task.detached(priority: .userInitiated) { ResultProgression.Index(items: items) }
            let result = await withTaskCancellationHandler { await worker.value } onCancel: { worker.cancel() }
            guard !Task.isCancelled else { return }
            index = result
        }
        .task(id: query) {
            guard let query else { return }
            let worker = Task.detached(priority: .userInitiated) {
                ResultProgression.Series(rows: ResultProgression.candidates(items, assessment: query.assessment, metric: query.metric))
            }
            let result = await withTaskCancellationHandler { await worker.value } onCancel: { worker.cancel() }
            guard !Task.isCancelled else { return }
            renderedSeries = (query, result)
        }
    }

    private func legend(_ series: ResultProgression.Series) -> some View {
        HStack(spacing: 13) {
            Label("Cycle mean", systemImage: "minus").foregroundStyle(.primary)
            Label("Design", systemImage: "circle.fill").foregroundStyle(.secondary)
            if series.dots.contains(where: { $0.design.passed == true }) {
                Label("Passed", systemImage: "circle.fill").foregroundStyle(.teal)
            }
            if series.dots.contains(where: { $0.design.retained == true }) {
                Label("Retained", systemImage: "circle").foregroundStyle(.indigo)
            }
            if series.dots.contains(where: { $0.design.isStart }) {
                Label("Start", systemImage: "diamond.fill").foregroundStyle(.orange)
            }
        }
        .font(.caption)
        .frame(maxWidth: .infinity)
        .help("Click a point to open its structure.")
    }

    @ViewBuilder
    private func cycleSummary(_ series: ResultProgression.Series) -> some View {
        if let selected = series.cycles.first(where: { $0.number == cycle }) ?? series.cycles.last {
            Divider()
            HStack {
                Picker("Cycle", selection: Binding(get: { selected.number }, set: { cycle = $0; page = 0 })) {
                    ForEach(series.cycles) { Text($0.number.formatted()).tag($0.number) }
                }.fixedSize()
                Spacer()
                Text(selected.mean.map { "Mean " + formatted($0) } ?? "Mean unavailable")
                    .font(.callout.monospacedDigit().weight(.semibold))
            }
            HStack(spacing: 18) {
                metricValue("Scored", value: selected.scored.formatted())
                metricValue("Passed checks", value: count(selected.passed, denominator: selected.checksRecorded))
                metricValue("Retained", value: count(selected.retained, denominator: selected.decisionsRecorded))
                metricValue("Cycles recorded", value: series.cycles.filter { !$0.rows.allSatisfy(\.isStart) }.count.formatted())
            }
            .accessibilityElement(children: .contain)
            DisclosureGroup("Design scores for cycle \(selected.number)", isExpanded: $showRows) {
                let range = ResultPage(count: selected.rows.count, requested: page).range
                Grid(alignment: .leading, horizontalSpacing: 14, verticalSpacing: 6) {
                    GridRow {
                        Text("Design")
                        Text("Score").gridColumnAlignment(.trailing)
                        Text("Checks")
                        Text("Retained")
                    }.font(.caption.weight(.semibold)).foregroundStyle(.secondary)
                    Divider()
                    ForEach(selected.rows[range]) { row in
                        GridRow {
                            if let id = row.artifactID {
                                Button(row.title) { openStructure(id) }
                                    .buttonStyle(.link).lineLimit(1).frame(maxWidth: .infinity, alignment: .leading)
                                    .help("Open the plotted structure")
                            } else {
                                Text(row.title).lineLimit(1).frame(maxWidth: .infinity, alignment: .leading)
                            }
                            Text(row.value.map(formatted) ?? "—").monospacedDigit()
                            Text(status(row.passed))
                            Text(status(row.retained))
                        }.font(.caption)
                    }
                }.padding(.top, 8)
                ResultPageControls(count: selected.rows.count, page: $page)
            }
        }
    }

    private func metricValue(_ label: String, value: String) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(label).font(.caption).foregroundStyle(.secondary)
            Text(value).font(.callout.monospacedDigit().weight(.semibold))
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private func formatted(_ score: Double) -> String { score.formatted(.number.precision(.fractionLength(3))) }
    private func status(_ value: Bool?) -> String { value.map { $0 ? "Yes" : "No" } ?? "Unrecorded" }
    private func count(_ value: Int, denominator: Int) -> String {
        denominator == 0 ? "Unrecorded" : "\(value) of \(denominator)"
    }
}

struct BackboneScoreChart: View {
    let series: ResultProgression.Series
    let metric: StudioResultMetric.Kind
    var cycleLabel = "Cycle"
    var accessibilityNote = "Individual scores are listed below the plot."
    var fixedScale: (domain: ClosedRange<Double>, ticks: [Double])? = nil
    var openStructure: ((String) -> Void)? = nil

    var body: some View {
        let cycles = series.cycles.map(\.number)
        let stride = cycles.count <= 12 ? 1 : (cycles.count + 9) / 10
        let xTicks = cycles.enumerated().compactMap { $0.offset.isMultiple(of: stride) || $0.offset == cycles.count - 1 ? $0.element : nil }
        let values = series.dots.map(\.score)
        let scale = fixedScale ?? verticalScale(minimum: values.min() ?? 0, maximum: values.max() ?? 1)
        let xDomain = (Double(cycles.first ?? 0) - 0.5)...(Double(cycles.last ?? 0) + 0.5)
        Chart {
            ForEach(series.means) { mean in
                LineMark(x: .value("Cycle", mean.cycle), y: .value("Mean", mean.score), series: .value("Segment", mean.segment))
                    .lineStyle(StrokeStyle(lineWidth: 1.7))
                    .foregroundStyle(Color.primary)
                PointMark(x: .value("Cycle", mean.cycle), y: .value("Mean", mean.score))
                    .foregroundStyle(Color.primary)
                    .symbolSize(12)
                    .accessibilityLabel("Cycle \(mean.cycle) mean")
                    .accessibilityValue(mean.score.formatted())
            }
        }
        .chartXScale(domain: xDomain)
        .chartYScale(domain: scale.domain)
        .chartXAxis {
            AxisMarks(values: xTicks) { _ in AxisValueLabel() }
        }
        .chartYAxis {
            AxisMarks(position: .leading, values: scale.ticks) { value in
                AxisValueLabel {
                    if let score = value.as(Double.self) {
                        Text(score.formatted(.number.precision(.significantDigits(1...5))))
                    }
                }
            }
        }
        .chartXAxisLabel(position: .bottom, alignment: .center) { Text(cycleLabel) }
        .chartYAxisLabel(ResultAnalysis.metricLabel(metric), position: .leading)
        .chartOverlay { proxy in
            GeometryReader { geometry in
                if let anchor = proxy.plotFrame {
                    let plot = geometry[anchor]
                    let x0 = proxy.position(forX: xDomain.lowerBound) ?? 0
                    let x1 = proxy.position(forX: xDomain.upperBound) ?? plot.width
                    let y0 = proxy.position(forY: scale.domain.lowerBound) ?? plot.height
                    let y1 = proxy.position(forY: scale.domain.upperBound) ?? 0
                    let xPositions = xTicks.compactMap { proxy.position(forX: Double($0)) }
                    let yPositions = scale.ticks.compactMap { proxy.position(forY: $0) }
                    let xFactor = (x1 - x0) / (xDomain.upperBound - xDomain.lowerBound)
                    let yFactor = (y1 - y0) / (scale.domain.upperBound - scale.domain.lowerBound)
                    let position = { (dot: ResultProgression.Series.Dot) in
                        CGPoint(x: x0 + (dot.x - xDomain.lowerBound) * xFactor,
                                y: y0 + (dot.score - scale.domain.lowerBound) * yFactor)
                    }
                    Canvas(rendersAsynchronously: true) { context, size in
                        drawAxes(context, size: size, xTicks: xPositions, yTicks: yPositions)
                        drawDots(context, position: position)
                    }
                    .frame(width: plot.width, height: plot.height)
                    .position(x: plot.midX, y: plot.midY)
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
                    if let openStructure {
                        Rectangle().fill(.clear).contentShape(Rectangle())
                            .frame(width: plot.width, height: plot.height)
                            .gesture(SpatialTapGesture().onEnded { event in
                                if let id = structure(at: event.location, position: position) { openStructure(id) }
                            })
                            .position(x: plot.midX, y: plot.midY)
                            .accessibilityHidden(true)
                    }
                }
            }
        }
        .accessibilityLabel("Cycle progression of \(metric.label)")
        .accessibilityHint(accessibilityNote)
    }

    private func structure(at tap: CGPoint, position: (ResultProgression.Series.Dot) -> CGPoint) -> String? {
        var nearest: String?
        var distance: CGFloat = 10
        for dot in series.dots {
            guard let id = dot.design.artifactID else { continue }
            let p = position(dot)
            let next = hypot(p.x - tap.x, p.y - tap.y)
            guard next < distance else { continue }
            nearest = id
            distance = next
        }
        return nearest
    }

    private func drawAxes(_ context: GraphicsContext, size: CGSize, xTicks: [CGFloat], yTicks: [CGFloat]) {
        let left: CGFloat = 0.5
        let bottom = max(0.5, size.height - 0.5)
        var axes = Path()
        axes.move(to: CGPoint(x: left, y: 0))
        axes.addLine(to: CGPoint(x: left, y: bottom))
        axes.addLine(to: CGPoint(x: size.width, y: bottom))
        for x in xTicks {
            axes.move(to: CGPoint(x: x, y: bottom))
            axes.addLine(to: CGPoint(x: x, y: bottom - 5))
        }
        for y in yTicks {
            axes.move(to: CGPoint(x: left, y: y))
            axes.addLine(to: CGPoint(x: left + 5, y: y))
        }
        context.stroke(axes, with: .foreground, lineWidth: 1)
    }

    private func drawDots(_ context: GraphicsContext, position: (ResultProgression.Series.Dot) -> CGPoint) {
        var designs = Path()
        var passing = Path()
        var retained = Path()
        var starts = Path()
        for dot in series.dots {
            let point = position(dot)
            if dot.design.isStart {
                starts.move(to: CGPoint(x: point.x, y: point.y - 4))
                starts.addLine(to: CGPoint(x: point.x + 4, y: point.y))
                starts.addLine(to: CGPoint(x: point.x, y: point.y + 4))
                starts.addLine(to: CGPoint(x: point.x - 4, y: point.y))
                starts.closeSubpath()
            } else {
                let dotBounds = CGRect(x: point.x - 2.2, y: point.y - 2.2, width: 4.4, height: 4.4)
                if dot.design.passed == true { passing.addEllipse(in: dotBounds) }
                else { designs.addEllipse(in: dotBounds) }
                if dot.design.retained == true {
                    retained.addEllipse(in: CGRect(x: point.x - 3.6, y: point.y - 3.6, width: 7.2, height: 7.2))
                }
            }
        }
        context.fill(designs, with: .color(.secondary.opacity(0.72)))
        context.fill(passing, with: .color(.teal))
        context.fill(starts, with: .color(.orange))
        context.stroke(retained, with: .color(.indigo), lineWidth: 1.2)
    }

    private func verticalScale(minimum: Double, maximum: Double) -> (domain: ClosedRange<Double>, ticks: [Double]) {
        let range = maximum - minimum
        let padding = range > 0 ? range * 0.08 : max(abs(minimum) * 0.08, 0.01)
        let low = minimum - padding, high = maximum + padding
        let approximateStep = (high - low) / 5
        let magnitude = pow(10.0, floor(log10(approximateStep)))
        let fraction = approximateStep / magnitude
        let step = (fraction < 1.5 ? 1 : fraction < 3.5 ? 2 : fraction < 7.5 ? 5 : 10) * magnitude
        guard step.isFinite, step > 0, low.isFinite, high.isFinite, low < high else {
            return (0...1, [0, 0.25, 0.5, 0.75, 1])
        }
        let first = ceil(low / step)
        let last = floor(high / step)
        let ticks = (0..<10).map { first + Double($0) }.filter { $0 <= last }.map { $0 * step }
        return (low...high, ticks)
    }
}
