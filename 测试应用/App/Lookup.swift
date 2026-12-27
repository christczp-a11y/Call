import MapKit
import UIKit

/// Asks who holds a number while the phone rings: a search over public web pages and Apple's map, both at once.
/// They get the number, and the internet address that every request carries; nothing else about this phone or its owner. What they answer is shown and not kept.
@MainActor
enum Lookup {
    private static let key = "stayOffline"
    /// On until switched off in the app.
    static var on: Bool {
        get { !UserDefaults.standard.bool(forKey: key) }
        set { UserDefaults.standard.set(!newValue, forKey: key) }
    }

    struct Answer {
        let online: NumberFacts.Online
        /// Apple's map around the place. Goes with a name that came from there, and with no other.
        var map: UIImage? = nil
        let seconds: Double
    }

    /// The longest the card waits, in seconds. Nine searches out of ten took half a second on a computer; a phone rings for about twenty.
    static let patience = 2.5

    static func ask(_ digits: String) async -> Answer {
        let start = ContinuousClock.now, end = start + .seconds(patience)
        func answer(_ online: NumberFacts.Online, _ map: UIImage? = nil) -> Answer { Answer(online: online, map: map, seconds: (ContinuousClock.now - start) / .seconds(1)) }
        let web = Task { try await search(digits) }, place = Task { try await onMap(digits) }
        // The complaints since the last update, so that today's first card already knows them. Nothing to do on most calls.
        let list = Task { if Updater.due { _ = try await Updater.shared.run() } }
        let trace = await result(web, until: end)
        _ = await result(list, until: end)
        // The owner's own site settles it. A name from somebody else's page can be the wrong line of a list: then Apple's map goes first, if it knows the number.
        if let trace, trace.own, trace.name != nil { place.cancel(); return answer(.web(trace)) }
        if let known = await result(place, until: end), let place = known { return answer(.map(place.name), place.picture) }
        return answer(trace.map { .web($0) } ?? .failed)
    }

    // MARK: The web

    /// No cookies, no cache, and no word about which app, phone or language is asking.
    private static let session: URLSession = {
        let c = URLSessionConfiguration.ephemeral
        c.urlCache = nil
        c.httpAdditionalHeaders = ["User-Agent": "caller-lookup/1", "Accept-Language": "en"]
        return URLSession(configuration: c)
    }()

    private static func search(_ digits: String) async throws -> WebTrace {
        var request = URLRequest(url: WebTrace.service, timeoutInterval: patience)
        request.httpMethod = "POST"
        request.httpBody = WebTrace.question(digits)
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("application/json, text/event-stream", forHTTPHeaderField: "Accept")
        let (data, response) = try await session.data(for: request)
        guard (response as? HTTPURLResponse)?.statusCode == 200 else { throw WebTrace.Problem.refused }
        return WebTrace.read(digits, try WebTrace.pages(data))
    }

    // MARK: Apple's map

    private struct Place: @unchecked Sendable { let name: String, picture: UIImage }
    static let mapSize = CGSize(width: 84, height: 84)

    /// Nil when the map does not know the number. A name from the map may only be shown together with the map, so without a picture there is no answer either.
    private static func onMap(_ digits: String) async throws -> Place? {
        let request = MKLocalSearch.Request()
        request.naturalLanguageQuery = "+1" + digits
        let items = try await MKLocalSearch(request: request).start().mapItems
        guard let item = items.first(where: { String(($0.phoneNumber ?? "").filter { $0.isASCII && $0.isNumber }.suffix(10)) == digits }), let name = item.name else { return nil }
        let spot = item.placemark.coordinate, options = MKMapSnapshotter.Options()
        options.region = MKCoordinateRegion(center: spot, latitudinalMeters: 450, longitudinalMeters: 450)
        options.size = mapSize
        options.traitCollection = UITraitCollection { $0.userInterfaceStyle = .light; $0.displayScale = 3 }
        let map = try await MKMapSnapshotter(options: options).start(), at = map.point(for: spot)
        return Place(name: name, picture: UIGraphicsImageRenderer(size: mapSize).image { _ in
            map.image.draw(at: .zero)
            for (radius, color) in [(CGFloat(8), UIColor.white), (CGFloat(6), UIColor.black)] {
                color.setFill()
                UIBezierPath(ovalIn: CGRect(x: at.x - radius, y: at.y - radius, width: radius * 2, height: radius * 2)).fill()
            }
        })
    }

    // MARK: Waiting

    /// What the work brings, or nil when it fails or is not done in time. Does not wait for work that ignores being stopped.
    private static func result<T: Sendable>(_ work: Task<T, Error>, until end: ContinuousClock.Instant) async -> T? {
        await withCheckedContinuation { (waiting: CheckedContinuation<T?, Never>) in
            let first = First(waiting)
            Task { first.give(try? await work.value) }
            Task { try? await Task.sleep(until: end, clock: .continuous); first.give(nil); work.cancel() }
        }
    }

    /// Passes on the first of two answers.
    @MainActor
    private final class First<T: Sendable> {
        private var waiting: CheckedContinuation<T?, Never>?
        init(_ waiting: CheckedContinuation<T?, Never>) { self.waiting = waiting }
        func give(_ value: T?) { waiting?.resume(returning: value); waiting = nil }
    }
}
