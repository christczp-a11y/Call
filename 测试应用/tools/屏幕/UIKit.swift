// Stand-ins for the parts of Apple's UIKit that the app uses.
@_exported import Foundation
@_exported import FoundationNetworking

/// A picture here is a drawing (SVG) or one plain colour.
public final class UIImage: @unchecked Sendable {
    public let size: CGSize, svg: String, css: String
    public init(size: CGSize = .zero, svg: String = "", css: String = "rgb(204,204,204)") { self.size = size; self.svg = svg; self.css = css }
    public func pngData() -> Data? { Data(svg.utf8) }
    public func draw(at: CGPoint) {}
}
public final class UIColor {
    let css: String
    nonisolated(unsafe) static var now = "rgb(204,204,204)"
    public init(white: CGFloat, alpha: CGFloat) { let g = Int((white * 255).rounded()); css = "rgb(\(g),\(g),\(g))" }
    public static var white: UIColor { UIColor(white: 1, alpha: 1) }
    public static var black: UIColor { UIColor(white: 0, alpha: 1) }
    public func setFill() { Self.now = css }
}
public final class UIBezierPath { public init(ovalIn: CGRect) {}; public func fill() {} }
public final class UIGraphicsImageRendererContext { var filled: String?; public func fill(_ r: CGRect) { filled = UIColor.now } }
public final class UIGraphicsImageRenderer {
    let size: CGSize
    public init(size: CGSize) { self.size = size }
    public func image(actions: (UIGraphicsImageRendererContext) -> Void) -> UIImage { let c = UIGraphicsImageRendererContext(); actions(c); return UIImage(size: size, css: c.filled ?? "rgb(204,204,204)") }
}
public enum UIUserInterfaceStyle { case light, dark }
public protocol UIMutableTraits { var userInterfaceStyle: UIUserInterfaceStyle { get set }; var displayScale: CGFloat { get set } }
struct Traits: UIMutableTraits { var userInterfaceStyle = UIUserInterfaceStyle.dark, displayScale: CGFloat = 1 }
public final class UITraitCollection { public init(mutations: (inout any UIMutableTraits) -> Void) { var t: any UIMutableTraits = Traits(); mutations(&t) } }
public struct UIBackgroundTaskIdentifier: Equatable, Sendable { let n: Int; public static let invalid = UIBackgroundTaskIdentifier(n: 0) }
@MainActor public final class UIApplication {
    public static let shared = UIApplication()
    public func beginBackgroundTask(expirationHandler: (@MainActor @Sendable () -> Void)? = nil) -> UIBackgroundTaskIdentifier { .invalid }
    public func endBackgroundTask(_ id: UIBackgroundTaskIdentifier) {}
}
