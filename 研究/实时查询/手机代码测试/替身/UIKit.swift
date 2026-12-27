@_exported import Foundation
@_exported import FoundationNetworking
// Stand-ins for the parts of Apple's libraries that the look-up uses, so that it can be compiled and run on Linux.
public final class UIImage: @unchecked Sendable { public init() {}; public var size: CGSize { CGSize(width: 411, height: 300) }; public func pngData() -> Data? { Data([1]) }; public func draw(at: CGPoint) {} }
public final class UIColor { public static let white = UIColor(), black = UIColor(); public init() {}; public init(white: CGFloat, alpha: CGFloat) {}; public func setFill() {} }
public final class UIBezierPath { public init(ovalIn: CGRect) {}; public func fill() {} }
public final class UIGraphicsImageRendererContext { public func fill(_ r: CGRect) {} }
public final class UIGraphicsImageRenderer { public init(size: CGSize) {}; public func image(actions: (UIGraphicsImageRendererContext) -> Void) -> UIImage { actions(UIGraphicsImageRendererContext()); return UIImage() } }
public enum UIUserInterfaceStyle { case light, dark }
public protocol UIMutableTraits { var userInterfaceStyle: UIUserInterfaceStyle { get set }; var displayScale: CGFloat { get set } }
struct Traits: UIMutableTraits { var userInterfaceStyle = UIUserInterfaceStyle.dark, displayScale: CGFloat = 1 }
public final class UITraitCollection { public init(mutations: (inout any UIMutableTraits) -> Void) { var t: any UIMutableTraits = Traits(); mutations(&t) } }
public struct UIBackgroundTaskIdentifier: Equatable, Sendable { public static let invalid = UIBackgroundTaskIdentifier() }
@MainActor public final class UIApplication { public static let shared = UIApplication(); public func beginBackgroundTask(expirationHandler: (@MainActor @Sendable () -> Void)? = nil) -> UIBackgroundTaskIdentifier { .invalid }; public func endBackgroundTask(_ i: UIBackgroundTaskIdentifier) {} }
