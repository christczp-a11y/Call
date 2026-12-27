# What kind of company holds a block of numbers. Read name by name, the way the screenshot suggests; official filings give only the legal name.
import re,holders
PAGE=r"SPOK INC|AMERICAN MESSAGING|PAGING|BEEP|\bPAGE\b|ALLPAGE|PAGE PLUS|TELETOUCH|AQUIS COMM|REDI-CALL|MOBILFONE|PORTA-PHONE|DIAL-A-BEEPER|MATTHEWS RADIO|BAKER'S ELECTRONICS|CONTACT COMMUNICATIONS|PAGENET|METROCALL|ARCH WIRELESS"
RETAIL=r"YMAX|VONAGE|OOMA|MAGICJACK"
SAT=r"GLOBALSTAR"
CABLE=r"COMCAST|TWC|CHARTER|BHN|\bCOX\b|CABLEVISION|CSC VOICE|MIDCONTINENT|MCC TELEPHONY|MCC NETWORK|MEDIACOM|RCN TEL|GRANDE COMM|WOW!|WOW INTERNET|ARMSTRONG|SERVICE ELECTRIC|CLARITY TELECOM|SHENTEL|CEBRIDGE|KNOLOGY|ASTOUND|STARPOWER|VEXUS|LIBERTY COMMUNICATIONS OF PUERTO|CABLE|Shaw|Rogers Communications Canada Inc. \(Cable\)|Cogeco|Bragg|Videotron|Persona"
WHOLE=r"ONVOY|BANDWIDTH|LEVEL 3|PEERLESS|TELNYX|TERRA NOVA|INTELIQUENT|NEUTRAL TANDEM|COMMIO|SINCH|TWILIO|VOXBONE|PAC-WEST|PAC - WEST|GLOBAL CROSSING|BROADVOX|IP HORIZON|HD CARRIER|BRIGHTLINK|SKYE|PILOT COMM|QUALITY VOICE|WIDE VOICE|ENTELEGENT|TON80|FRACTEL|NUSO|EXIANT|EON TELECOM|AIRUS|PEERING HUB|CORETEL|INTEGRATED PATH|CORE COMMUNICATIONS|AHOI|WAVENATION|OPENTACT|BARR TELL|RIGHT CALL|VOIP INNOVATIONS|THE VOICE APPLICATION|INTERACTIVE SERVICES NETWORK|NORTH COUNTY COMMUNICATION|IDT AMERICA|ZCALL|INVOXIO|TELENGY|RINGSQUARED|IP LINK|TELXMEDIA|CALLWORKS|ELTOPIA|Iristel|Fibernetics|IXICA|ISP Telecom|Distributel|InnSysVoice|ExaTEL|Provincial Tel|Comwave|FGLTEL|IVIC|GREAT LAKES COMM|GLOBAL NAPS|TRUSTID|T3 COMM|LIVE WIRE NETWORKS|USFON|XCHANGE|SPRINGBOARD|RE-INVENT"
BIZ=r"TELEPORT|MCIMETRO|MCI WORLDCOM|PAETEC|ELECTRIC LIGHTWAVE|TC SYSTEMS|TPX|UTILITY TELECOM|FIRST COMMUNICATIONS|MATRIX TELECOM|TDS METROCOM|123 NET|STRATUS NETWORKS|ACCESS ONE|COOPERATIVE COMM|NORFOLK COUNTY|ACD TELECOM|BLOCK LINE|CLEAR RATE|INTRADO|FIRSTDIGITAL|SOUTH CAROLINA NET|FIDIUM ENT|XO |US LEC|FUSION|AIRESPRING|8X8|GRANITE|RINGCENTRAL|DIALPAD|FIVE9|NETCARRIER|GRID 4|LUMEN|ZAYO|Zayo|TELUS Integrated|Navigata|Beanfield|Primus|GT Group|Managed Network|AT&T ENTERPRISES|CENTURYLINK COMMUNICATIONS|BROADRIVER|SMART CITY|FREEDOM RING|LEVEL 3 TELECOM|FULL SERVICE NETWORK|ONE RING NETWORKS"
def group(co):
    if not isinstance(co,str) or co in ('','?'): return 'none'
    if re.search(PAGE,co): return 'page'
    if re.search(SAT,co): return 'sat'
    if holders.kind(co)=='M' or re.search(r'SOUTHERN COMMUNICATIONS SERVICES|DOCOMO PACIFIC|CHAT MOBILITY|PCS LLP|PTI PACIFICA',co): return 'cell'
    if re.search(RETAIL,co): return 'retail'
    if re.search(WHOLE,co): return 'whole'
    if re.search(CABLE,co): return 'cable'
    if re.search(BIZ,co): return 'biz'
    return 'local'
if __name__=='__main__':
    import duckdb; c=duckdb.connect('num.db',read_only=True); r=c.execute("select co,min(ctry),count(*) n from b8 group by 1").fetchall(); cp=dict(c.execute("select b8.co,count(distinct comp.n) n from comp join b8 using(k) where comp.d>=date '2025-12-28' group by 1").fetchall()); G={}
    for co,ct,n in r: a=G.setdefault((ct,group(co)),[0,0,0]); a[0]+=1; a[1]+=n; a[2]+=cp.get(co,0)
    for k,v in sorted(G.items()): print(k,'companies',v[0],'blocks',v[1],'complained numbers this year',v[2],'per 1,000 blocks',round(v[2]/v[1]*1000,1))
    print('businesses per block:',c.execute("select case when co in ('SPOK INC','AMERICAN MESSAGING SERVICES LLC','ABC PAGING CITY BEEPERS INC') then 'pager' else 'other US' end g,count(*),sum(coalesce(bz7.c,0))/count(*) from b8 left join bz7 using(k) where ctry='US' group by 1").fetchall())
