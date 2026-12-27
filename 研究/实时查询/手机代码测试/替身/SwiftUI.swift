@_exported import Foundation
@_exported import UIKit
@MainActor public protocol View { func frame(width: CGFloat) -> Self; func background(_ c: Color) -> Self }
public struct Color: Sendable { public init(white: Double) {} }
@MainActor public final class ImageRenderer<C: View> { public init(content: C) {}; public var scale: CGFloat = 1; public var uiImage: UIImage? { UIImage() } }
@MainActor public final class UIHostingController<C: View> { public init(rootView: C) {}; public func sizeThatFits(in s: CGSize) -> CGSize { CGSize(width: 411, height: 300) } }
