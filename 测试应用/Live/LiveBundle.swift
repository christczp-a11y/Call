import ActivityKit
import SwiftUI
import WidgetKit

@main
struct LiveBundle: WidgetBundle {
    var body: some Widget { CallerLiveActivity() }
}

struct CallerLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: CallerAttributes.self) { context in
            VStack(alignment: .leading, spacing: 4) {
                Text("B · \(context.state.name)").font(.title2.bold())
                Text(context.state.number).foregroundStyle(.secondary)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding()
        } dynamicIsland: { context in
            DynamicIsland {
                DynamicIslandExpandedRegion(.center) {
                    Text("B · \(context.state.name)").font(.headline)
                }
                DynamicIslandExpandedRegion(.bottom) { Text(context.state.number) }
            } compactLeading: {
                Text("B")
            } compactTrailing: {
                Text(context.state.name).lineLimit(1).frame(maxWidth: 90)
            } minimal: {
                Text("B")
            }
        }
    }
}
