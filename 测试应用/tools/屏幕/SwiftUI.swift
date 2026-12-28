// A small home-made SwiftUI for Linux: enough of it to run this app's screens unchanged, and to see and measure them without a Mac.
// Sizes follow SwiftUI's own rule: the parent proposes a size, the child chooses one, the parent places it. Letter widths: see widths.py.
@_exported import Foundation
@_exported import UIKit

public typealias CGFloat = Foundation.CGFloat

// MARK: What a view becomes

public struct Proposal { var w: CGFloat?, h: CGFloat? }

/// Something that says how large it wants to be, and draws itself into the place it is given.
open class Node {
    var priority = 0.0
    var words: [String] { [] }
    func size(_ p: Proposal) -> CGSize { .zero }
    func draw(_ r: CGRect, _ p: Proposal, _ paper: Paper) {}
    /// From the top to the first line of text.
    func baseline(_ p: Proposal) -> CGFloat { size(p).height }
}

/// A sheet on which nodes draw. The result is an SVG file.
public final class Paper {
    private(set) var body = ""
    /// Counted over all drawings: several of them may stand on one page.
    nonisolated(unsafe) private static var clips = 0
    static func n(_ x: CGFloat) -> String { String(format: "%.2f", Double(x)) }
    static func safe(_ s: String) -> String { s.replacingOccurrences(of: "&", with: "&amp;").replacingOccurrences(of: "<", with: "&lt;").replacingOccurrences(of: "\"", with: "&quot;") }
    func add(_ s: String) { body += s + "\n" }
    func path(_ p: Path, fill: Color?, stroke: Color?, _ style: StrokeStyle) {
        let line = stroke.map { " stroke=\"\($0.css)\" stroke-width=\"\(Self.n(style.lineWidth))\"" + (style.lineCap == .round ? " stroke-linecap=\"round\"" : "") + (style.dash.isEmpty ? "" : " stroke-dasharray=\"\(style.dash.map(Self.n).joined(separator: " "))\"") } ?? ""
        add("<path d=\"\(p.d)\" fill=\"\(fill?.css ?? "none")\"\(line)/>")
    }
    func clipped(_ p: Path, _ inside: () -> Void) {
        Self.clips += 1
        add("<clipPath id=\"c\(Self.clips)\"><path d=\"\(p.d)\"/></clipPath><g clip-path=\"url(#c\(Self.clips))\">"); inside(); add("</g>")
    }
    func svg(_ size: CGSize) -> String {
        "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"\(Self.n(size.width))\" height=\"\(Self.n(size.height))\" viewBox=\"0 0 \(Self.n(size.width)) \(Self.n(size.height))\" font-family=\"Inter,'Noto Sans SC Variable'\">\n\(body)</svg>\n"
    }
}

// MARK: Text

enum Letters {
    /// Advance widths of Inter in parts of the letter size, for the weights 400 to 900.
    private static let table: [Int: [UInt32: Double]] = {
        var t: [Int: [UInt32: Double]] = [:]
        let file = ProcessInfo.processInfo.environment["WIDTHS"] ?? "widths.txt"
        guard let text = try? String(contentsOfFile: file, encoding: .utf8) else { fatalError("no letter widths: \(file)") }
        for line in text.split(separator: "\n") where !line.hasPrefix("#") {
            let f = line.split(separator: " ")
            t[Int(f[0])!, default: [:]][UInt32(f[1])!] = Double(f[2])!
        }
        return t
    }()
    /// The iPhone's letters against Inter's, measured on 63 cards that Apple's simulator drew (ratio.py). Below 12 points the iPhone spaces its letters wider: 0.12 points at size 10, from Apple's own table.
    private static func ratio(_ weight: Int, _ size: CGFloat) -> Double {
        let r = weight >= 900 ? 0.982 : weight >= 800 ? 0.997 : weight >= 700 ? 0.985 : weight >= 600 ? 0.973 : size < 13 ? 0.978 : 0.963
        return size < 12 ? r + 0.012 * Double(12 - size) : r
    }
    static func wide(_ c: Unicode.Scalar) -> Bool { c.value > 0x2E7F }
    static func width(_ c: Unicode.Scalar, _ size: CGFloat, _ weight: Int) -> CGFloat {
        if wide(c) { return size }
        return size * (table[weight]?[c.value] ?? 0.6) * ratio(weight, size)
    }
    static func width(_ s: some StringProtocol, _ size: CGFloat, _ weight: Int) -> CGFloat { s.unicodeScalars.reduce(0) { $0 + width($1, size, weight) } }
    static let ascent: CGFloat = 0.952, line: CGFloat = 1.1934
}

final class TextNode: Node {
    let text: String, font: CGFloat, weight: Int, color: Color, limit: Int?, least: CGFloat, under: Bool
    init(_ text: String, _ e: Env) { self.text = text; font = e.size; weight = e.weight.rawValue; color = e.color; limit = e.lines; least = e.least; under = e.underline }
    override var words: [String] { [text] }

    private struct Laid { let lines: [String], scale: CGFloat, whole: Bool }
    private var kept: [String: Laid] = [:]

