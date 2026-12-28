import Contacts
import Foundation

/// The numbers in the phone's contacts, if its owner has allowed that. They are read on this phone and stay on it.
enum SavedNumbers {
    private static let key = "comparesContacts"
    static var on: Bool { UserDefaults.standard.bool(forKey: key) }
    private static let file = URL.applicationSupportDirectory.appending(path: "saved.json")
    static func load() -> Saved? { on ? try? JSONDecoder().decode(Saved.self, from: Data(contentsOf: file)) : nil }

    /// The system asks the owner once. False when the answer is no.
    static func switchOn() async -> Bool {
        guard (try? await CNContactStore().requestAccess(for: .contacts)) == true else { return false }
        UserDefaults.standard.set(true, forKey: key)
        await refresh()
        return true
    }

    static func switchOff() {
        UserDefaults.standard.set(false, forKey: key)
        try? FileManager.default.removeItem(at: file)
    }

    /// Reads the contacts anew: when the app opens, and with the daily update.
    static func refresh() async {
        guard on else { return }
        await Task.detached(priority: .utility) {
            let wanted = [CNContactGivenNameKey, CNContactFamilyNameKey, CNContactOrganizationNameKey, CNContactPhoneNumbersKey] as [CNKeyDescriptor]
            var names: [String: String] = [:]
            let read: Void? = try? CNContactStore().enumerateContacts(with: CNContactFetchRequest(keysToFetch: wanted)) { person, _ in
                let own = [person.givenName, person.familyName].filter { !$0.isEmpty }.joined(separator: " "), name = own.isEmpty ? person.organizationName : own
                guard !name.isEmpty else { return }
                for n in person.phoneNumbers { if case .number(let digits) = Caller.read(n.value.stringValue).caller { names[digits] = name } }
            }
            guard read != nil, let data = try? JSONEncoder().encode(Saved(names: names)) else { return }
            try? FileManager.default.createDirectory(at: .applicationSupportDirectory, withIntermediateDirectories: true)
            try? data.write(to: file, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
        }.value
    }
}
