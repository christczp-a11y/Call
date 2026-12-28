// Reads Common Crawl text archives and writes down every toll-free or Canadian-looking phone number a page prints, with what is needed to tell whose it is and whether it is a number of ours at all.
// scan4 <list of archive paths> <prefixes: npanxx to keep> <out folder> <workers> <downloads at once> <seconds>
// scan4 pages <out folder>      reads sites from standard input and prints how many pages of each were read altogether
//
// <name>.tsv.gz    number, site, numbers on the best page, length of its address, flags, pages, times on one page, language, title, words before, words after, next address after, last address before.
//                  The best page is the one with the fewest numbers.
// <name>.sites.gz  site, pages with a number, length of the shortest address, language, title there, the line with the copyright there
// <name>.words     O or C, number, numbers on the page, address, words around: pages that speak of calling out (O) or of nuisance calls (C) next to a number
// <name>.done      the archives that went into these files; pages.bin: pages per site (counted twice under two hashes, the smaller counts)
// Flags: 1 every time a fax, 2 a contact page, 4 the front page, 8 written with the country code 1, 16 written ddd-dddd, 32 area code in brackets, 64 a Canadian postcode on the page, 128 an American state with its ZIP code,
//        256 an e-mail or web address of this very site next to the number, 512 near the top of the page, 1024 near its end, and words that come at least twice: 2048 debt collection, 4096 call centre, 8192 telemarketing, 16384 opinion polls, 32768 charity; 65536 written ddd.dddd
use std::{collections::HashMap,env,fs,io::{BufRead,BufWriter,Read,Write},process::{Command,Stdio},sync::{Arc,Mutex,atomic::{AtomicU16,AtomicU64,AtomicUsize,Ordering::Relaxed}},thread,time::{Duration,Instant}};
use libdeflate_sys::*;
const TF:[u32;7]=[800,833,844,855,866,877,888];
struct Rec{cnt:u16,path:u16,flag:u32,pages:u32,times:u16,lang:u8,title:Vec<u8>,before:Vec<u8>,after:Vec<u8>,next:Vec<u8>,last:Vec<u8>}
struct Site{hits:u32,path:u16,lang:u8,title:Vec<u8>,right:Vec<u8>}
#[inline] fn dig(c:u8)->bool{c.is_ascii_digit()}
/// Length of one separator at p, 0 when there is none.
#[inline] fn sep(b:&[u8],p:usize)->usize{ match b.get(p){Some(b' ')|Some(b'.')|Some(b'-')|Some(b'/')=>1,Some(0xC2)=>if b.get(p+1)==Some(&0xA0){2}else{0},
  Some(0xE2)=>if b.get(p+1)==Some(&0x80)&&matches!(b.get(p+2),Some(0x90)|Some(0x91)|Some(0x93)|Some(0x89)|Some(0xAF)|Some(0x92)){3}else{0},_=>0} }
