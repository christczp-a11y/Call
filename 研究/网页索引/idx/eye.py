# 100 random numbers where a website's own name differs from the open map's, to be judged by eye. The half of the numbers the judge has not learnt from.
import sys,random; sys.argv=['x','.75','idx/idx3.db','/dev/null']; sys.path[:0]=['idx','soc']
import webnames3 as w, numpy as np
P=w.fit(w.learn&w.half).predict_proba(w.A)[:,1]; from tidy import tidy; from tongue import abroad,theirs
i=[k for k in np.flatnonzero(w.learn&~w.half&(P>=.75)) if not theirs(w.R[k][0],abroad(w.R[k][1],[w.R[k][9]]))]; print(len(i),'named on their own site from 75%, same name',round(float(w.y[i].mean()),4))
d=[k for k in i if not w.y[k] and tidy(w.R[k][9],w.R[k][1])[1] in('name','heading')]; random.seed(77); print(len(d),'different')
for j,k in enumerate(random.sample(d,110)): r=w.R[k]; print(j+1,'|',r[0][:3],'|',tidy(r[9],r[1])[0],'|',r[1],'| map:',r[13],'| sites',r[12],'| p',round(float(P[k]),2))
