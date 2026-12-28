// Only the names and shapes the app uses, copied from Apple's documentation, so that the parts that need an iPhone can be read by a compiler here.
// This finds typing mistakes and wrong isolation. It proves nothing about what the system does.
@_exported import Foundation
import SwiftUI

public struct LocalizedStringResource: ExpressibleByStringInterpolation, Sendable { public init(stringLiteral: String) {} }
public struct IntentDescription: ExpressibleByStringLiteral, Sendable { public init(stringLiteral: String) {}; public init(_ s: LocalizedStringResource) {} }
public struct IntentDialog: ExpressibleByStringInterpolation, Sendable { public init(stringLiteral: String) {} }
public enum IntentAuthenticationPolicy: Sendable { case alwaysAllowed, requiresAuthentication }
public struct IntentModes: OptionSet, Sendable {
    public let rawValue: Int
    public init(rawValue: Int) { self.rawValue = rawValue }
    public struct ForegroundMode: Sendable { public static let dynamic = ForegroundMode(), immediate = ForegroundMode(), deferred = ForegroundMode() }
    public struct Current: Sendable { public let canContinueInForeground: Bool }
    public static let background = IntentModes(rawValue: 1), foreground = IntentModes(rawValue: 2)
    public static func foreground(_ m: ForegroundMode) -> IntentModes { foreground }
}
public struct IntentSystemContext: Sendable { @available(iOS 26.0, *) public var currentMode: IntentModes.Current { fatalError() } }
public protocol IntentResult: Sendable {}
public protocol ReturnsValue<Value>: IntentResult { associatedtype Value: Sendable }
public protocol ProvidesDialog: IntentResult {}
public protocol ShowsSnippetView: IntentResult {}
public struct Plain: IntentResult {}
public struct Full<Value: Sendable>: ReturnsValue, ProvidesDialog, ShowsSnippetView {}
extension IntentResult where Self == Plain { public static func result() -> Plain { Plain() } }
extension IntentResult {
    public static func result<V: Sendable, C: View>(value: V, dialog: IntentDialog, view: C) -> Self where Self == Full<V> { Full() }
}
public protocol ParameterSummary {}
public struct Summary<Intent>: ParameterSummary { public struct Words: ExpressibleByStringInterpolation {
    public init(stringLiteral: String) {}; public init(stringInterpolation: Parts) {}
    public struct Parts: StringInterpolationProtocol { public init(literalCapacity: Int, interpolationCount: Int) {}; public mutating func appendLiteral(_ s: String) {}; public mutating func appendInterpolation<V>(_ k: KeyPath<Intent, V>) {} } }
    public init(_ w: Words) {} }
@propertyWrapper public struct Parameter<Value: Sendable>: Sendable { public init(title: LocalizedStringResource) {}; public var wrappedValue: Value { get { fatalError() } set {} }; public var projectedValue: Parameter<Value> { self } }
public struct ConfirmationActionName: Sendable { public static func custom(acceptLabel: LocalizedStringResource, acceptAlternatives: [LocalizedStringResource], denyLabel: LocalizedStringResource, denyAlternatives: [LocalizedStringResource]) -> ConfirmationActionName { fatalError() } }
public protocol AppIntent: Sendable {
    associatedtype Result: IntentResult
    associatedtype Words: ParameterSummary
    static var title: LocalizedStringResource { get }
    static var description: IntentDescription? { get }
    static var openAppWhenRun: Bool { get }
    static var authenticationPolicy: IntentAuthenticationPolicy { get }
    @available(iOS 26.0, *) static var supportedModes: IntentModes { get }
    static var parameterSummary: Words { get }
    init()
    func perform() async throws -> Result
}
extension AppIntent {
    public typealias Parameter = AppIntents.Parameter
    public typealias Summary = AppIntents.Summary<Self>
    public static var description: IntentDescription? { nil }
    public static var openAppWhenRun: Bool { false }
    public static var authenticationPolicy: IntentAuthenticationPolicy { .alwaysAllowed }
    @available(iOS 26.0, *) public static var supportedModes: IntentModes { .background }
    public static var parameterSummary: some ParameterSummary { AppIntents.Summary<Self>("") }
    public var systemContext: IntentSystemContext { fatalError() }
    @available(iOS 26.0, *) public func continueInForeground(_ dialog: IntentDialog? = nil, alwaysConfirm: Bool = true) async throws {}
    public func requestConfirmation<C: View>(actionName: ConfirmationActionName, dialog: IntentDialog, @ViewBuilder view: () -> C) async throws {}
}
public struct AppShortcutPhrase<I: AppIntent>: ExpressibleByStringInterpolation { public init(stringLiteral: String) {}; public init(stringInterpolation: Parts) {}
    public enum Token { case applicationName }
    public struct Parts: StringInterpolationProtocol { public init(literalCapacity: Int, interpolationCount: Int) {}; public mutating func appendLiteral(_ s: String) {}; public mutating func appendInterpolation(_ t: Token) {} } }
public struct AppShortcut { public init<I: AppIntent>(intent: I, phrases: [AppShortcutPhrase<I>], shortTitle: LocalizedStringResource, systemImageName: String) {} }
@resultBuilder public enum AppShortcutsBuilder { public static func buildBlock(_ s: AppShortcut...) -> [AppShortcut] { s } }
public protocol AppShortcutsProvider { @AppShortcutsBuilder static var appShortcuts: [AppShortcut] { get } }