#[inline] fn seps(b:&[u8],mut p:usize,max:usize)->(usize,usize){let mut k=0;while k<max{let l=sep(b,p);if l==0{break}p+=l;k+=1}(p,k)}
#[inline] fn take(b:&[u8],p:usize,n:usize)->Option<u32>{ if p+n>b.len(){return None} let mut v=0u32; for i in 0..n{let c=b[p+i]; if !dig(c){return None} v=v*10+(c-b'0') as u32} Some(v)}
/// A phone number that starts at the digit p: (number, end, had a separator)
fn phone(b:&[u8],p:usize)->Option<(u64,usize,bool,u8)>{
  let mut q=p; let mut cc=false;
  if b[q]==b'1'{ q+=1; cc=true; let (r,_)=seps(b,q,3); q=r; if b.get(q)==Some(&b'('){q+=1} }
  let a=take(b,q,3)?; if a<200{return None} q+=3; let mut s=false;
  if b.get(q)==Some(&b')'){q+=1;s=true} let (r,k)=seps(b,q,3); q=r; s|=k>0;
  let br=q>p&&b[p..q].contains(&b')'); let e=take(b,q,3)?; if e<200||e%100==11{return None} q+=3; let (r,k)=seps(b,q,2); let dash=k>0&&(b[r-1]==b'-'||r-q>=3&&b[r-3]==0xE2&&matches!(b[r-1],0x90|0x91|0x93|0x92)); let dot=k==1&&b[r-1]==b'.'; q=r; let s2=k>0;
  let l=take(b,q,4)?; q+=4;
  if let Some(&c)=b.get(q){ if dig(c)||c==b'%'{return None} if (c==b'-'||c==b'.'||c==b'/')&&b.get(q+1).map_or(false,|x|dig(*x)){return None} }
  if s!=s2&&!cc&&!s{return None}
  if e==555&&l/100==1{return None}
  Some((a as u64*10_000_000+e as u64*10_000+l as u64,q,s&&s2||s&&k==0||s2,if dash{16}else{0}|if br{32}else{0}|if dot{64}else{0}))
}
/// What stands in front of the digits at p: 2 = "+1" or "1-" is part of the number itself, 3 = the code of another country ("+354 ", "+84 (0)", "0084 ") or a trunk zero "(0)", 0 = nothing that tells.
fn front(b:&[u8],p:usize)->u8{
  let mut q=p; let mut code:Vec<u8>=vec![]; let mut steps=0;
  while q>0&&steps<12{ let c=b[q-1]; steps+=1;
    if dig(c){ code.push(c); if code.len()>5{return 0} q-=1; continue }
    if c==b'+'{ code.reverse(); return if code.is_empty(){ if b[p]==b'1'{2}else{3} } else if code==b"1"{2}else{3} }
    if matches!(c,b' '|b'('|b')'|b'-'|b'.'|b'/'|0xA0|0xC2){ if c==b' '&&q>1&&b[q-2]==b' '{break} q-=1; continue }
    break }
  code.reverse(); if code.len()>=3&&&code[..2]==b"00"&&code[2]!=b'0'{return if &code[2..]==b"1"{2}else{3}} if code==b"0"{return 3}
  if b[p]==b'1'{2}else{0}
}
fn has(h:&[u8],w:&[u8])->bool{h.windows(w.len()).any(|x|x.eq_ignore_ascii_case(w))}
fn scan(b:&[u8],out:&mut Vec<(u64,u8,usize,usize)>){
  let n=b.len(); let mut i=0;
  while i<n{
    if !dig(b[i]){i+=1;continue}
    let p=i; let mut end=p; while end<n&&dig(b[end]){end+=1}
    let mut ok=end-p<=11;
    if p>0{ let c=b[p-1]; if matches!(c,b'='|b'&'|b'%'|b'#'|b'_'|b'$'){ok=false} if matches!(c,b'.'|b'-'|b'/')&&p>1&&(dig(b[p-2])||b[p-2]==b'/'){ok=false} }
    if ok{ if let Some((num,e,s,how))=phone(b,p){
      let from=p.saturating_sub(24); let before=&b[from..p];
      let fr=front(b,p); if fr==3||(b[p]==b'1'&&end-p==11&&(p==0||b[p-1]!=b'+')){i=e;continue} let plus=fr==2;
      if s||plus||has(before,b"tel")||has(before,b"phone")||has(before,b"t\xc3\xa9l")||has(before,b"call"){
        let fax=has(before,b"fax")||has(before,b"t\xc3\xa9l\xc3\xa9c")||has(before,b"telec"); out.push((num,if fax{1}else{0}|if plus{8}else{0}|how,p,e)); i=e; continue }
    } }
    i=end;
  }
}
/// Cuts a piece out of a text without splitting a letter; line breaks become "|".
fn cut(b:&[u8],mut from:usize,mut to:usize)->Vec<u8>{ to=to.min(b.len()); while from<to&&(b[from]&0xC0)==0x80{from+=1} while to>from&&to<b.len()&&(b[to]&0xC0)==0x80{to-=1}
  let mut o:Vec<u8>=Vec::with_capacity(to-from); for &c in &b[from..to]{ let c=if c==b'\n'{b'|'}else if c<32{b' '}else{c}; if (c==b' '||c==b'|')&&matches!(o.last(),Some(b' ')|Some(b'|')){ if c==b'|'{*o.last_mut().unwrap()=b'|'} continue } o.push(c) } o }
/// The surroundings of the last copyright sign; else of the last word "copyright".
fn right(b:&[u8])->Vec<u8>{ let at=(0..b.len().saturating_sub(1)).rev().find(|&i|b[i]==0xC2&&b[i+1]==0xA9).or_else(||{ if b.len()<9{return None} (0..b.len()-8).rev().find(|&i|(b[i]|32)==b'c'&&b[i..i+9].eq_ignore_ascii_case(b"copyright")) });
  match at{Some(i)=>{let mut o=cut(b,i.saturating_sub(50),i); o.push(b'~'); o.extend(cut(b,i,i+100)); o},None=>vec![]} }
const STATES:&[u8]=b"AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR ";
/// 64 a Canadian postcode, 128 an American state with its ZIP code.
fn country(b:&[u8])->u8{ let mut f=0; let n=b.len(); let up=|c:u8|c.is_ascii_uppercase(); let word=|c:u8|c.is_ascii_alphanumeric();
  for i in 0..n.saturating_sub(5){ if !up(b[i])||i>0&&word(b[i-1]){continue}
    if f&64==0&&dig(b[i+1])&&up(b[i+2])&&b"ABCEGHJKLMNPRSTVXY".contains(&b[i]){ let j=if b[i+3]==b' '||b[i+3]==b'-'{i+4}else if b[i+3]==0xC2{i+5}else{i+3}; if j+2<n&&dig(b[j])&&up(b[j+1])&&dig(b[j+2])&&!b.get(j+3).map_or(false,|c|word(*c)){f|=64} }
    if f&128==0&&up(b[i+1])&&(b[i+2]==b' '||b[i+2]==b','||b[i+2]==0xC2){ let mut j=i+3; if b.get(j)==Some(&b' '){j+=1} if take(b,j,5).is_some()&&!b.get(j+5).map_or(false,|c|word(*c))&&STATES.chunks(3).any(|s|s[..2]==b[i..i+2]){f|=128} }
    if f==192{break} } f }