    /// Pieces that stay together: a word with the space after it, or one Chinese character with the comma that follows.
    private lazy var pieces: [String] = {
        var out: [String] = [], last: Unicode.Scalar = " "
        let sticky = Set("，。、：；！？）」』》…·,.:;!?)%".unicodeScalars), open = Set("（「『《(".unicodeScalars)
        for c in text.unicodeScalars {
            let breaks = out.isEmpty || last == " " || (last == "-" && c != " ") || ((Letters.wide(c) || Letters.wide(last)) && c != " " && !sticky.contains(c) && !open.contains(last))
            if breaks { out.append(String(c)) } else { out[out.count - 1].unicodeScalars.append(c) }
            last = c
        }
        return out
    }()

    private func wrap(_ width: CGFloat, _ size: CGFloat) -> [String] {
        var lines = [""], used: CGFloat = 0
        for piece in pieces {
            let bare = piece.hasSuffix(" ") ? String(piece.dropLast()) : piece, w = Letters.width(bare, size, weight)
            if used + w > width + 0.01, !lines[lines.count - 1].isEmpty { lines.append(""); used = 0 }
            if w > width + 0.01 {       // a word longer than the line is cut where the line ends
                for c in piece.unicodeScalars {
                    let one = Letters.width(c, size, weight)
                    if used + one > width + 0.01, !lines[lines.count - 1].isEmpty { lines.append(""); used = 0 }
                    lines[lines.count - 1].unicodeScalars.append(c); used += one
                }
            } else { lines[lines.count - 1] += piece; used += Letters.width(piece, size, weight) }
        }
        return lines.map { $0.hasSuffix(" ") ? String($0.dropLast()) : $0 }
    }

    private func lay(_ p: Proposal) -> Laid {
        let width = max(0, p.w ?? .infinity), key = "\(width) \(p.h ?? -1)"
        if let k = kept[key] { return k }
        var scale: CGFloat = 1, laid: Laid?
        while laid == nil {
            let lines = wrap(width, font * scale), room = p.h.map { $0.isFinite ? max(1, Int(($0 + 0.5) / (font * scale * Letters.line))) : .max } ?? .max, most = min(limit ?? .max, room)
            if lines.count <= most { laid = Laid(lines: lines, scale: scale, whole: true) }
            else if scale - 0.01 >= least - 0.0001 { scale -= 0.01 }
            else {                      // does not fit even at the smallest size: the end is replaced by dots
                var kept = Array(lines.prefix(most)), rest = lines.dropFirst(most - 1).joined(separator: " ")
                while !rest.isEmpty, Letters.width(rest + "…", font * scale, weight) > width { rest.removeLast() }
                kept[most - 1] = rest.trimmingCharacters(in: .whitespaces) + "…"
                laid = Laid(lines: kept, scale: scale, whole: false)
            }
        }
        kept[key] = laid
        return laid!
    }
    static func up(_ x: CGFloat) -> CGFloat { (x * 2 - 0.001).rounded(.up) / 2 }        // to whole pixels, two in a point

    override func size(_ p: Proposal) -> CGSize {
        let l = lay(p), s = font * l.scale
        return CGSize(width: Self.up(l.lines.map { Letters.width($0, s, weight) }.max() ?? 0), height: Self.up(CGFloat(l.lines.count) * s * Letters.line))
    }
    override func baseline(_ p: Proposal) -> CGFloat { font * lay(p).scale * Letters.ascent }
    var cut: Bool { kept.values.contains { !$0.whole } }

    override func draw(_ r: CGRect, _ p: Proposal, _ paper: Paper) {
        let l = lay(p), s = font * l.scale
        if !l.whole { paper.add("<!-- cut: \(Paper.safe(text)) -->") }
        for (i, line) in l.lines.enumerated() {
            let y = r.minY + CGFloat(i) * s * Letters.line + s * Letters.ascent
            var x = r.minX, run = "", kind: Bool?
            func flush() {
                guard let k = kind, !run.isEmpty else { return }
                let w = Letters.width(run, s, weight)
                paper.add("<text x=\"\(Paper.n(x))\" y=\"\(Paper.n(y))\" font-size=\"\(Paper.n(s))\" font-weight=\"\(weight)\" fill=\"\(color.css)\" xml:space=\"preserve\"\(k ? "" : " textLength=\"\(Paper.n(w))\" lengthAdjust=\"spacingAndGlyphs\"")>\(Paper.safe(run))</text>")
                x += w; run = ""
            }
            for c in line.unicodeScalars { let k = Letters.wide(c); if k != kind { flush(); kind = k }; run.unicodeScalars.append(c) }
            flush()
            if under { paper.add("<path d=\"M\(Paper.n(r.minX)) \(Paper.n(y + s * 0.12))H\(Paper.n(x))\" stroke=\"\(color.css)\" stroke-width=\"\(Paper.n(max(1, s * 0.07)))\"/>") }
        }
    }
}

// MARK: Stacks

