// The few names from Apple's other libraries that the app uses, for the compiler only.
import Foundation
import SwiftUI
import UIKit

public struct CXCall: Sendable { public let uuid = UUID(), isOutgoing = false, hasConnected = false, hasEnded = false }
public protocol CXCallObserverDelegate: AnyObject { func callObserver(_ observer: CXCallObserver, callChanged call: CXCall) }
public final class CXCallObserver { public init() {}; public var calls: [CXCall] { [] }; public func setDelegate(_ d: CXCallObserverDelegate?, queue: DispatchQueue?) {} }

public let CXErrorDomainCallDirectoryManager = "com.apple.CallKit.error.calldirectorymanager"
public final class CXCallDirectoryManager: @unchecked Sendable {
    public enum EnabledStatus: Int, Sendable { case unknown, disabled, enabled }
    public static let sharedInstance = CXCallDirectoryManager()
    public func enabledStatusForExtension(withIdentifier id: String) async throws -> EnabledStatus { .unknown }
    public func reloadExtension(withIdentifier id: String) async throws {}
    public func openSettings() async throws {}
}
open class CXCallDirectoryProvider { public init() {}; open func beginRequest(with context: CXCallDirectoryExtensionContext) {} }
public final class CXCallDirectoryExtensionContext {
    public var isIncremental: Bool { false }
    public func addIdentificationEntry(withNextSequentialPhoneNumber n: Int64, label: String) {}
    public func removeAllIdentificationEntries() {}
    public func completeRequest(completionHandler: ((Bool) -> Void)? = nil) {}
    public func cancelRequest(withError e: Error) {}
}
public func autoreleasepool<T>(_ f: () throws -> T) rethrows -> T { try f() }

public final class BGAppRefreshTaskRequest { public init(identifier: String) {}; public var earliestBeginDate: Date? }
public final class BGTaskScheduler { nonisolated(unsafe) public static let shared = BGTaskScheduler(); public func submit(_ r: BGAppRefreshTaskRequest) throws {} }

extension UIApplication {
    public enum State: Sendable { case active, inactive, background }
    public var applicationState: State { .active }
    public var isProtectedDataAvailable: Bool { true }
}
public struct BackgroundTask: Sendable { public static func appRefresh(_ s: String) -> BackgroundTask { BackgroundTask() } }
@MainActor public protocol Scene {}
@MainActor public struct WindowGroup<C: View>: Scene { public init(@ViewBuilder _ c: () -> C) {} }
@MainActor public struct Changed2: Scene {}
extension Scene {
    public func onChange<T: Equatable>(of v: T, _ f: @escaping (T, T) -> Void) -> some Scene { Changed2() }
    public func backgroundTask(_ t: BackgroundTask, action: @escaping @Sendable () async -> Void) -> some Scene { Changed2() }
}
@MainActor public protocol App { associatedtype Body: Scene; var body: Body { get }; init() }
extension App { public static func main() {} }
extension URL {
    public static var applicationSupportDirectory: URL { URL(fileURLWithPath: "/") }
    public static var documentsDirectory: URL { URL(fileURLWithPath: "/") }
}
@MainActor @propertyWrapper public struct ObservedObject<T: ObservableObject> { public init(wrappedValue: T) { self.wrappedValue = wrappedValue }; public var wrappedValue: T }

public enum CNEntityType: Sendable { case contacts }
public protocol CNKeyDescriptor {}
extension String: CNKeyDescriptor {}
public let CNContactGivenNameKey = "givenName", CNContactFamilyNameKey = "familyName", CNContactOrganizationNameKey = "organizationName", CNContactPhoneNumbersKey = "phoneNumbers"
public struct CNPhoneNumber: Sendable { public let stringValue = "" }
public struct CNLabeledValue<V> { public let value: V }
public final class CNContact { public let givenName = "", familyName = "", organizationName = "", phoneNumbers: [CNLabeledValue<CNPhoneNumber>] = [] }
public final class CNContactFetchRequest { public init(keysToFetch: [CNKeyDescriptor]) {} }
public final class CNContactStore {
    public init() {}
    public func requestAccess(for t: CNEntityType) async throws -> Bool { true }
    public func enumerateContacts(with r: CNContactFetchRequest, usingBlock: (CNContact, UnsafeMutablePointer<ObjCBool>) -> Void) throws {}
}
