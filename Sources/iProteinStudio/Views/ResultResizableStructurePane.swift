import AppKit
import SwiftUI

/// Sizes the embedded WebKit view in the native results pane.
struct ResultResizableStructurePane<Content: View>: View {
    @AppStorage("results.structurePane.bounds") private var storedBounds = Data()
    @State private var dragStart: CGRect?
    @State private var draggingBounds: CGRect?
    @ViewBuilder let content: () -> Content

    private enum Corner: String {
        case topLeft = "top-left"
        case topRight = "top-right"
        case bottomLeft = "bottom-left"
        case bottomRight = "bottom-right"

        var left: Bool { self == .topLeft || self == .bottomLeft }
        var top: Bool { self == .topLeft || self == .topRight }
        var symbol: String {
            switch self {
            case .topLeft: return "arrow.up.left"
            case .topRight: return "arrow.up.right"
            case .bottomLeft: return "arrow.down.left"
            case .bottomRight: return "arrow.down.right"
            }
        }
        var cursor: NSCursor {
            guard #available(macOS 15, *) else { return .crosshair }
            switch self {
            case .topLeft: return .frameResize(position: .topLeft, directions: .all)
            case .topRight: return .frameResize(position: .topRight, directions: .all)
            case .bottomLeft: return .frameResize(position: .bottomLeft, directions: .all)
            case .bottomRight: return .frameResize(position: .bottomRight, directions: .all)
            }
        }
    }

    var body: some View {
        GeometryReader { geometry in
            let size = geometry.size
            let displayed = bounds(in: size)
            content()
                .padding(.vertical, 18)
                .frame(width: displayed.width, height: displayed.height)
                .background(.black.opacity(0.025))
                .clipShape(RoundedRectangle(cornerRadius: 10))
                .overlay(alignment: .topLeading) { grip(.topLeft, displayed: displayed, available: size) }
                .overlay(alignment: .topTrailing) { grip(.topRight, displayed: displayed, available: size) }
                .overlay(alignment: .bottomLeading) { grip(.bottomLeft, displayed: displayed, available: size) }
                .overlay(alignment: .bottomTrailing) { grip(.bottomRight, displayed: displayed, available: size) }
                .position(x: displayed.midX, y: displayed.midY)
        }
    }

    private func bounds(in size: CGSize) -> CGRect {
        if let draggingBounds { return draggingBounds }
        guard let stored = try? JSONDecoder().decode(CGRect.self, from: storedBounds) else {
            return CGRect(origin: .zero, size: size)
        }
        let width = min(size.width, max(minimumWidth(size), stored.width * size.width))
        let height = min(size.height, max(minimumHeight(size), stored.height * size.height))
        return CGRect(x: min(size.width - width, max(0, stored.minX * size.width)),
                      y: min(size.height - height, max(0, stored.minY * size.height)),
                      width: width, height: height)
    }

    private func minimumWidth(_ size: CGSize) -> CGFloat { min(390, size.width) }
    private func minimumHeight(_ size: CGSize) -> CGFloat { min(200, size.height) }

    private func grip(_ corner: Corner, displayed: CGRect, available: CGSize) -> some View {
        Image(systemName: corner.symbol)
            .font(.system(size: 10, weight: .semibold))
            .foregroundStyle(.secondary)
            .frame(width: 16, height: 16)
            .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 5))
            .allowsHitTesting(false)
            .overlay {
                GripEvents(cursor: corner.cursor, reset: reset, changed: { translation in
                    resize(corner, from: displayed, in: available, translation: translation)
                }, ended: {
                    finishDrag(in: available)
                })
            }
            .help("Drag to resize. Double-click to fill the pane.")
            .accessibilityLabel("Resize structure viewer from \(corner.rawValue)")
            .accessibilityAction(named: "Fill pane", reset)
            .padding(1)
    }

    private func resize(_ corner: Corner, from displayed: CGRect, in size: CGSize, translation: CGSize) {
        let initial = dragStart ?? displayed
        dragStart = initial
        let dx = translation.width, dy = translation.height
        let left = corner.left ? max(0, min(initial.maxX - minimumWidth(size), initial.minX + dx)) : initial.minX
        let right = corner.left ? initial.maxX : min(size.width, max(initial.minX + minimumWidth(size), initial.maxX + dx))
        let top = corner.top ? max(0, min(initial.maxY - minimumHeight(size), initial.minY + dy)) : initial.minY
        let bottom = corner.top ? initial.maxY : min(size.height, max(initial.minY + minimumHeight(size), initial.maxY + dy))
        draggingBounds = CGRect(x: left, y: top, width: right - left, height: bottom - top)
    }

    private func finishDrag(in size: CGSize) {
        if let bounds = draggingBounds, size.width > 0, size.height > 0 {
            let unit = bounds.applying(CGAffineTransform(scaleX: 1 / size.width, y: 1 / size.height))
            if let data = try? JSONEncoder().encode(unit) { storedBounds = data }
        }
        dragStart = nil
        draggingBounds = nil
    }

    private func reset() {
        storedBounds = Data()
        dragStart = nil
        draggingBounds = nil
    }
}

/// An AppKit grip gets its own mouse stream beside the native WebKit surface.
private struct GripEvents: NSViewRepresentable {
    let cursor: NSCursor
    let reset: () -> Void
    let changed: (CGSize) -> Void
    let ended: () -> Void

    func makeNSView(context: Context) -> Surface { Surface() }
    func updateNSView(_ view: Surface, context: Context) {
        view.actions = self
    }

    final class Surface: NSView {
        var actions: GripEvents?
        private var start: NSPoint?

        override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

        override func resetCursorRects() {
            if let actions { addCursorRect(bounds, cursor: actions.cursor) }
        }

        override func mouseDown(with event: NSEvent) {
            if event.clickCount == 2 { actions?.reset() }
            else { start = event.locationInWindow }
        }

        override func mouseDragged(with event: NSEvent) {
            guard let start else { return }
            let location = event.locationInWindow
            actions?.changed(CGSize(width: location.x - start.x, height: start.y - location.y))
        }

        override func mouseUp(with event: NSEvent) {
            start = nil
            actions?.ended()
        }
    }
}