final class SpacerNode: Node {
    let least: CGFloat; var across = false
    init(_ least: CGFloat?) { self.least = least ?? 8; super.init(); priority = -.infinity }
    override func size(_ p: Proposal) -> CGSize { across ? CGSize(width: max(least, p.w ?? least), height: 0) : CGSize(width: 0, height: max(least, p.h ?? least)) }
}

final class StackNode: Node {
    let across: Bool, h: HorizontalAlignment, v: VerticalAlignment, spacing: CGFloat?, kids: [Node]
    init(across: Bool, h: HorizontalAlignment = .center, v: VerticalAlignment = .center, spacing: CGFloat?, _ kids: [Node]) {
        self.across = across; self.h = h; self.v = v; self.spacing = spacing; self.kids = kids
        for case let s as SpacerNode in kids { s.across = across }
    }
    override var words: [String] { kids.flatMap(\.words) }
    private func gap(_ i: Int) -> CGFloat { spacing ?? (kids[i] is SpacerNode || kids[i + 1] is SpacerNode ? 0 : 8) }
    private func ask(_ long: CGFloat?, _ p: Proposal) -> Proposal { across ? Proposal(w: long, h: p.h) : Proposal(w: p.w, h: long) }
    private func long(_ s: CGSize) -> CGFloat { across ? s.width : s.height }

    /// The least flexible first; each is offered an equal share of what is left. Those with a higher priority choose before the others, which keep only their smallest size.
    private func arrange(_ p: Proposal) -> [(ask: Proposal, size: CGSize)] {
        guard let whole = across ? p.w : p.h else { return kids.map { k in let q = ask(nil, p); return (q, k.size(q)) } }
        var left = whole - (0..<max(0, kids.count - 1)).reduce(0) { $0 + gap($1) }, out = [(ask: Proposal, size: CGSize)?](repeating: nil, count: kids.count)
        let range = kids.map { k in (least: long(k.size(ask(0, p))), most: long(k.size(ask(.infinity, p)))) }
        for level in Set(kids.map(\.priority)).sorted(by: >) {
            let group = kids.indices.filter { kids[$0].priority == level }.sorted { let a = range[$0].most - range[$0].least, b = range[$1].most - range[$1].least; return a == b ? $0 < $1 : a < b }
            var room = left - kids.indices.filter { kids[$0].priority < level }.reduce(0) { $0 + range[$1].least }
            for (n, i) in group.enumerated() {
                let q = ask(max(0, room / CGFloat(group.count - n)), p), s = kids[i].size(q)
                out[i] = (q, s); room -= long(s); left -= long(s)
            }
        }
        return out.map { $0! }
    }
    private func lines(_ a: [(ask: Proposal, size: CGSize)]) -> [CGFloat] { zip(kids, a).map { $0 is SpacerNode ? 0 : $0.baseline($1.ask) } }

    override func size(_ p: Proposal) -> CGSize {
        let a = arrange(p), gaps = (0..<max(0, kids.count - 1)).reduce(CGFloat(0)) { $0 + gap($1) }, sum = a.reduce(gaps) { $0 + long($1.size) }
        if !across { return CGSize(width: a.map(\.size.width).max() ?? 0, height: sum) }
        guard v == .firstTextBaseline else { return CGSize(width: sum, height: a.map(\.size.height).max() ?? 0) }
        let b = lines(a)
        return CGSize(width: sum, height: (b.max() ?? 0) + (zip(a, b).map { $0.size.height - $1 }.max() ?? 0))
    }
    override func baseline(_ p: Proposal) -> CGFloat {
        let a = arrange(p); guard !kids.isEmpty else { return 0 }
        return across ? (v == .firstTextBaseline ? lines(a).max()! : lines(a)[0] + (size(p).height - a[0].size.height) / 2) : kids[0].baseline(a[0].ask)
    }
    override func draw(_ r: CGRect, _ p: Proposal, _ paper: Paper) {
        let a = arrange(p), b = across && v == .firstTextBaseline ? lines(a) : [], top = b.max() ?? 0
        var at = across ? r.minX : r.minY
        for (i, k) in kids.enumerated() {
            let s = a[i].size
            let o = across ? CGPoint(x: at, y: r.minY + (v == .top ? 0 : v == .bottom ? r.height - s.height : v == .firstTextBaseline ? top - b[i] : (r.height - s.height) / 2))
                           : CGPoint(x: r.minX + (h == .leading ? 0 : h == .trailing ? r.width - s.width : (r.width - s.width) / 2), y: at)
            k.draw(CGRect(origin: o, size: s), a[i].ask, paper)
            at += long(s) + (i < kids.count - 1 ? gap(i) : 0)
        }
    }
}

// MARK: Nodes around one other node

class Around: Node {
    let kid: Node
    init(_ kid: Node) { self.kid = kid; super.init(); priority = kid.priority }
    override var words: [String] { kid.words }
    func ask(_ p: Proposal) -> Proposal { p }
    override func size(_ p: Proposal) -> CGSize { kid.size(ask(p)) }
    override func baseline(_ p: Proposal) -> CGFloat { kid.baseline(ask(p)) }
    override func draw(_ r: CGRect, _ p: Proposal, _ paper: Paper) { kid.draw(r, ask(p), paper) }
}

