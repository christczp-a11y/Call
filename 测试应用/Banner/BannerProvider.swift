import CallKit
import Foundation

/// Hands the owners' names to the system, which shows them in its own call banner and in the list of recent calls. Runs when the owner of the phone switches the list on, and once after an update of the app.
final class BannerProvider: CXCallDirectoryProvider {
    override func beginRequest(with context: CXCallDirectoryExtensionContext) {
        // …/CallerTest.app/PlugIns/this.appex: the tables lie in the app around it, once for all.
        let folder = Bundle.main.bundleURL.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Data")
        do {
            guard let part = (Bundle.main.object(forInfoDictionaryKey: "BannerPart") as? String).flatMap(BannerLines.Part.init) else { throw CocoaError(.fileReadCorruptFile) }
            let lines = try BannerLines(folder: folder, english: !(Locale.preferredLanguages.first ?? "en").hasPrefix("zh"))
            if context.isIncremental { context.removeAllIdentificationEntries() }
            // The system allows this process little memory: nothing may pile up between two numbers.
            lines.each(part) { number, line in autoreleasepool { context.addIdentificationEntry(withNextSequentialPhoneNumber: number, label: line) } }
            context.completeRequest()
        } catch {
            context.cancelRequest(withError: error)
        }
    }
}
