import Foundation
import Security

/// Small values shared by the app and its call directory extension.
/// A shared keychain group needs no setup in the developer portal, unlike an app group.
enum SharedNames {
    /// Change this when labels.bin changes, so the extension loads the whole library again.
    static let libraryVersion = "1"

    /// Names found while a call was ringing, by phone number.
    static var found: [Int64: String] {
        get { (try? JSONDecoder().decode([Int64: String].self, from: read("found") ?? Data())) ?? [:] }
        set { write("found", try? JSONEncoder().encode(newValue)) }
    }

    static var loadedVersion: String? {
        get { read("loadedVersion").map { String(decoding: $0, as: UTF8.self) } }
        set { write("loadedVersion", newValue.map { Data($0.utf8) }) }
    }

    private static func query(_ key: String) -> [CFString: Any] {
        var q: [CFString: Any] = [kSecClass: kSecClassGenericPassword, kSecAttrService: "callertest", kSecAttrAccount: key]
        if let group = Bundle.main.object(forInfoDictionaryKey: "SharedKeychainGroup") as? String { q[kSecAttrAccessGroup] = group }
        return q
    }

    private static func read(_ key: String) -> Data? {
        var q = query(key)
        q[kSecReturnData] = true
        var result: CFTypeRef?
        guard SecItemCopyMatching(q as CFDictionary, &result) == errSecSuccess else { return nil }
        return result as? Data
    }

    private static func write(_ key: String, _ data: Data?) {
        SecItemDelete(query(key) as CFDictionary)
        guard let data else { return }
        var q = query(key)
        q[kSecValueData] = data
        // Readable while the phone is locked, because most calls arrive then.
        q[kSecAttrAccessible] = kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
        SecItemAdd(q as CFDictionary, nil)
    }
}