final class PaddingNode: Around {
    let i: EdgeInsets
    init(_ kid: Node, _ i: EdgeInsets) { self.i = i; super.init(kid) }
    override func ask(_ p: Proposal) -> Proposal { Proposal(w: p.w.map { max(0, $0 - i.leading - i.trailing) }, h: p.h.map { max(0, $0 - i.top - i.bottom) }) }
    override func size(_ p: Proposal) -> CGSize { let s = kid.size(ask(p)); return CGSize(width: s.width + i.leading + i.trailing, height: s.height + i.top + i.bottom) }
    override func baseline(_ p: Proposal) -> CGFloat { i.top + kid.baseline(ask(p)) }
    override func draw(_ r: CGRect, _ p: Proposal, _ paper: Paper) { kid.draw(CGRect(x: r.minX + i.leading, y: r.minY + i.top, width: r.width - i.leading - i.trailing, height: r.height - i.top - i.bottom), ask(p), paper) }
}

final class FrameNode: Around {
    let w: CGFloat?, h: CGFloat?, most: CGFloat?, high: CGFloat?, side: Alignment
    init(_ kid: Node, w: CGFloat? = nil, h: CGFloat? = nil, most: CGFloat? = nil, high: CGFloat? = nil, _ side: Alignment) { self.w = w; self.h = h; self.most = most; self.high = high; self.side = side; super.init(kid) }
    override func ask(_ p: Proposal) -> Proposal { Proposal(w: w ?? p.w.map { min($0, most ?? .infinity) }, h: h ?? p.h) }
    override func size(_ p: Proposal) -> CGSize {
        let s = kid.size(ask(p))
        return CGSize(width: w ?? (most == nil ? s.width : max(s.width, min(p.w ?? s.width, most!))), height: h ?? (high == nil ? s.height : max(s.height, min(p.h ?? s.height, high!))))
    }
    private func place(_ r: CGRect, _ p: Proposal) -> CGRect {
        let s = kid.size(ask(p))
        return CGRect(x: r.minX + (side.h == .leading ? 0 : side.h == .trailing ? r.width - s.width : (r.width - s.width) / 2), y: r.minY + (side.v == .top ? 0 : side.v == .bottom ? r.height - s.height : (r.height - s.height) / 2), width: s.width, height: s.height)
    }
    override func baseline(_ p: Proposal) -> CGFloat { place(CGRect(origin: .zero, size: size(p)), p).minY + kid.baseline(ask(p)) }
    override func draw(_ r: CGRect, _ p: Proposal, _ paper: Paper) { kid.draw(place(r, p), ask(p), paper) }
}

final class FixedNode: Around {
    let w: Bool, h: Bool
    init(_ kid: Node, _ w: Bool, _ h: Bool) { self.w = w; self.h = h; super.init(kid) }
    override func ask(_ p: Proposal) -> Proposal { Proposal(w: w ? nil : p.w, h: h ? nil : p.h) }
}

/// Something behind or in front that takes the size of the node itself.
final class LayerNode: Around {
    let other: Node, front: Bool
    init(_ kid: Node, _ other: Node, front: Bool) { self.other = other; self.front = front; super.init(kid) }
    override func draw(_ r: CGRect, _ p: Proposal, _ paper: Paper) {
        let q = Proposal(w: r.width, h: r.height), s = other.size(q), place = CGRect(x: r.midX - s.width / 2, y: r.midY - s.height / 2, width: s.width, height: s.height)
        if front { kid.draw(r, p, paper); other.draw(place, q, paper) } else { other.draw(place, q, paper); kid.draw(r, p, paper) }
    }
}

final class ClipNode: Around {
    let shape: (CGRect) -> Path
    init(_ kid: Node, _ shape: @escaping (CGRect) -> Path) { self.shape = shape; super.init(kid) }
    override func draw(_ r: CGRect, _ p: Proposal, _ paper: Paper) { paper.clipped(shape(r)) { kid.draw(r, p, paper) } }
}

final class ShapeNode: Node {
    let shape: (CGRect) -> Path, fill: Color?, stroke: Color?, style: StrokeStyle
    init(_ shape: @escaping (CGRect) -> Path, fill: Color? = nil, stroke: Color? = nil, _ style: StrokeStyle = StrokeStyle()) { self.shape = shape; self.fill = fill; self.stroke = stroke; self.style = style }
    override func size(_ p: Proposal) -> CGSize { CGSize(width: p.w ?? 10, height: p.h ?? 10) }
    override func draw(_ r: CGRect, _ p: Proposal, _ paper: Paper) { paper.path(shape(r), fill: fill, stroke: stroke, style) }
}

final class ImageNode: Node {
    let image: UIImage, flexible: Bool
    init(_ image: UIImage, _ flexible: Bool) { self.image = image; self.flexible = flexible }
    override func size(_ p: Proposal) -> CGSize { flexible ? CGSize(width: p.w ?? image.size.width, height: p.h ?? image.size.height) : image.size }
    override func draw(_ r: CGRect, _ p: Proposal, _ paper: Paper) { var a = Path(); a.box(r, 0); paper.path(a, fill: Color(css: image.css), stroke: nil, StrokeStyle()) }
}

