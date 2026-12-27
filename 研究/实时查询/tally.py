# How the cards of the stored answers change: known offline, asked, flagged before and after, named.
import re,sys,collections,os
sys.argv=['x','none']; sys.stdout=open(os.devnull,'w'); exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'judge.py')).read().split("want=")[0]); sys.stdout=sys.__stdout__
os.chdir(os.environ['DATA']+'/swiftonline'); p3={l.split('\t')[0] for l in open('../swiftweb/names3.tsv')}
blk=re.findall(r'^(\d{10}) (ASKED|known) \n   BEFORE (.*)\n   AFTER  (.*)\n   EN     (.*)$',open('cards.txt').read(),re.M); T=collections.defaultdict(collections.Counter)
flag=lambda s:'像骚扰推销' in s.split(' | ')[0] or s.startswith('可能是骚扰推销') or '被投诉' in s.split(' | ')[0]
for n,k,b,a,e in blk:
    x='fresh web' if n in p3 else g(n)
    if k=='known': T[x]['known offline']+=1; continue
    T[x]['asked']+=1; T[x]['flagged before']+=flag(b); T[x]['flagged after']+=flag(a); T[x]['named']+=('网站写着它' in a)
for x in T: print(x,dict(T[x]))
