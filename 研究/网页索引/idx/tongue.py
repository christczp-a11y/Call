# Which sites speak neither English nor French? Their "Canadian" numbers are mostly numbers of another country: Medellín is 604 too, Da Nang is 236. Used for what the first reader wrote down; the new one looks at each page.
import re,unicodedata
HOME=set('the and of our your with for you we are les des et du nous vous pour est une dans sur votre notre from about home accueil services'.split())
AWAY=set('el los las del por con una y su para os em uma da dos seu der die und mit das ist von auf di che della sono alla het een voor niet yang untuk dengan kami ini inicio contacto contato kontakt nosotros empresa sobre nuestra nuestros tienda venta sitio oficial und für über uns bei della chi siamo prodotti azienda onze hakkında iletişim ürünleri và của cho tại về chúng liên hệ công ty'.split())
SECOND=re.compile(r'\.(com|gov|edu|org|net|gob|co)\.(?!ca$|us$)[a-z]{2}$')
def strange(c): return ord(c)>0x24F and c.isalpha() and not 0x1E00<=ord(c)<0x1EA0 or 0x1EA0<=ord(c)<=0x1EF9 or c in 'ăđơưĂĐƠƯ'
def abroad(h,titles):
    """'country' an address of another country, 'latin' Spanish and the like, 'script' letters that are not ours, '' none of these"""
    if h.endswith('.ca'): return ''
    if SECOND.search(h): return 'country'
    t=' '.join(titles); w=re.findall(r'[^\W\d_]+',unicodedata.normalize('NFC',t).lower()); s=sum(strange(x) for x in t); a=sum(x in AWAY for x in w); e=sum(x in HOME for x in w)
    if s>=4 and s*4>sum(x.isalpha() for x in t) or s>=3 and e==0: return 'script'
    return 'latin' if a>=2 and a>e else ''
def theirs(n,what):
    """Is this number on such a site another country's? Counted on prefixes nobody uses here: Spanish pages nearly always, pages in other letters one in forty."""
    return what=='country' or what=='latin' and n[:3] not in ('800','888','877','866','855','844','833')
