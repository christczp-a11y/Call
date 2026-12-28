import CallKit
import Foundation

/// The owners' names in Apple's own call banner. It works without the shortcut and while the phone is in use, but only for numbers in our book. The owner of the phone switches the two lists on in the system settings.
@MainActor
enum Banner {
    enum State: Equatable { case off, half, on, loading, failed(String) }
    static let lists = ["ca.callertest.app.calldir", "ca.callertest.app.tollfree"]
    private static let key = "bannerBook"
    private static var loading = false
    private static var build: String { Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? "" }

    /// Each list that is switched on, or what the system says when it cannot tell.
    private static func switchedOn() async throws -> [String] {
        var on: [String] = []
        for id in lists {
            let status = try await CXCallDirectoryManager.sharedInstance.enabledStatusForExtension(withIdentifier: id)
            if status == .enabled { on.append(id) }
        }
        return on
    }

    static func openSettings() async { try? await CXCallDirectoryManager.sharedInstance.openSettings() }

    /// Says how things stand. After an update of the app the system still holds the names of the old book: each list that is on gets the new one, once.
    static func refresh(_ show: (State) -> Void) async {
        guard !loading else { return }
        do {
            let on = try await switchedOn(), stands: State = on.isEmpty ? .off : on.count < lists.count ? .half : .on
            var done = UserDefaults.standard.dictionary(forKey: key) as? [String: String] ?? [:]
            let old = on.filter { done[$0] != build }
            guard !old.isEmpty else { show(stands); return }
            show(.loading)
            loading = true
            defer { loading = false }
            for id in old {
                try await CXCallDirectoryManager.sharedInstance.reloadExtension(withIdentifier: id)
                done[id] = build
                UserDefaults.standard.set(done, forKey: key)
            }
            show(stands)
        } catch {
            // 7: the system is at it already, right after the switch was turned on. The next look at this page tells more.
            let e = error as NSError
            show(e.domain == CXErrorDomainCallDirectoryManager && e.code == 7 ? .loading : .failed("\(e.domain.components(separatedBy: ".").last ?? "") \(e.code)"))
        }
    }

}
