import CallKit

final class CallDirectoryHandler: CXCallDirectoryProvider {
    override func beginRequest(with context: CXCallDirectoryExtensionContext) {
        let found = SharedNames.found.sorted { $0.key < $1.key }
        do {
            if context.isIncremental, SharedNames.loadedVersion == SharedNames.libraryVersion {
                // The library is in place: only the newly found names change, so this is quick enough for a ringing call.
                for (number, _) in found { context.removeIdentificationEntry(withPhoneNumber: number) }
                for (number, name) in found { context.addIdentificationEntry(withNextSequentialPhoneNumber: number, label: name) }
            } else {
                if context.isIncremental { context.removeAllIdentificationEntries() }
                try loadEverything(found, into: context)
                SharedNames.loadedVersion = SharedNames.libraryVersion
            }
            context.completeRequest()
        } catch {
            context.cancelRequest(withError: error)
        }
    }

    /// Entries must go in by ascending number, so the found names are merged into the library in order.
    private func loadEverything(_ found: [(key: Int64, value: String)], into context: CXCallDirectoryExtensionContext) throws {
        var rest = found[...]
        try LabelStore().forEach { number, name in
            while let next = rest.first, next.key <= number {
                context.addIdentificationEntry(withNextSequentialPhoneNumber: next.key, label: next.value)
                rest.removeFirst()
                if next.key == number { return true }
            }
            context.addIdentificationEntry(withNextSequentialPhoneNumber: number, label: name)
            return true
        }
        for next in rest { context.addIdentificationEntry(withNextSequentialPhoneNumber: next.key, label: next.value) }
    }
}