// MARK: Values

public struct Color: Sendable {
    let css: String
    init(css: String) { self.css = css }
    private static func b(_ x: Double) -> Int { Int((x * 255).rounded()) }
    public init(white: Double) { css = "rgb(\(Self.b(white)),\(Self.b(white)),\(Self.b(white)))" }
    public init(red: Double, green: Double, blue: Double) { css = "rgb(\(Self.b(red)),\(Self.b(green)),\(Self.b(blue)))" }
    public static let black = Color(white: 0), white = Color(white: 1), clear = Color(css: "none")
}
public struct Font: Sendable {
    public enum Weight: Int, Sendable { case regular = 400, medium = 500, semibold = 600, bold = 700, heavy = 800, black = 900 }
    let size: CGFloat, weight: Weight
    public static func system(size: CGFloat, weight: Weight = .regular) -> Font { Font(size: size, weight: weight) }
}
public enum HorizontalAlignment: Sendable { case leading, center, trailing }
public enum VerticalAlignment: Sendable { case top, center, bottom, firstTextBaseline }
public struct Alignment: Sendable { let h: HorizontalAlignment, v: VerticalAlignment; public static let center = Alignment(h: .center, v: .center), top = Alignment(h: .center, v: .top), leading = Alignment(h: .leading, v: .center), trailing = Alignment(h: .trailing, v: .center), topLeading = Alignment(h: .leading, v: .top) }
public struct EdgeInsets: Sendable { var top, leading, bottom, trailing: CGFloat; public init(top: CGFloat, leading: CGFloat, bottom: CGFloat, trailing: CGFloat) { self.top = top; self.leading = leading; self.bottom = bottom; self.trailing = trailing } }
public enum Edge { public struct Set: OptionSet, Sendable { public let rawValue: Int; public init(rawValue: Int) { self.rawValue = rawValue }; public static let top = Set(rawValue: 1), leading = Set(rawValue: 2), bottom = Set(rawValue: 4), trailing = Set(rawValue: 8), horizontal: Set = [.leading, .trailing], vertical: Set = [.top, .bottom], all: Set = [.horizontal, .vertical] } }
public struct StrokeStyle: Sendable {
    public enum Cap: Sendable { case butt, round, square }
    var lineWidth: CGFloat, lineCap: Cap, dash: [CGFloat]
    public init(lineWidth: CGFloat = 1, lineCap: Cap = .butt, dash: [CGFloat] = []) { self.lineWidth = lineWidth; self.lineCap = lineCap; self.dash = dash }
}
public struct Path {
    var d = ""
    public init() {}
    public mutating func move(to p: CGPoint) { d += "M\(Paper.n(p.x)) \(Paper.n(p.y))" }
    public mutating func addLine(to p: CGPoint) { d += "L\(Paper.n(p.x)) \(Paper.n(p.y))" }
    mutating func box(_ r: CGRect, _ radius: CGFloat) {
        let c = max(0, min(radius, r.width / 2, r.height / 2)), n = Paper.n, arc = "a\(n(c)) \(n(c)) 0 0 1 "
        d += "M\(n(r.minX + c)) \(n(r.minY))H\(n(r.maxX - c))\(arc)\(n(c)) \(n(c))V\(n(r.maxY - c))\(arc)\(n(-c)) \(n(c))H\(n(r.minX + c))\(arc)\(n(-c)) \(n(-c))V\(n(r.minY + c))\(arc)\(n(c)) \(n(-c))Z"
    }
}
public enum ColorScheme: Sendable { case light, dark }
public enum ScenePhase: Sendable { case active, inactive, background }
public enum DynamicTypeSize: Sendable { case large }
public struct EnvironmentValues { public var colorScheme = ColorScheme.light, scenePhase = ScenePhase.active }

/// What views hand down to the views inside them.
public struct Env {
    var size: CGFloat = 17, weight = Font.Weight.regular, color = Color.black, lines: Int?, least: CGFloat = 1, underline = false, tag = ""
    var screen: Screen?
}

// MARK: Views

@MainActor @preconcurrency public protocol View { associatedtype Body: View; @ViewBuilder @MainActor @preconcurrency var body: Body { get } }
extension Never: View { public var body: Never { fatalError() } }
@MainActor public protocol Drawn { func nodes(_ e: Env) -> [Node] }

@MainActor func make<V: View>(_ v: V, _ e: Env) -> [Node] { if let d = v as? any Drawn { return d.nodes(e) }; return make(v.body, e) }
@MainActor func single<V: View>(_ v: V, _ e: Env) -> Node { let n = make(v, e); return n.count == 1 ? n[0] : StackNode(across: false, spacing: nil, n) }

