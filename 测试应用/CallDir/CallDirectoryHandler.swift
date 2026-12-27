import CallKit

final class CallDirectoryHandler: CXCallDirectoryProvider {
    override func beginRequest(with context: CXCallDirectoryExtensionContext) {
        do {
            let store = try LabelStore()
            if context.isIncremental { context.removeAllIdentificationEntries() }
            try store.forEach { number, name in
                context.addIdentificationEntry(withNextSequentialPhoneNumber: number, label: name)
                return true
            }
            context.completeRequest()
        } catch {
            context.cancelRequest(withError: error)
        }
    }
}
