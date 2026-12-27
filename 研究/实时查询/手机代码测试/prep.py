# Copies the app's files that need no screen into src/, with Apple's parts replaced by the stand-ins, so that they compile and run on Linux.
import os
import re
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../测试应用/App/'); r=lambda f: open(A+f,encoding='utf8').read()
w=lambda f,s: open('src/'+f,'w',encoding='utf8').write(s)
import os; os.makedirs('src',exist_ok=True)
s=r('Lookup.swift'); assert s.count('WebTrace.service')==1
w('Lookup.swift',s.replace('WebTrace.service','(ProcessInfo.processInfo.environment["SERVICE"].flatMap { URL(string: $0) } ?? WebTrace.service)'))
s=r('Library.swift'); s=s.replace('Bundle.main.url(forResource: "Data", withExtension: nil)!','URL(fileURLWithPath: ProcessInfo.processInfo.environment["PACK"]!)').replace('options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication]','options: [.atomic]'); w('Library.swift',s)
w('CallLog.swift',re.sub(r'\.completeFileProtection\w+','',r('CallLog.swift')).replace('options: [.atomic, ]','options: [.atomic]'))
s=r('ShowCallerIntent.swift'); i=s.index('/// From the text of a notification to a card.'); w('Ringing.swift','import UIKit\n'+s[i:])
s=r('CallerTestApp.swift'); m=re.search(r'@MainActor\nfinal class HomeModel.*?\n}\n',s,re.S); w('HomeModel.swift','import UIKit\nprotocol ObservableObject {}\n@propertyWrapper struct Published<T> { var wrappedValue: T; init(wrappedValue: T) { self.wrappedValue = wrappedValue } }\n@MainActor enum SelfClosing { static var on = false }\n'+m[0])