/// The language of a page by its small words: e f s p d i n j, x = another script, ? = too little text.
fn tongue(b:&[u8])->u8{ let b=&b[..b.len().min(40_000)]; let mut k=[0u32;8]; let (mut far,mut near)=(0u32,0u32); let mut i=0; let n=b.len();
  while i<n{ let c=b[i]; if c.is_ascii_alphabetic(){ let s=i; while i<n&&(b[i].is_ascii_alphabetic()||b[i]>=0xC3&&b[i]<=0xC5||(b[i]&0xC0)==0x80&&b[i-1]>=0xC3&&b[i-1]<=0xC5){i+=1} near+=(i-s) as u32; if i-s<=6{ let w=b[s..i].to_ascii_lowercase(); let g:&[usize]=match &w[..]{
      b"the"|b"and"|b"of"|b"our"|b"your"|b"with"|b"for"|b"you"|b"we"|b"are"=>&[0], b"les"|b"des"|b"et"|b"du"|b"nous"|b"vous"|b"pour"|b"est"|b"une"|b"dans"|b"sur"|b"votre"|b"notre"=>&[1],
      b"el"|b"los"|b"las"|b"del"|b"por"|b"con"|b"una"|b"y"|b"su"=>&[2], b"para"|b"que"=>&[2,3], b"os"|b"em"|b"uma"|b"com"|b"da"|b"dos"|b"ou"|b"nossa"|b"seu"=>&[3], b"der"|b"die"|b"und"|b"mit"|b"das"|b"ist"|b"von"|b"auf"=>&[4],
      b"il"|b"di"|b"che"|b"per"|b"della"|b"sono"|b"alla"=>&[5], b"het"|b"een"|b"van"|b"voor"|b"en"|b"niet"=>&[6], b"yang"|b"dan"|b"untuk"|b"dengan"|b"kami"|b"ini"|b"anda"=>&[7], _=>&[]}; for &x in g{k[x]+=1} } continue }
    if c>=0xC6{far+=1} i+=1 }
  if far*3>near&&far>20{return b'x'} let (m,v)=k.iter().enumerate().max_by_key(|x|(x.1,8-x.0)).map(|(a,b)|(a,*b)).unwrap(); if v<4{b'?'}else{b"efspdinj"[m]} }
fn low(b:&[u8])->String{ String::from_utf8_lossy(b).to_lowercase() }
/// The site whose address starts at p, without "www.".
fn host_at(b:&[u8],p:usize)->Option<&[u8]>{ let mut s=p; if b.len()>s+4&&b[s..s+4].eq_ignore_ascii_case(b"www."){s+=4}
  let mut e=s; while e<b.len()&&e-s<=60&&(b[e].is_ascii_alphanumeric()||b[e]==b'.'||b[e]==b'-'){e+=1} while e>s&&!b[e-1].is_ascii_alphanumeric(){e-=1}
  let d=&b[s..e]; let k=d.iter().rposition(|c|*c==b'.')?; let t=&d[k+1..]; if k<2||t.len()<2||t.len()>12||!t.iter().all(|c|c.is_ascii_alphabetic()){None}else{Some(d)} }
/// The sites of all e-mail and web addresses between two places.
fn addresses(b:&[u8],from:usize,to:usize)->Vec<Vec<u8>>{ let mut v=vec![]; let mut i=from; while i<to{
  let p=if b[i]==b'@'{i+1}else if b[i]==b':'&&b[i..].starts_with(b"://"){i+3}else if (b[i]|32)==b'w'&&b.len()>i+4&&b[i..i+4].eq_ignore_ascii_case(b"www.")&&(i==0||!(b[i-1].is_ascii_alphanumeric()||matches!(b[i-1],b'/'|b'.'|b'@'))){i}else{i+=1;continue};
  if let Some(d)=host_at(b,p){v.push(d.to_ascii_lowercase()); i=p+d.len()}else{i=p.max(i+1)} } v }
const SECOND:&[&[u8]]=&[b"com",b"co",b"org",b"net",b"gov",b"edu",b"ac",b"qc",b"on",b"bc",b"ab",b"mb",b"sk",b"ns",b"nb",b"nl",b"pe",b"yk",b"nt",b"nu",b"gc",b"gouv",b"gob",b"or",b"ne"];
/// What a site registered: "shop.acme.co.uk" -> "acme.co.uk", and only its own word: "acme".
fn base(h:&[u8])->(&[u8],&[u8]){ let d:Vec<usize>=h.iter().enumerate().filter(|x|*x.1==b'.').map(|x|x.0).collect(); let k=d.len(); if k<1{return (h,h)} let mut n=2; if k>=2&&h.len()-d[k-1]==3&&SECOND.contains(&&h[d[k-2]+1..d[k-1]]){n=3}
  let s=if k<n{0}else{d[k-n]+1}; (&h[s..],&h[s..d[k-(n-1).min(k)]]) }
fn same(a:&[u8],b:&[u8])->bool{ let (x,y)=(base(a),base(b)); x.0==y.0||x.1.len()>3&&x.1==y.1 }
const TELL:&[(u32,&str)]=&[(2048,"collection agenc"),(2048,"collections agenc"),(2048,"debt collect"),(2048,"debt recovery"),(2048,"recouvrement"),(2048,"receivables management"),(2048,"collection services"),(4096,"call centre"),(4096,"call center"),(4096,"contact centre"),(4096,"contact center"),(4096,"centre d'appel"),
  (4096,"centres d'appel"),(4096,"answering service"),(8192,"telemarketing"),(8192,"lead generation"),(8192,"appointment setting"),(8192,"t\u{e9}l\u{e9}marketing"),(8192,"telesales"),(8192,"cold call"),(8192,"outbound call"),(16384,"market research"),(16384,"opinion poll"),(16384,"public opinion"),(16384,"sondage"),
  (16384,"survey research"),(16384,"focus group"),(32768,"registered charity"),(32768,"charitable"),(32768,"bienfaisance"),(32768,"donate now"),(32768,"make a donation"),(32768,"fundrais")];
