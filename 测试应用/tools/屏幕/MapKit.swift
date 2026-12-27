// A stand-in for Apple's map. It knows the one shop that MAP_NAME names, answers after MAP_WAIT seconds, and draws a grey square.
@_exported import Foundation
import UIKit
public struct CLLocationCoordinate2D { public var latitude = 0.0, longitude = 0.0 }
public struct MKCoordinateRegion { public init() {}; public init(center: CLLocationCoordinate2D, latitudinalMeters: Double, longitudinalMeters: Double) {} }
public class MKPlacemark { public var coordinate = CLLocationCoordinate2D() }
public class MKMapItem { public let name: String?, phoneNumber: String?, placemark = MKPlacemark(); init(_ n: String, _ p: String) { name = n; phoneNumber = p } }
private let given = ProcessInfo.processInfo.environment
private func wait() async throws { try await Task.sleep(nanoseconds: UInt64((Double(given["MAP_WAIT"] ?? "") ?? 0.2) * 1e9)) }
public class MKLocalSearch {
    public class Request { public var naturalLanguageQuery: String?; public init() {} }
    public class Response { public let mapItems: [MKMapItem]; init(_ m: [MKMapItem]) { mapItems = m } }
    let q: String
    public init(request: Request) { q = request.naturalLanguageQuery ?? "" }
    public func start() async throws -> Response { try await wait(); guard let n = given["MAP_NAME"] else { throw URLError(.cannotFindHost) }; return Response([MKMapItem(n, q)]) }
}
public class MKMapSnapshotter {
    public class Options { public var region = MKCoordinateRegion(), size = CGSize(), traitCollection = UITraitCollection { _ in }; public init() {} }
    public class Snapshot { public let image: UIImage; init(_ s: CGSize) { image = UIImage(size: s) }; public func point(for c: CLLocationCoordinate2D) -> CGPoint { CGPoint(x: image.size.width / 2, y: image.size.height / 2) } }
    let o: Options
    public init(options: Options) { o = options }
    public func start() async throws -> Snapshot { try await wait(); return Snapshot(o.size) }
}