@MainActor @resultBuilder public enum ViewBuilder {
    public static func buildBlock() -> Several { Several([]) }
    public static func buildBlock<V: View>(_ v: V) -> V { v }
    public static func buildBlock<each V: View>(_ v: repeat each V) -> Several { var a: [any View] = []; repeat a.append(each v); return Several(a) }
    public static func buildIf<V: View>(_ v: V?) -> V? { v }
    public static func buildEither<V: View>(first v: V) -> Several { Several([v]) }
    public static func buildEither<V: View>(second v: V) -> Several { Several([v]) }
}
extension Optional: View where Wrapped: View { public var body: Never { fatalError() } }
extension Optional: Drawn where Wrapped: View { public func nodes(_ e: Env) -> [Node] { map { make($0, e) } ?? [] } }
public struct Several: View, Drawn { let all: [any View]; init(_ a: [any View]) { all = a }; public func nodes(_ e: Env) -> [Node] { all.flatMap { make($0, e) } }; public var body: Never { fatalError() } }

public struct Text: View, Drawn { let s: String; public init(_ s: String) { self.s = s }; public func nodes(_ e: Env) -> [Node] { [TextNode(s, e)] }; public var body: Never { fatalError() } }
public struct Spacer: View, Drawn { let least: CGFloat?; public init(minLength: CGFloat? = nil) { least = minLength }; public func nodes(_ e: Env) -> [Node] { [SpacerNode(least)] }; public var body: Never { fatalError() } }
public struct HStack<C: View>: View, Drawn {
    let a: VerticalAlignment, s: CGFloat?, c: C
    public init(alignment: VerticalAlignment = .center, spacing: CGFloat? = nil, @ViewBuilder content: () -> C) { a = alignment; s = spacing; c = content() }
    public func nodes(_ e: Env) -> [Node] { [StackNode(across: true, v: a, spacing: s, make(c, e))] }
    public var body: Never { fatalError() }
}
public struct VStack<C: View>: View, Drawn {
    let a: HorizontalAlignment, s: CGFloat?, c: C
    public init(alignment: HorizontalAlignment = .center, spacing: CGFloat? = nil, @ViewBuilder content: () -> C) { a = alignment; s = spacing; c = content() }
    public func nodes(_ e: Env) -> [Node] { [StackNode(across: false, h: a, spacing: s, make(c, e))] }
    public var body: Never { fatalError() }
}
public struct ScrollView<C: View>: View, Drawn { let c: C; public init(@ViewBuilder content: () -> C) { c = content() }; public func nodes(_ e: Env) -> [Node] { [FixedNode(single(c, e), false, true)] }; public var body: Never { fatalError() } }
public struct ForEach: View, Drawn {
    let all: [any View]
    public init<D: RandomAccessCollection, I: Hashable, V: View>(_ data: D, id: KeyPath<D.Element, I>, @ViewBuilder content: (D.Element) -> V) { all = data.map { content($0) } }
    public init<D: RandomAccessCollection, V: View>(_ data: D, @ViewBuilder content: (D.Element) -> V) where D.Element: Identifiable { all = data.map { content($0) } }
    public func nodes(_ e: Env) -> [Node] { all.flatMap { make($0, e) } }
    public var body: Never { fatalError() }
}
public struct Image: View, Drawn {
    let i: UIImage; var flexible = false
    public init(uiImage: UIImage) { i = uiImage }
    public func resizable() -> Image { var a = self; a.flexible = true; return a }
    public func nodes(_ e: Env) -> [Node] { [ImageNode(i, flexible)] }
    public var body: Never { fatalError() }
}
public struct Button<L: View>: View, Drawn {
    let act: @MainActor () -> Void, label: L
    public init(action: @escaping @MainActor () -> Void, @ViewBuilder label: () -> L) { act = action; self.label = label() }
    public func nodes(_ e: Env) -> [Node] { let n = make(label, e); e.screen?.buttons.append((n.flatMap(\.words), act)); return n }
    public var body: Never { fatalError() }
}
extension Button where L == Text { public init(_ title: String, action: @escaping @MainActor () -> Void) { self.init(action: action) { Text(title) } } }
public struct TextField: View, Drawn {
    let hint: String, text: Binding<String>
    public init(_ hint: String, text: Binding<String>) { self.hint = hint; self.text = text }
    public func nodes(_ e: Env) -> [Node] {
        e.screen?.field = text
        var e = e; e.lines = 1; if text.wrappedValue.isEmpty { e.color = Color(white: 0.55) }
        return [FrameNode(TextNode(text.wrappedValue.isEmpty ? hint : text.wrappedValue, e), most: .infinity, .leading)]
    }
    public var body: Never { fatalError() }
}

// MARK: Shapes