struct Words{hit:Vec<bool>}
fn four(b:&[u8])->usize{ let v=u32::from_le_bytes([b[0].to_ascii_lowercase(),b[1].to_ascii_lowercase(),b[2].to_ascii_lowercase(),b[3].to_ascii_lowercase()]); (v.wrapping_mul(0x9E37_79B1)>>16) as usize }
impl Words{ fn new()->Words{ let mut hit=vec![false;65536]; for (_,w) in TELL{hit[four(w.as_bytes())]=true} Words{hit} }
  fn flags(&self,b:&[u8])->u32{ let mut k=[0u8;5]; for i in 0..b.len().saturating_sub(18){ if b[i]<b'A'||!self.hit[four(&b[i..i+4])]{continue} for (f,w) in TELL{ if b[i..].len()>=w.len()&&b[i..i+w.len()].eq_ignore_ascii_case(w.as_bytes()){ let x=(f.trailing_zeros()-11) as usize; k[x]=k[x].saturating_add(1) } } }
    k.iter().enumerate().map(|(i,n)|if *n>=2{2048u32<<i}else{0}).sum() } }
const CELLS:usize=1<<27;
/// How many pages of a site were read, kept in two tables under two hashes; a clash can only make the number too large, so the smaller one counts.
struct Pages{a:Vec<AtomicU16>,b:Vec<AtomicU16>}
fn cells(h:&[u8])->(usize,usize){ let mut x=0xcbf2_9ce4_8422_2325u64; for c in h{x=(x^*c as u64).wrapping_mul(0x100_0000_01b3)} (((x^(x>>32)).wrapping_mul(0x9E37_79B9_7F4A_7C15)>>37) as usize,((x^(x>>29)).wrapping_mul(0xC2B2_AE3D_27D4_EB4F)>>37) as usize) }
impl Pages{
  fn open(folder:&str)->Pages{ let mut v:Vec<AtomicU16>=(0..2*CELLS).map(|_|AtomicU16::new(0)).collect(); if let Ok(mut f)=fs::File::open(format!("{folder}/pages.bin")){ let mut buf=vec![0u8;1<<20]; let mut at=0; loop{ let mut k=0; while k<buf.len(){ let n=f.read(&mut buf[k..]).unwrap(); if n==0{break} k+=n } if k==0{break} for c in buf[..k].chunks_exact(2){ v[at]=AtomicU16::new(u16::from_le_bytes([c[0],c[1]])); at+=1 } } assert_eq!(at,2*CELLS) } let b=v.split_off(CELLS); Pages{a:v,b} }
  fn add(&self,h:&[u8]){ let (i,j)=cells(h); for x in [&self.a[i],&self.b[j]]{ let v=x.load(Relaxed); if v<65535{x.store(v+1,Relaxed)} } }
  fn of(&self,h:&[u8])->u16{ let (i,j)=cells(h); self.a[i].load(Relaxed).min(self.b[j].load(Relaxed)) }
  fn save(&self,folder:&str){ let t=format!("{folder}/pages.tmp"); { let mut o=BufWriter::with_capacity(1<<20,fs::File::create(&t).unwrap()); for x in self.a.iter().chain(self.b.iter()){o.write_all(&x.load(Relaxed).to_le_bytes()).unwrap()} o.flush().unwrap(); } fs::rename(t,format!("{folder}/pages.bin")).unwrap(); } }
