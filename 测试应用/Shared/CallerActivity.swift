import ActivityKit

struct CallerAttributes: ActivityAttributes {
    struct ContentState: Codable, Hashable {
        var name: String
        var number: String
    }
}