public protocol Shape: View, Drawn { nonisolated func path(in rect: CGRect) -> Path }
extension Shape {
    public func nodes(_ e: Env) -> [Node] { [ShapeNode(path(in:), fill: e.color)] }
    public var body: Never { fatalError() }
    public func fill(_ c: Color) -> Painted { Painted(node: { ShapeNode(path(in:), fill: c) }) }
    public func stroke(_ c: Color, lineWidth: CGFloat = 1) -> Painted { stroke(c, style: StrokeStyle(lineWidth: lineWidth)) }
    public func stroke(_ c: Color, style: StrokeStyle) -> Painted { Painted(node: { ShapeNode(path(in:), stroke: c, style) }) }
}
public struct Painted: View, Drawn { let node: () -> Node; public func nodes(_ e: Env) -> [Node] { [node()] }; public var body: Never { fatalError() } }
public struct Rectangle: Shape { public init() {}; public nonisolated func path(in r: CGRect) -> Path { var p = Path(); p.box(r, 0); return p } }
public struct RoundedRectangle: Shape {
    let c: CGFloat
    public init(cornerRadius: CGFloat) { c = cornerRadius }
    public nonisolated func path(in r: CGRect) -> Path { var p = Path(); p.box(r, c); return p }
    public func strokeBorder(_ k: Color, lineWidth: CGFloat = 1) -> Painted { strokeBorder(k, style: StrokeStyle(lineWidth: lineWidth)) }
    public func strokeBorder(_ k: Color, style: StrokeStyle) -> Painted {
        let c = c, half = style.lineWidth / 2
        return Painted(node: { ShapeNode({ r in var p = Path(); p.box(r.insetBy(dx: half, dy: half), c - half); return p }, stroke: k, style) })
    }
}

// MARK: Modifiers

public struct Changed<C: View>: View, Drawn {
    let c: C, env: (inout Env) -> Void, wrap: (Node, Env) -> Node
    public func nodes(_ e: Env) -> [Node] { var e = e; env(&e); return make(c, e).map { wrap($0, e) } }
    public var body: Never { fatalError() }
}
public enum AccessibilityChildBehavior { case combine, ignore, contain }
public enum KeyboardKind { case phonePad }
public enum ScrollDismiss { case immediately }
public enum PlainStyle { case plain }

public enum TextAlignment: Sendable { case leading, center, trailing }
extension View {
    func change(_ f: @escaping (inout Env) -> Void) -> Changed<Self> { Changed(c: self, env: f, wrap: { n, _ in n }) }
    func wrap(_ f: @escaping (Node) -> Node) -> Changed<Self> { Changed(c: self, env: { _ in }, wrap: { n, _ in let p = n.priority, m = f(n); if m.priority == 0 { m.priority = p.isFinite ? p : 0 }; return m }) }

    public func font(_ f: Font) -> some View { change { $0.size = f.size; $0.weight = f.weight } }
    public func fontWeight(_ w: Font.Weight) -> some View { change { $0.weight = w } }
    public func lineLimit(_ n: Int?) -> some View { change { $0.lines = n } }
    /// Every text is drawn from the left here, so there is nothing to do.
    public func multilineTextAlignment(_ a: TextAlignment) -> some View { self }
    public func minimumScaleFactor(_ x: CGFloat) -> some View { change { $0.least = x } }
    public func foregroundStyle(_ c: Color) -> some View { change { $0.color = c } }
    public func underline() -> some View { change { $0.underline = true } }
    public func tint(_ c: Color) -> some View { self }

    public func padding(_ i: EdgeInsets) -> some View { wrap { PaddingNode($0, i) } }
    public func padding(_ x: CGFloat) -> some View { padding(EdgeInsets(top: x, leading: x, bottom: x, trailing: x)) }
    public func padding(_ e: Edge.Set, _ x: CGFloat) -> some View { padding(EdgeInsets(top: e.contains(.top) ? x : 0, leading: e.contains(.leading) ? x : 0, bottom: e.contains(.bottom) ? x : 0, trailing: e.contains(.trailing) ? x : 0)) }
    public func frame(width: CGFloat? = nil, height: CGFloat? = nil, alignment: Alignment = .center) -> some View { wrap { FrameNode($0, w: width, h: height, alignment) } }
    public func frame(maxWidth: CGFloat, alignment: Alignment = .center) -> some View { wrap { FrameNode($0, most: maxWidth, alignment) } }
    public func frame(maxWidth: CGFloat, maxHeight: CGFloat, alignment: Alignment = .center) -> some View { wrap { FrameNode($0, most: maxWidth, high: maxHeight, alignment) } }
    public func fixedSize(horizontal: Bool, vertical: Bool) -> some View { wrap { FixedNode($0, horizontal, vertical) } }
    public func layoutPriority(_ x: Double) -> some View { wrap { n in let a = Around(n); a.priority = x; return a } }

    public func background<S: Shape>(_ c: Color, in s: S) -> some View { wrap { LayerNode($0, ShapeNode(s.path(in:), fill: c), front: false) } }
    public func background(_ c: Color) -> some View { background(c, in: Rectangle()) }
    public func overlay<V: View>(@ViewBuilder _ content: () -> V) -> some View { let v = content(); return Changed(c: self, env: { _ in }, wrap: { n, e in LayerNode(n, single(v, e), front: true) }) }
    public func clipShape<S: Shape>(_ s: S) -> some View { wrap { ClipNode($0, s.path(in:)) } }