const OUT:&[&str]=&["call display","caller id","caller-id","callerid","call you from","calling you from","calls you from","contact you from","calling from the number","call from this number","calls from this number","call from the number","calls will come from","call will come from","calls come from","will appear on your","will show on your","show up on your","appears on your phone","appear on your phone","you may receive a call from","you will receive a call from","you may get a call from","we may call you","we will call you","may be calling you","calls are made from","call may come from","outbound call","outgoing calls","afficheur","vous appeler du","vous appeler au moyen","vous appellera","vous appellerons","appel provenant du","appels provenant du","appels proviennent","appel proviendra","num\u{e9}ro affich\u{e9}","num\u{e9}ro qui s'affiche"];
const BAD:&[&str]=&["scam","spam call","spammer","fraud","robocall","robo call","robo-call","telemarket","unsolicited call","unwanted call","nuisance call","phishing","keeps calling","keep calling","kept calling","harass","fake call","spoof","impersonat","pretending to be","claimed to be","claiming to be","arnaque","t\u{e9}l\u{e9}market","ind\u{e9}sirable","hame\u{e7}onnage","usurp","canular"];
fn pack(name:&str,f:impl FnOnce(&mut BufWriter<std::process::ChildStdin>)){ let mut c=Command::new("gzip").arg("-2").stdin(Stdio::piped()).stdout(fs::File::create(name).unwrap()).spawn().unwrap(); { let mut o=BufWriter::with_capacity(1<<20,c.stdin.take().unwrap()); f(&mut o); o.flush().unwrap(); } assert!(c.wait().unwrap().success()); }
fn row(o:&mut impl Write,parts:&[&[u8]]){ for p in parts{ o.write_all(b"\t").unwrap(); o.write_all(p).unwrap(); } o.write_all(b"\n").unwrap(); }
/// Everything one page tells, put into the two maps.
struct Tools{ca:Vec<u8>,words:Words}
impl Tools{
  fn keep(&self,n:u64)->bool{ self.ca[(n/10_000) as usize]==1||TF.contains(&((n/10_000_000) as u32)) }
  fn page(&self,u:&[u8],body:&[u8],nums:&mut Vec<(u64,u8,usize,usize)>,map:&mut HashMap<(u64,Vec<u8>),Rec>,sites:&mut HashMap<Vec<u8>,Site>,text:&mut Vec<u8>,all:&Pages)->u64{
    let Some(s)=u.windows(3).position(|x|x==b"://") else{return 0}; let r=&u[s+3..]; let e=r.iter().position(|c|matches!(*c,b'/'|b'?'|b'#'|b':')).unwrap_or(r.len()); let mut host=r[..e].to_ascii_lowercase(); if host.starts_with(b"www."){host.drain(..4);} let pl=(r.len()-e).min(65535) as u16; all.add(&host);
    nums.clear(); scan(body,nums); let some=nums.iter().any(|x|self.keep(x.0)); let front=pl<=1&&host.ends_with(b".ca"); if !some&&!front{return 0}
    let title=||{ let tl=body.iter().position(|c|*c==b'\n').unwrap_or(body.len()); cut(body,0,tl.min(110)) }; let la=tongue(body);
    { let e=sites.entry(host.clone()).or_insert_with(||Site{hits:0,path:65535,lang:b'?',title:vec![],right:vec![]}); if some{e.hits+=1} if pl<e.path{ e.path=pl; e.lang=la; e.title=title(); let c=right(body); if !c.is_empty(){e.right=c} }else if e.right.is_empty(){ e.right=right(body) } }
    if !some{return 0}
    { let mut kept=0; let many=nums.len(); for &(n,_,s,e) in nums.iter(){ if !self.keep(n){continue} if kept>=40{break}
      let l=low(&body[s.saturating_sub(170)..(e+170).min(body.len())]); let o=OUT.iter().any(|w|l.contains(w)); let c=BAD.iter().any(|w|l.contains(w)); if !o&&!c{continue} kept+=1;
      if o{text.push(b'O')} if c{text.push(b'C')} let _=write!(text,"\t{n}\t{many}\t"); text.extend_from_slice(u); text.push(b'\t');
      text.extend(body[s.saturating_sub(200)..(e+200).min(body.len())].iter().map(|c|if matches!(*c,b'\t'|b'\r'|b'\n'){b' '}else{*c})); text.push(b'\n'); } }
    let ad=&r[e..]; let mut whole:u32=if pl<=1{4}else if has(ad,b"contact")||has(ad,b"about")||has(ad,b"joindre")||has(ad,b"coordonn")||has(ad,b"propos")||has(ad,b"location"){2}else{0};
    let mut at:Vec<usize>=(0..nums.len()).collect(); at.sort_by_key(|&i|(nums[i].0,i)); let cnt=(1..at.len()).filter(|&k|nums[at[k]].0!=nums[at[k-1]].0).count()+1; let cnt=cnt.min(65535) as u16;
    whole|=country(body) as u32|self.words.flags(body); let t=title(); let mut k=0; let mut hits=0;
    while k<at.len(){ let mut j=k; while j<at.len()&&nums[at[j]].0==nums[at[k]].0{j+=1} let mine=&at[k..j]; k=j; let n=nums[mine[0]].0; if !self.keep(n){continue} hits+=1;
      let mut f=whole; let mut fax=1u32; let (mut next,mut last)=(vec![],vec![]);
      for &i in mine{ let (_,g,s,e)=nums[i]; f|=(g&0xBE) as u32|((g&64) as u32)<<10; fax&=(g&1) as u32; if s<800{f|=512} if body.len()-e<1500{f|=1024}
        if i-mine[0]>400&&f&256!=0{continue} let from=if i>0{nums[i-1].3}else{0}.max(s.saturating_sub(250)); let to=if i+1<nums.len(){nums[i+1].2}else{body.len()}.min(e+250);
        for (x,back) in addresses(body,e,to).into_iter().map(|x|(x,false)).chain(addresses(body,from.min(s),s).into_iter().rev().map(|x|(x,true))){ if same(&x,&host){f|=256}else if back{ if last.is_empty(){last=x} }else if next.is_empty(){next=x} } }
      f|=fax; let i=mine[0]; let (_,_,s,e)=nums[i]; let times=mine.len().min(65535) as u16;
      let q=map.entry((n,host.clone())).or_insert_with(||Rec{cnt:65535,path:65535,flag:1,pages:0,times:0,lang:b'?',title:vec![],before:vec![],after:vec![],next:vec![],last:vec![]}); q.pages+=1; q.flag=(q.flag&f&1)|((q.flag|f)&!1); q.times=q.times.max(times);
      if q.next.is_empty(){q.next=next} if q.last.is_empty(){q.last=last}
      if (cnt,pl)<(q.cnt,q.path){ q.cnt=cnt; q.path=pl; q.lang=la; q.title=t.clone(); let from=if i>0{nums[i-1].3}else{0}; q.before=cut(body,from.max(s.saturating_sub(110)).min(s),s); let to=if i+1<nums.len(){nums[i+1].2}else{body.len()}; q.after=cut(body,e,to.min(e+40).max(e)); } }
    hits }
}
fn main(){
  let a:Vec<String>=env::args().collect();
  if a[1]=="pages"{ let p=Pages::open(&a[2]); let mut o=BufWriter::new(std::io::stdout().lock()); for l in std::io::stdin().lock().split(b'\n'){ let l=l.unwrap(); writeln!(o,"{}",p.of(&l)).unwrap(); } return }
  let list:Vec<String>=fs::read_to_string(&a[1]).unwrap().lines().map(|s|s.to_string()).collect();
  let mut ca=vec![0u8;1_000_000]; for l in fs::read_to_string(&a[2]).unwrap().lines(){ if let Ok(v)=l.trim().parse::<usize>(){ if v<1_000_000{ca[v]=1} } } let tools=Arc::new(Tools{ca,words:Words::new()});
  let (out,w,dl,secs)=(a[3].clone(),a[4].parse::<usize>().unwrap(),a[5].parse::<usize>().unwrap(),a[6].parse::<u64>().unwrap());
  fs::create_dir_all(&out).unwrap(); let done:std::collections::HashSet<String>=fs::read_dir(&out).unwrap().filter_map(|e|e.ok()).filter(|e|e.file_name().to_string_lossy().ends_with(".done")).flat_map(|e|fs::read_to_string(e.path()).unwrap_or_default().lines().map(|s|s.to_string()).collect::<Vec<_>>()).collect();
  let all=Arc::new(Pages::open(&out)); let list:Arc<Vec<String>>=Arc::new(list.into_iter().filter(|p|!done.contains(p)).collect()); let next=Arc::new(AtomicUsize::new(0)); let t0=Instant::now(); let saved=Arc::new(Mutex::new(Instant::now()));
  let gate=Arc::new(Mutex::new((0usize,Instant::now(),Instant::now()))); let st=Arc::new([const{AtomicU64::new(0)};6]);   // files, bytes, pages, hits, refused, failed
  let hs:Vec<_>=(0..w).map(|id|{ let (list,tools,next,gate,st,out,all,saved)=(list.clone(),tools.clone(),next.clone(),gate.clone(),st.clone(),out.clone(),all.clone(),saved.clone()); thread::spawn(move||{
    let d=unsafe{libdeflate_alloc_decompressor()}; let mut buf=vec![0u8;4<<20]; let mut map:HashMap<(u64,Vec<u8>),Rec>=HashMap::new(); let mut sites:HashMap<Vec<u8>,Site>=HashMap::new(); let mut text:Vec<u8>=vec![]; let mut mine:Vec<String>=vec![]; let mut part=0; let tag=std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_secs();
    let mut flush=|map:&mut HashMap<(u64,Vec<u8>),Rec>,sites:&mut HashMap<Vec<u8>,Site>,text:&mut Vec<u8>,mine:&mut Vec<String>|{ if mine.is_empty(){return} let f=format!("{out}/{tag}_{id}_{part}"); part+=1;
      // in the order of sites, so that what repeats within a site takes no room
      let mut v:Vec<_>=map.drain().collect(); v.sort_unstable_by(|x,y|(&x.0.1,x.0.0).cmp(&(&y.0.1,y.0.0)));
      pack(&format!("{f}.tsv.gz"),|o|for ((n,h),r) in &v{ write!(o,"{n}\t").unwrap(); o.write_all(h).unwrap(); write!(o,"\t{}\t{}\t{}\t{}\t{}\t{}",r.cnt,r.path,r.flag,r.pages,r.times,r.lang as char).unwrap(); row(o,&[&r.title,&r.before,&r.after,&r.next,&r.last]) });
      let mut v:Vec<_>=sites.drain().collect(); v.sort_unstable_by(|x,y|x.0.cmp(&y.0)); pack(&format!("{f}.sites.gz"),|o|for (h,r) in &v{ o.write_all(h).unwrap(); write!(o,"\t{}\t{}\t{}",r.hits,r.path,r.lang as char).unwrap(); row(o,&[&r.title,&r.right]) });
      fs::write(format!("{f}.words"),&text).unwrap(); text.clear(); fs::write(format!("{f}.done"),mine.join("\n")+"\n").unwrap(); mine.clear(); };
    let mut nums:Vec<(u64,u8,usize,usize)>=vec![];
    loop{
      if t0.elapsed().as_secs()>=secs{break} let k=next.fetch_add(1,Relaxed); if k>=list.len(){break} let path=&list[k]; let mut raw:Vec<u8>=Vec::with_capacity(90<<20); let mut got=false;
      for _ in 0..30{
        loop{ let mut g=gate.lock().unwrap(); let now=Instant::now(); if g.0<dl&&now>=g.1&&now>=g.2{g.0+=1;g.1=now+Duration::from_millis(400);break} drop(g); thread::sleep(Duration::from_millis(20)); }
        raw.clear(); let mut c=Command::new("curl").args(["-sSf","-m","240"]).args(["-A","text-archive-reader/1"]).arg(format!("https://data.commoncrawl.org/{path}")).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().unwrap();
        let _=c.stdout.take().unwrap().read_to_end(&mut raw); let ok=c.wait().unwrap().success(); let mut g=gate.lock().unwrap(); g.0-=1;
        if ok{got=true;break} st[4].fetch_add(1,Relaxed); g.2=Instant::now()+Duration::from_secs(1); drop(g); thread::sleep(Duration::from_secs(2));
      }
      if !got{st[5].fetch_add(1,Relaxed);continue}
      let mut p=0; let (mut pages,mut hits)=(0u64,0u64);
      while p<raw.len(){
        let (mut i,mut o)=(0usize,0usize); let r=unsafe{libdeflate_gzip_decompress_ex(d,raw[p..].as_ptr() as *const _,raw.len()-p,buf.as_mut_ptr() as *mut _,buf.len(),&mut i,&mut o)};
        if r==libdeflate_result_LIBDEFLATE_INSUFFICIENT_SPACE{ if buf.len()>512<<20{break} let l=buf.len()*2; buf.resize(l,0); continue }
        if r!=libdeflate_result_LIBDEFLATE_SUCCESS||i==0{break} p+=i; let b=&buf[..o];
        let Some(he)=b.windows(4).position(|x|x==b"\r\n\r\n") else{continue}; let (h,body)=(&b[..he],&b[he+4..]);
        let Some(u)=h.windows(17).position(|x|x==b"WARC-Target-URI: ") else{continue}; let u=&h[u+17..]; let u=&u[..u.iter().position(|c|*c==b'\r').unwrap_or(u.len())]; pages+=1;
        hits+=tools.page(u,body,&mut nums,&mut map,&mut sites,&mut text,&all);
      }
      mine.push(path.clone()); let f=st[0].fetch_add(1,Relaxed)+1; st[1].fetch_add(raw.len() as u64,Relaxed); st[2].fetch_add(pages,Relaxed); st[3].fetch_add(hits,Relaxed);
      if f%50==0{ let s=t0.elapsed().as_secs_f64(); eprintln!("{f} files {:.0} s {:.1} GB {:.0} MB/s {} pages {} hits, refused {}, failed {}",s,st[1].load(Relaxed) as f64/1e9,st[1].load(Relaxed) as f64/1e6/s,st[2].load(Relaxed),st[3].load(Relaxed),st[4].load(Relaxed),st[5].load(Relaxed)); }
      if mine.len()>=50{flush(&mut map,&mut sites,&mut text,&mut mine)}
      if let Ok(mut s)=saved.try_lock(){ if s.elapsed().as_secs()>1200{ all.save(&out); *s=Instant::now() } }
    }
    flush(&mut map,&mut sites,&mut text,&mut mine); unsafe{libdeflate_free_decompressor(d)};
  })}).collect(); for h in hs{h.join().unwrap()} all.save(&a[3]);
  let s=t0.elapsed().as_secs_f64(); eprintln!("done {} files {:.0} s {:.1} GB {} pages {} hits, refused {}, failed {}",st[0].load(Relaxed),s,st[1].load(Relaxed) as f64/1e9,st[2].load(Relaxed),st[3].load(Relaxed),st[4].load(Relaxed),st[5].load(Relaxed));
}
#[cfg(test)] mod tests{ use super::*;
  #[test] fn fronts(){
    for (t,want) in [("Tel +354 641 2345",None),("Tel: +1 604 875 4111",Some(8)),("call 1-800-463-3339",Some(24)),("Phone (604) 875-4111 now",Some(48)),("Tel: +1(604)875-4111",Some(56)),("Tel +84 236 353 1234",None),("Tel +84 (0) 236 353 1234",None),("Tel (0)236 353 1234",None),
      ("Tel 0084 236 353 1234",None),("5 604 875 4111",Some(0)),("+604 875 4111",None),("2026-12-08 604-875-4111",Some(16)),("+16048754111",Some(8)),("phone 6048754111",Some(0)),("+7 (905) 500-1234",None),("+7 905 500 1234",None),("Tel.: +1\u{a0}604\u{a0}875\u{a0}4111",Some(8)),("fax +1 604-875-4111",Some(25)),
      ("+1.604.875.4111",Some(72)),("604.875.4111",Some(64)),("604 875.4111",Some(64)),("+91-905-223-4567",None),("tel:+1-604-875-4111",Some(24)),("$1,000 604-875-4111",Some(16)),("+49 604 875 4111",None),("Tel 13822234567",None),("Tel 1 382 223 4567",Some(8)),("Tel +13822234567",Some(8)),("604\u{2013}875\u{2013}4111",Some(16)),("604 604 2345",Some(0)),("(604) 444 2345",Some(32))]{
      let mut o=vec![]; scan(t.as_bytes(),&mut o); assert_eq!(o.first().map(|x|x.1),want,"{t}"); }
    let mut o=vec![]; scan(b"604 875 4111 604 875 4112, 1 604 875 4113",&mut o); assert_eq!(o.len(),3); assert_eq!(o[2].1,8);
  }
  #[test] fn pages(){
    assert_eq!(country(b"899 W 12th Ave, Vancouver, BC V5Z 1M9 Canada"),64); assert_eq!(country(b"Seattle, WA 98101 USA"),128); assert_eq!(country(b"Calle 10 # 43 E 31, Medellin 050021"),0); assert_eq!(country(b"V5Z1M9 and OR 97201-1234"),192); assert_eq!(country(b"XV5Z 1M9X A1 IT 12345 MB 12345"),0);
    assert_eq!(tongue(b"We are the best plumbers and our team is ready for you with the tools"),b'e'); assert_eq!(tongue(b"Nous sommes les plombiers et vous pour une dans des"),b'f'); assert_eq!(tongue(b"Los mejores productos para el hogar y la oficina con una por las"),b's');
    assert_eq!(tongue("Купить твердотопливный котел".as_bytes()),b'x'); assert_eq!(tongue(b"Hello"),b'?');
    let r=String::from_utf8(right("Home\nAcme Ltd © 2026 Acme Plumbing Ltd. All rights reserved\nTerms".as_bytes())).unwrap(); assert!(r.contains("~© 2026 Acme Plumbing Ltd. All rights reserved|Terms"),"{r}"); assert!(String::from_utf8(right(b"x\nCopyright 2025\nAcme")).unwrap().contains("Copyright 2025|Acme"));
  }
  #[test] fn sites(){
    let f=|h:&str|{ let b=h.as_bytes().to_vec(); let (x,y)=base(&b); (String::from_utf8(x.to_vec()).unwrap(),String::from_utf8(y.to_vec()).unwrap()) };
    for (h,x,y) in [("shop.acme.co.uk","acme.co.uk","acme"),("acme.ca","acme.ca","acme"),("www2.acme.com","acme.com","acme"),("clinic.gov.bc.ca","gov.bc.ca","gov"),("acme.on.ca","acme.on.ca","acme"),("on.ca","on.ca","on"),("localhost","localhost","localhost"),("a.b.c.acme.org","acme.org","acme")]{ assert_eq!(f(h),(x.to_string(),y.to_string()),"{h}") }
    assert!(same(b"mail.acme.ca",b"acme.com")); assert!(!same(b"gmail.com",b"acme.com")); assert!(!same(b"abc.ca",b"abc.com"));
    let t=b"Acme|info@acme.ca.|(604) 875-4111|www.Other-Shop.com/x|https://www.third.org and 3.5 @home"; let v:Vec<String>=addresses(t,0,t.len()).into_iter().map(|x|String::from_utf8(x).unwrap()).collect(); assert_eq!(v,["acme.ca","other-shop.com","third.org"]);
    let w=Words::new(); assert_eq!(w.flags(b"We are a collection agency. Debt Collection in Canada. One call centre. And more words here."),2048); assert_eq!(w.flags("Notre centre d'appel et vos centres d'appels, télémarketing, TÉLÉMARKETING telemarketing!!              ".as_bytes()),4096|8192);
  }
  #[test] fn whole_page(){
    let t=Tools{ca:{let mut v=vec![0u8;1_000_000]; v[604875]=1; v},words:Words::new()}; let p=Pages{a:(0..CELLS).map(|_|AtomicU16::new(0)).collect(),b:(0..CELLS).map(|_|AtomicU16::new(0)).collect()}; let (mut n,mut m,mut s,mut x)=(vec![],HashMap::new(),HashMap::new(),vec![]);
    let body="Acme Plumbing - Vancouver\nCall 604-875-4111 today\nWe work\nPartner: Best Tiles 604-875-4222 info@besttiles.ca\n899 W 12th Ave, Vancouver, BC V5Z 1M9\nOffice (604) 875-4111 office@acme.ca\n© 2026 Acme Plumbing Ltd."; let k=t.page(b"https://www.Acme.ca/contact",body.as_bytes(),&mut n,&mut m,&mut s,&mut x,&p); assert_eq!(k,2);
    let r=&m[&(6048754111,b"acme.ca".to_vec())]; assert_eq!((r.cnt,r.times,r.pages,r.lang),(2,2,1,b'?')); assert_eq!(r.flag&(2|16|32|64|256|512|1024|1),2|16|32|64|256|512|1024); assert_eq!(r.next,b""); assert_eq!(String::from_utf8_lossy(&r.before),"Acme Plumbing - Vancouver|Call "); assert_eq!(String::from_utf8_lossy(&r.after)," today|We work|Partner: Best Tiles ");
    let r=&m[&(6048754222,b"acme.ca".to_vec())]; assert_eq!(r.next,b"besttiles.ca"); assert_eq!(r.last,b""); assert_eq!(r.flag&256,0);
    let q=&s[&b"acme.ca".to_vec()]; assert_eq!(q.hits,1); assert_eq!(String::from_utf8_lossy(&q.right),", BC V5Z 1M9|Office (604) 875-4111 office@acme.ca|~© 2026 Acme Plumbing Ltd."); assert_eq!(p.of(b"acme.ca"),1); assert_eq!(p.of(b"other.ca"),0);
    assert_eq!(t.page(b"https://nobody.com/x",b"no number here",&mut n,&mut m,&mut s,&mut x,&p),0); assert_eq!(t.page(b"https://front.ca/",b"Front Ltd\nno number",&mut n,&mut m,&mut s,&mut x,&p),0); assert!(s.contains_key(&b"front.ca".to_vec())&&!s.contains_key(&b"nobody.com".to_vec()));
  }
}
