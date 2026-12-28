# Copies the app's files into the build folder. What draws and what decides stays word for word; only lines that need an iPhone are cut or pointed elsewhere.
# Usage: python3 prep.py OUT
import os,re,sys
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../App/'); out=sys.argv[1]; os.makedirs(out,exist_ok=True)
read=lambda f: open(A+f,encoding='utf8').read()
def write(f,s): open(os.path.join(out,f),'w',encoding='utf8').write(s)
def swap(s,a,b,n=1): assert s.count(a)==n,(a,s.count(a)); return s.replace(a,b)
env='ProcessInfo.processInfo.environment'
write('CardView.swift',read('CardView.swift'))
write('Lookup.swift',swap(read('Lookup.swift'),'WebTrace.service',f'({env}["SERVICE"].flatMap {{ URL(string: $0) }} ?? WebTrace.service)'))
write('Library.swift',swap(swap(read('Library.swift'),'Bundle.main.url(forResource: "Data", withExtension: nil)!',f'URL(fileURLWithPath: {env}["PACK"]!)'),'options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication]','options: [.atomic]'))
for f in ('CallLog.swift','Marks.swift'): write(f,re.sub(r', \.completeFileProtection\w*','',read(f)))
s=read('ShowCallerIntent.swift'); write('Ringing.swift','import UIKit\n'+s[s.index('/// From the text of a notification to a card.'):])
s=read('RingPage.swift'); write('RingPage.swift','import SwiftUI\n'+s[s.index('/// The card on a page of its own'):])
s=read('CallerTestApp.swift'); write('Home.swift','import SwiftUI\n'+s[s.index('@MainActor\nfinal class HomeModel'):])
s=read('SelfCheck.swift').strip(); assert s.startswith('#if targetEnvironment(simulator)') and s.endswith('#endif'); write('SelfCheck.swift',s[s.index('\n'):-len('#endif')])
write('Phone.swift',f'''import SwiftUI
extension URL {{
    static var applicationSupportDirectory: URL {{ URL(fileURLWithPath: {env}["HOMEDIR"]!) }}
    static var documentsDirectory: URL {{ applicationSupportDirectory }}
}}
/// Needs a phone that rings. Here it is only a switch.
@MainActor enum SelfClosing {{ static var on = false }}
@MainActor enum RingPage {{ static var on = true }}
/// Needs the settings of a phone.
@MainActor enum Banner {{
    enum State: Equatable {{ case off, half, on, loading, failed(String) }}
    static func refresh(_ show: (State) -> Void) async {{ show({env}["BANNER"] == nil ? .off : .on) }}
    static func openSettings() async {{}}
}}
/// Needs a phone with contacts. Here three public offices are saved.
enum SavedNumbers {{
    nonisolated(unsafe) static var on = {env}["CONTACTS"] != nil
    static func load() -> Saved? {{ on ? Saved(names: ["6048754111": "Vancouver General", "6046469999": "Burnaby RCMP", "8339778287": "Statistics Canada"]) : nil }}
    static func switchOn() async -> Bool {{ on = true; return true }}
    static func switchOff() {{ on = false }}
    static func refresh() async {{}}
}}
''')
