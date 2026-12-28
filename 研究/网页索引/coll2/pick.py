import json,re,collections
D=''; R=json.load(open(D+'coll2/own_lists.json')); CA=set(open(D+'idx/npaca.txt').read().split()); TF={'800','888','877','866','855','844','833'}
FARM=re.compile(r'-verify-calls|verify-call-record|call-sources-for-accuracy|caller-information-accuracy|verify-caller-ids|who-called-me-from-\d|\d{10}|numbers(-\d)?/?$.*who-called|who-is-calling-from-this-number|scam|spam|robocall|hoax|fraud-alert',re.I)
FH=re.compile(r'consolidatetimes|whiitelist|parivrai|carladiab|cplemaire|bluesushi|mundo3dprint|leblogdewolni|fxmtrade|albergado|homedecorchamp|technewsenglish|collectionagencies|titfees|marshables|metapress|prono|wolni|tuyauplus|gagnant|legacysports|mvvmhabit|redwingnews|computertechlife|seriouslyinternet|thedailytribute|rdxhd|myliberla|toptierce|nexttnews',re.I)
L=[(r[1],u,r[2],r[3],r[4]) for u,r in R.items() if r[1]>0 and not FARM.search(u) and not FH.search(u)]
L.sort(key=lambda x:-x[0]); print(len(L))
for n,u,N,s,t in L:
    ti=t.strip().split('\n')[0][:60]
    print(n,'CA',sum(x[:3] in CA for x in N),'TF',sum(x[:3] in TF for x in N),u[8:110],'|',s[120:270].replace('\n',' '))