    public func environment<T>(_ k: WritableKeyPath<EnvironmentValues, T>, _ v: T) -> some View { self }
    public func dynamicTypeSize(_ s: DynamicTypeSize) -> some View { self }
    public func preferredColorScheme(_ s: ColorScheme?) -> some View { self }
    public func accessibilityElement(children: AccessibilityChildBehavior) -> some View { self }
    public func accessibilityIdentifier(_ s: String) -> some View { self }
    public func id<T: Hashable>(_ x: T) -> some View { self }
    public func contentShape<S: Shape>(_ s: S) -> some View { self }
    public func buttonStyle(_ s: PlainStyle) -> some View { self }
    public func disabled(_ x: Bool) -> some View { self }
    public func keyboardType(_ k: KeyboardKind) -> some View { self }
    public func focused(_ b: Binding<Bool>) -> some View { self }
    public func scrollDismissesKeyboard(_ m: ScrollDismiss) -> some View { self }
    public func onChange<T: Equatable>(of v: T, _ f: @escaping (T, T) -> Void) -> some View { self }
    public func task(_ f: @escaping @MainActor () async -> Void) -> some View { change { $0.screen?.begin = f } }
}

// MARK: State

@MainActor @propertyWrapper public struct Binding<T> {
    let get: () -> T, set: (T) -> Void
    public var wrappedValue: T { get { get() } nonmutating set { set(newValue) } }
}
public protocol ObservableObject: AnyObject {}
@propertyWrapper public struct Published<T> { public var wrappedValue: T; public init(wrappedValue: T) { self.wrappedValue = wrappedValue } }
@MainActor @propertyWrapper public struct StateObject<O: ObservableObject> {
    @MainActor @dynamicMemberLookup public struct Fields { let o: O; public subscript<T>(dynamicMember k: ReferenceWritableKeyPath<O, T>) -> Binding<T> { Binding(get: { o[keyPath: k] }, set: { o[keyPath: k] = $0 }) } }
    public let wrappedValue: O
    public init(wrappedValue: @autoclosure () -> O) { self.wrappedValue = wrappedValue() }
    public var projectedValue: Fields { Fields(o: wrappedValue) }
}
@MainActor @propertyWrapper public struct Environment<T> { public let wrappedValue: T; public init(_ k: KeyPath<EnvironmentValues, T>) { wrappedValue = EnvironmentValues()[keyPath: k] } }
@MainActor @propertyWrapper public struct State<T> {      // the whole page is made anew after every touch, so it need not last longer than one drawing
    final class Box { var v: T; init(_ v: T) { self.v = v } }
    let box: Box
    public init(initialValue: T) { box = Box(initialValue) }
    public init(wrappedValue: T) { box = Box(wrappedValue) }
    public var wrappedValue: T { get { box.v } nonmutating set { box.v = newValue } }
}
@MainActor @propertyWrapper public struct FocusState<T> {
    final class Box { var v: T; init(_ v: T) { self.v = v } }
    let box: Box
    public init() where T == Bool { box = Box(false) }
    public var wrappedValue: T { get { box.v } nonmutating set { box.v = newValue } }
    public var projectedValue: Binding<T> { let b = box; return Binding(get: { b.v }, set: { b.v = $0 }) }
}

// MARK: Pictures

@MainActor func draw(_ n: Node, _ p: Proposal) -> UIImage {
    let s = n.size(p), size = CGSize(width: TextNode.up(s.width), height: TextNode.up(s.height)), paper = Paper()
    n.draw(CGRect(origin: .zero, size: s), p, paper)
    return UIImage(size: size, svg: paper.svg(size))
}
@MainActor public final class ImageRenderer<C: View> {
    let c: C
    public init(content: C) { c = content }
    public var scale: CGFloat = 1
    public var uiImage: UIImage? { draw(single(c, Env()), Proposal()) }
}
@MainActor public final class UIHostingController<C: View> {
    let c: C
    public init(rootView: C) { c = rootView }
    public func sizeThatFits(in s: CGSize) -> CGSize { single(c, Env()).size(Proposal(w: s.width, h: s.height.isFinite && s.height < 9_999 ? s.height : nil)) }
}

/// A phone's screen with one view on it, for a program instead of a finger: type into the field, press what has this word on it, take a picture.
@MainActor public final class Screen {
    struct NoSuchButton: Error { let name: String, there: [String] }
    var buttons: [([String], @MainActor () -> Void)] = [], field: Binding<String>?, begin: (@MainActor () async -> Void)?
    private let build: (Env) -> Node, width: CGFloat
    public init<V: View>(_ v: V, width: CGFloat = 428) { build = { single(v, $0) }; self.width = width }
    @discardableResult private func look() -> Node { buttons = []; field = nil; begin = nil; var e = Env(); e.screen = self; return build(e) }
    public func start() async { look(); await begin?() }
    public func type(_ s: String) { look(); field?.wrappedValue = s }
    public func press(_ name: String) throws { look(); guard let b = buttons.first(where: { $0.0.contains(name) }) else { throw NoSuchButton(name: name, there: buttons.map { $0.0.joined(separator: " / ") }) }; b.1() }
    public var words: [String] { look().words }
    public func picture() -> UIImage { draw(look(), Proposal(w: width, h: nil)) }
}
