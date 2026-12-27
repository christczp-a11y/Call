@_exported import Foundation
import UIKit
public struct CLLocationCoordinate2D { public var latitude = 0.0, longitude = 0.0; public init() {} }
public struct MKCoordinateRegion { public init() {}; public init(center: CLLocationCoordinate2D, latitudinalMeters: Double, longitudinalMeters: Double) {} }
public class MKPlacemark { public var coordinate = CLLocationCoordinate2D() }
public class MKMapItem { public var name: String?, phoneNumber: String?, placemark = MKPlacemark(); public init(_ n: String, _ p: String) { name = n; phoneNumber = p } }
/// What the stand-in map answers: seconds, name, seconds for the picture. A negative time never answers.
nonisolated(unsafe) public var stubMap: (wait: Double, name: String?, picture: Double, works: Bool) = (0.2, nil, 0.3, true)
func pause(_ s: Double) async throws { try await Task.sleep(nanoseconds: UInt64((s < 0 ? 60 : s) * 1e9)) }
public class MKLocalSearch {
    public class Request { public var naturalLanguageQuery: String?; public init() {} }
    public class Response { public let mapItems: [MKMapItem]; init(_ m: [MKMapItem]) { mapItems = m } }
    let q: String
    public init(request: Request) { q = request.naturalLanguageQuery ?? "" }
    public func start() async throws -> Response { try await pause(stubMap.wait); guard let n = stubMap.name else { throw URLError(.cannotFindHost) }; return Response([MKMapItem(n, q)]) }
}
public class MKMapSnapshotter {
    public class Options { public var region = MKCoordinateRegion(), size = CGSize(), traitCollection = UITraitCollection { _ in }; public init() {} }
    public class Snapshot { public let image = UIImage(); public func point(for c: CLLocationCoordinate2D) -> CGPoint { CGPoint(x: 42, y: 42) } }
    public init(options: Options) {}
    public func start() async throws -> Snapshot { try await pause(stubMap.picture); if !stubMap.works { throw URLError(.timedOut) }; return Snapshot() }
}
