// The app's rules for the name of a website (Facts/WebTrace.swift: names, unheaded, generic, place, cover, brand, spelled, tidy), in a form fast enough for millions of sites.
// In: host \t title \x01 title …   Out: host \t name or nothing \t flag (n: the site or page is about numbers, c: small ads, d: directory)
use regex::Regex; use std::{collections::{HashMap,HashSet},env,fs,io::{BufRead,BufWriter,Write}}; use unicode_normalization::UnicodeNormalization;
struct W{empty:HashSet<String>,regions:HashSet<String>,dirs:HashSet<String>,cut:Regex,head:Regex,tail:Regex,about_t:Regex,about_h:Regex,scam:Regex,small:Regex,listing:Regex,mark:Regex,par:Regex,firm:Regex,tm:Regex}
fn fold(s:&str)->String{ s.nfd().filter(|c|!unicode_normalization::char::is_combining_mark(*c)).collect::<String>().to_lowercase() }
fn words(s:&str)->Vec<String>{ fold(s).split(|c:char|!c.is_alphanumeric()).filter(|w|!w.is_empty()).map(|w|w.to_string()).collect() }
fn block(src:&str,name:&str)->String{ let i=src.find(name).expect(name); let r=&src[i..]; let a=r.find("\"\"\"").unwrap()+3; let b=r[a..].find("\"\"\"").unwrap(); r[a..a+b].to_string() }
impl W{
  fn place(&self,t:&str)->bool{ let p:Vec<String>=t.split(',').map(|x|words(x).join(" ")).filter(|x|!x.is_empty()&&!["usa","us","united states","canada"].contains(&x.as_str())).collect(); p.is_empty()||p.len()<4&&self.regions.contains(p.last().unwrap()) }
  fn generic(&self,t:&str)->bool{ let w=words(t); w.is_empty()||!t.chars().any(|c|c.is_alphabetic())||w.iter().all(|x|self.empty.contains(x)||x.chars().count()<2||x.parse::<i64>().is_ok())||self.place(t) }
  fn names(&self,t:&str)->Vec<String>{ let c=self.cut.replace_all(t,"\u{1}").to_string(); c.split('\u{1}').map(|p|{let q=p.trim_matches(|c|" -–—|·,.\t".contains(c)); let q=self.head.replace(q,"").to_string(); self.tail.replace(&q,"").to_string()}).filter(|p|p.chars().count()>1&&!self.generic(p)).collect() }
  fn brand(&self,site:&str,titles:&[String])->Option<String>{
    let label:String=site.split('.').next().unwrap_or("").chars().filter(|c|c.is_alphanumeric()).collect(); let enough=if label.chars().count()<=5{0.75}else{0.5};
    let mut often:HashMap<String,i32>=HashMap::new(); for t in titles{ for n in self.names(t){*often.entry(n).or_insert(0)+=1} }
    let mut top:Option<(String,(f64,i32,i64,String))>=None;
    for (n,k) in often{ let s=cover(&label,&n); if s<enough{continue} let r=((s*10.0).round(),k,-(n.chars().count() as i64),n.clone()); if let Some((_,t))=&top{ if r.partial_cmp(t)==Some(std::cmp::Ordering::Less){continue} } top=Some((n,r)); }
    let n=top?.0; Some(if n.chars().count()>44{spelled(&label,&n)}else{n})
  }
  fn tidy(&self,name:&str)->String{
    let mut n=self.mark.replace_all(name,"").trim_matches(|c|" |:–-•·,>+\t".contains(c)).to_string(); n=self.tm.replace_all(&n,"").to_string();
    if let Some(m)=self.par.find(&n){ if n[..m.start()].chars().count()>9&&!self.firm.is_match(m.as_str()){ n=n[..m.start()].to_string() } }
    let l:String=n.chars().filter(|c|c.is_alphabetic()).collect();
    if l.chars().count()>6&&l==l.to_uppercase()&&n.contains(' '){ n=n.split(' ').filter(|w|!w.is_empty()).map(|w|{ if w.chars().count()<4&&!["AND","THE","OF","DE","DES","DU","LA","LES","ET","FOR","INC","LTD"].contains(&w){w.to_string()}else{let mut c=w.chars(); let f=c.next().unwrap(); f.to_string()+&c.as_str().to_lowercase()} }).collect::<Vec<_>>().join(" ") }
    if n.chars().count()<=44{return n} let cut:String=n.chars().take(43).collect(); let c=match cut.rfind(' '){Some(i)=>cut[..i].to_string(),None=>cut}; c.trim_matches(|c|" ,-–&".contains(c)).to_string()+"…"
  }
}
fn cover(label:&str,name:&str)->f64{
  let l:Vec<char>=fold(label).chars().collect(); let w:Vec<Vec<char>>=words(name).iter().map(|x|x.chars().collect()).collect(); if l.is_empty()||w.is_empty()||name.contains('@'){return 0.0}
  let mut best=vec![0f64;l.len()+1];
  for word in &w{ let mut next=best.clone(); for i in 0..l.len(){ next[i+1]=next[i+1].max(next[i]); let mut k=0; while k<word.len()&&i+k<l.len()&&word[k]==l[i+k]{ k+=1; let v=best[i]+if k==1&&word.len()>2{0.8}else{k as f64}; if v>next[i+k]{next[i+k]=v} } } best=next }
  best[l.len()]/l.len() as f64
}
fn spelled(label:&str,title:&str)->String{ let w:Vec<&str>=title.split(' ').filter(|x|!x.is_empty()).collect(); let full=cover(label,title); for n in 1..=w.len(){ for i in 0..=(w.len()-n){ let t=w[i..i+n].join(" "); if cover(label,&t)>=full-0.001{return t} } } title.to_string() }
fn site(h:&str)->String{ let p:Vec<&str>=h.split('.').collect(); let n=p.len(); if n<=2{return h.to_string()} let short=p[n-1].len()==2&&(p[n-2].len()==2||["com","gov","org","net","gouv","edu","ac"].contains(&p[n-2])); p[n-(if short{3}else{2})..].join(".") }
fn main(){
  let a:Vec<String>=env::args().collect(); let src=fs::read_to_string(&a[1]).unwrap(); let set=|s:&str,c:char|s.split(|x|x==c||x=='\n').map(|w|w.trim().to_string()).filter(|w|!w.is_empty()).collect::<HashSet<String>>();
  let pull=|from:&str|{ let i=src.find(from).expect(from); let r=&src[i+from.len()..]; let a=r.find("#\"").unwrap()+2; let b=r[a..].find("\"#").unwrap(); r[a..a+b].to_string() };
  let look=|s:String|->String{ s.replace("(?<!\\d)\\d{3}-\\d{3}(?!-?\\d)","(?:^|\\D)\\d{3}-\\d{3}(?:$|[^\\d-]|-(?:\\D|$))") };
  let at=pull("private static func aboutNumbers("); let ah=pull("if page.host.range(of: "); eprintln!("title rule {}\nhost rule {}",&at.chars().take(300).collect::<String>(),&ah.chars().take(200).collect::<String>());
  let w=W{empty:set(&fold(&block(&src,"private static let empty")),' '),regions:set(&block(&src,"private static let regions"),','),dirs:set(&block(&src,"private static let directories"),' '),
    cut:Regex::new(r"^\[PDF\]\s*|\s+[|\-–—·•»›:]+(\s+|$)|\s*[|»]\s*|:\s+|\s\(@.*$|\s+https?://.*$").unwrap(),head:Regex::new(r"(?i)^(contact(ez)?|about|welcome to|bienvenue (à|chez)|find)( us)?\s+").unwrap(),tail:Regex::new(r"(?i)\.? (company )?(information|overview|profile)$").unwrap(),
    about_t:Regex::new(&look(at)).unwrap_or_else(|e|{eprintln!("title rule simplified: {}",e.to_string().lines().last().unwrap_or("")); Regex::new(r"(?i)area code \d{3}|\b\d{3} area code|reverse (phone|lookup)|phone (number )?lookup|caller id|who(se number| call(s|ed))|who is (this |calling from )?\(?\d{3}|(reports|comments) (for|about|on) \(?\d{3}|received call|reported numbers|(stop|block) calls|calls? from \(?\d{3}").unwrap()}),
    about_h:Regex::new(&ah).unwrap(),scam:Regex::new(r"(?i)\bscams?\b|scamtracker|\bspam|robo-?call|\barnaque").unwrap(),small:Regex::new(r"(?i)vendeur|\bseller\b|annonce|classified|craigslist|kijiji|marketplace|for sale by owner").unwrap(),
    listing:Regex::new("annuaire|directory|directories|yellow|registry|npi|opengov|repertoire|bottin|companies|contractors|providers|chamber").unwrap(),mark:Regex::new(r"[#*_\\\[\]^]+|<[^>]*>").unwrap(),par:Regex::new(r"\s*[,(]\s?.*$").unwrap(),firm:Regex::new(r"(?i)^\s*,\s*(inc|ltd|llc|ltée)").unwrap(),tm:Regex::new(r"[®™©]|\s*;.*$").unwrap()};
  let inp=std::io::stdin(); let mut o=BufWriter::new(std::io::stdout());
  for l in inp.lock().lines(){ let l=match l{Ok(x)=>x,Err(_)=>continue}; let mut f=l.splitn(2,'\t'); let h=f.next().unwrap(); let t:Vec<String>=f.next().unwrap_or("").split('\u{1}').map(|x|x.split_whitespace().collect::<Vec<_>>().join(" ")).collect(); let s=site(h);
    let dir=w.dirs.contains(&s); let fl=if !dir&&(w.about_h.is_match(h)||t.iter().any(|x|w.about_t.is_match(x)||w.scam.is_match(x))){'n'}else if w.small.is_match(h)||t.iter().any(|x|w.small.is_match(x)){'c'}else if dir||w.listing.is_match(h){'d'}else{'-'};
    let b=w.brand(&s,&t).map(|x|w.tidy(&x)).unwrap_or_default(); let _=writeln!(o,"{}\t{}\t{}\t{}",h,b.replace('\t'," "),fl,s); }
}
