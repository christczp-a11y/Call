# The app as built: careful weights, owners found as often as measured (3.3% of spam, 70% of business, 2% of people). Same split by date as webexam.py.
import sys; sys.argv=[sys.argv[0]]+sys.argv[1:]
src=open('webexam.py').read().split("for label,args in")[0]; exec(src)
r=run(.05,.50,.02,(.033,.70,.02)); print(seg,'weights',r[:4])
for k,v in r[4].items(): print('   ',k,v)
