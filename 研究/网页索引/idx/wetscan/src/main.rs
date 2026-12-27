// Reads Common Crawl text archives and writes down every North American phone number a page prints: number, site, how many numbers stand on that page, title.
// wetscan <list of archive paths> <prefixes.txt: Canadian npanxx in use> <out folder> <workers> <downloads at once> <seconds> [us]
use std::{collections::HashMap,env,fs,io::{BufWriter,Read,Write},process::{Command,Stdio},sync::{Arc,Mutex,atomic::{AtomicU64,AtomicUsize,Ordering::Relaxed}},thread,time::{Duration,Instant}};
use libdeflate_sys::*;
const TF:[u32;7]=[800,833,844,855,866,877,888];
struct Rec{cnt:u16,path:u16,flag:u8,pages:u32,title:Vec<u8>}
#[inline] fn dig(c:u8)->bool{c.is_ascii_digit()}
/// Length of one separator at p, 0 when there is none.
#[inline] fn sep(b:&[u8],p:usize)->usize{ match b.get(p){Some(b' ')|Some(b'.')|Some(b'-')|Some(b'/')=>1,Some(0xC2)=>if b.get(p+1)==Some(&0xA0){2}else{0},
  Some(0xE2)=>if b.get(p+1)==Some(&0x80)&&matches!(b.get(p+2),Some(0x90)|Some(0x91)|Some(0x93)|Some(0x89)|Some(0xAF)|Some(0x92)){3}else{0},_=>0} }
#[inline] fn seps(b:&[u8],mut p:usize,max:usize)->(usize,usize){let mut k=0;while k<max{let l=sep(b,p);if l==0{break}p+=l;k+=1}(p,k)}
#[inline] fn take(b:&[u8],p:usize,n:usize)->Option<u32>{ if p+n>b.len(){return None} let mut v=0u32; for i in 0..n{let c=b[p+i]; if !dig(c){return None} v=v*10+(c-b'0') as u32} Some(v)}
/// A phone number that starts at the digit p: (number, end, had a separator)
fn phone(b:&[u8],p:usize)->Option<(u64,usize,bool)>{
  let mut q=p; let mut cc=false;
  if b[q]==b'1'{ q+=1; cc=true; let (r,_)=seps(b,q,3); q=r; if b.get(q)==Some(&b'('){q+=1} }
  let a=take(b,q,3)?; if a<200{return None} q+=3; let mut s=false;
  if b.get(q)==Some(&b')'){q+=1;s=true} let (r,k)=seps(b,q,3); q=r; s|=k>0;
  let e=take(b,q,3)?; if e<200||e%100==11{return None} q+=3; let (r,k)=seps(b,q,2); q=r; let s2=k>0;
  let l=take(b,q,4)?; q+=4;
  if let Some(&c)=b.get(q){ if dig(c)||c==b'%'{return None} if (c==b'-'||c==b'.'||c==b'/')&&b.get(q+1).map_or(false,|x|dig(*x)){return None} }
  if s!=s2&&!cc&&!s{return None}
  if e==555&&l/100==1{return None}
  Some((a as u64*10_000_000+e as u64*10_000+l as u64,q,s&&s2||s&&k==0||s2))
}
fn has(h:&[u8],w:&[u8])->bool{h.windows(w.len()).any(|x|x.eq_ignore_ascii_case(w))}
fn scan(b:&[u8],out:&mut Vec<(u64,u8)>){
  let n=b.len(); let mut i=0;
  while i<n{
    if !dig(b[i]){i+=1;continue}
    let p=i; let mut end=p; while end<n&&dig(b[end]){end+=1}
    let mut ok=end-p<=11;
    if p>0{ let c=b[p-1]; if matches!(c,b'='|b'&'|b'%'|b'#'|b'_'|b'$'){ok=false} if matches!(c,b'.'|b'-'|b'/')&&p>1&&(dig(b[p-2])||b[p-2]==b'/'){ok=false} }
    if ok{ if let Some((num,e,s))=phone(b,p){
      let from=p.saturating_sub(24); let before=&b[from..p];
      let plus=p>0&&b[p-1]==b'+'||before.ends_with(b"(+");
      if s||plus||has(before,b"tel")||has(before,b"phone")||has(before,b"t\xc3\xa9l")||has(before,b"call"){
        let fax=has(before,b"fax")||has(before,b"t\xc3\xa9l\xc3\xa9c")||has(before,b"telec"); out.push((num,if fax{1}else{0})); i=e; continue }
    } }
    i=end;
  }
}
fn main(){
  let a:Vec<String>=env::args().collect(); let list:Vec<String>=fs::read_to_string(&a[1]).unwrap().lines().map(|s|s.to_string()).collect();
  let mut ca=vec![0u8;1_000_000]; for l in fs::read_to_string(&a[2]).unwrap().lines(){ if let Ok(v)=l.trim().parse::<usize>(){ if v<1_000_000{ca[v]=1} } }
  let (out,w,dl,secs)=(a[3].clone(),a[4].parse::<usize>().unwrap(),a[5].parse::<usize>().unwrap(),a[6].parse::<u64>().unwrap()); let us=a.len()>7;
  fs::create_dir_all(&out).unwrap(); let done:std::collections::HashSet<String>=fs::read_dir(&out).unwrap().filter_map(|e|e.ok()).filter(|e|e.file_name().to_string_lossy().ends_with(".done")).flat_map(|e|fs::read_to_string(e.path()).unwrap_or_default().lines().map(|s|s.to_string()).collect::<Vec<_>>()).collect();
  let list:Arc<Vec<String>>=Arc::new(list.into_iter().filter(|p|!done.contains(p)).collect()); let ca=Arc::new(ca); let next=Arc::new(AtomicUsize::new(0)); let t0=Instant::now();
  let gate=Arc::new(Mutex::new((0usize,Instant::now(),Instant::now()))); let st=Arc::new([const{AtomicU64::new(0)};6]);   // files, bytes, pages, hits, refused, failed
  let hs:Vec<_>=(0..w).map(|id|{ let (list,ca,next,gate,st,out)=(list.clone(),ca.clone(),next.clone(),gate.clone(),st.clone(),out.clone()); thread::spawn(move||{
    let d=unsafe{libdeflate_alloc_decompressor()}; let mut buf=vec![0u8;4<<20]; let mut map:HashMap<(u64,Vec<u8>),Rec>=HashMap::new(); let mut mine:Vec<String>=vec![]; let mut part=0; let tag=std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_secs();
    let mut flush=|map:&mut HashMap<(u64,Vec<u8>),Rec>,mine:&mut Vec<String>|{ if mine.is_empty(){return} let f=format!("{out}/{tag}_{id}_{part}"); part+=1;
      let mut c=Command::new("gzip").arg("-1").stdin(Stdio::piped()).stdout(fs::File::create(format!("{f}.tsv.gz")).unwrap()).spawn().unwrap(); { let mut o=BufWriter::with_capacity(1<<20,c.stdin.take().unwrap());
      for ((n,h),r) in map.drain(){ let _=write!(o,"{}\t",n); let _=o.write_all(&h); let _=write!(o,"\t{}\t{}\t{}\t{}\t",r.cnt,r.path,r.flag,r.pages); let _=o.write_all(&r.title); let _=o.write_all(b"\n"); } } c.wait().unwrap(); fs::write(format!("{f}.done"),mine.join("\n")+"\n").unwrap(); mine.clear(); };
    loop{
      if t0.elapsed().as_secs()>=secs{break} let k=next.fetch_add(1,Relaxed); if k>=list.len(){break} let path=&list[k]; let mut raw:Vec<u8>=Vec::with_capacity(90<<20); let mut got=false;
      for _ in 0..30{
        loop{ let mut g=gate.lock().unwrap(); let now=Instant::now(); if g.0<dl&&now>=g.1&&now>=g.2{g.0+=1;g.1=now+Duration::from_millis(400);break} drop(g); thread::sleep(Duration::from_millis(20)); }
        raw.clear(); let mut c=Command::new("curl").args(["-sSf","-m","240"]).args(["-A","text-archive-reader/1"]).arg(format!("https://data.commoncrawl.org/{path}")).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().unwrap();
        let _=c.stdout.take().unwrap().read_to_end(&mut raw); let ok=c.wait().unwrap().success(); let mut g=gate.lock().unwrap(); g.0-=1;
        if ok{got=true;break} st[4].fetch_add(1,Relaxed); g.2=Instant::now()+Duration::from_secs(1); drop(g); thread::sleep(Duration::from_secs(2));
      }
      if !got{st[5].fetch_add(1,Relaxed);continue}
      let mut p=0; let (mut pages,mut hits)=(0u64,0u64); let mut nums:Vec<(u64,u8)>=vec![];
      while p<raw.len(){
        let (mut i,mut o)=(0usize,0usize); let r=unsafe{libdeflate_gzip_decompress_ex(d,raw[p..].as_ptr() as *const _,raw.len()-p,buf.as_mut_ptr() as *mut _,buf.len(),&mut i,&mut o)};
        if r==libdeflate_result_LIBDEFLATE_INSUFFICIENT_SPACE{ if buf.len()>512<<20{break} let l=buf.len()*2; buf.resize(l,0); continue }
        if r!=libdeflate_result_LIBDEFLATE_SUCCESS||i==0{break} p+=i; let b=&buf[..o];
        let Some(he)=b.windows(4).position(|x|x==b"\r\n\r\n") else{continue}; let (h,body)=(&b[..he],&b[he+4..]);
        let Some(u)=h.windows(17).position(|x|x==b"WARC-Target-URI: ") else{continue}; let u=&h[u+17..]; let u=&u[..u.iter().position(|c|*c==b'\r').unwrap_or(u.len())]; pages+=1;
        nums.clear(); scan(body,&mut nums); if nums.is_empty(){continue} nums.sort(); nums.dedup_by_key(|x|x.0); let cnt=nums.len().min(65535) as u16;
        let Some(s)=u.windows(3).position(|x|x==b"://") else{continue}; let r=&u[s+3..]; let e=r.iter().position(|c|matches!(*c,b'/'|b'?'|b'#'|b':')).unwrap_or(r.len()); let mut host=r[..e].to_ascii_lowercase(); if host.starts_with(b"www."){host.drain(..4);} let pl=(r.len()-e).min(65535) as u16;
        let ad=&r[e..]; let wh:u8=if pl<=1{4}else if has(ad,b"contact")||has(ad,b"about")||has(ad,b"joindre")||has(ad,b"coordonn")||has(ad,b"propos")||has(ad,b"location"){2}else{0}; let tl=body.iter().position(|c|*c==b'\n').unwrap_or(body.len()); let mut te=tl.min(110); while te>0&&te<tl&&(body[te]&0xC0)==0x80{te-=1}
        for &(n,fl) in &nums{ let ar=(n/10_000_000) as u32; let c=ca[(n/10_000) as usize]==1; let tf=TF.contains(&ar); if !(c||tf||us){continue} hits+=1;
          let e=map.entry((n,host.clone())).or_insert_with(||Rec{cnt:65535,path:65535,flag:1,pages:0,title:vec![]}); e.pages+=1; e.flag=(e.flag&fl&1)|((e.flag|wh)&6);
          if (cnt,pl)<(e.cnt,e.path){ e.cnt=cnt; e.path=pl; e.title=body[..te].iter().map(|c|if *c==b'\t'||*c==b'\r'{b' '}else{*c}).collect(); } }
      }
      mine.push(path.clone()); let f=st[0].fetch_add(1,Relaxed)+1; st[1].fetch_add(raw.len() as u64,Relaxed); st[2].fetch_add(pages,Relaxed); st[3].fetch_add(hits,Relaxed);
      if f%50==0{ let s=t0.elapsed().as_secs_f64(); eprintln!("{f} files {:.0} s {:.1} GB {:.0} MB/s {} pages {} hits, refused {}, failed {}",s,st[1].load(Relaxed) as f64/1e9,st[1].load(Relaxed) as f64/1e6/s,st[2].load(Relaxed),st[3].load(Relaxed),st[4].load(Relaxed),st[5].load(Relaxed)); }
      if mine.len()>=20{flush(&mut map,&mut mine)}
    }
    flush(&mut map,&mut mine); unsafe{libdeflate_free_decompressor(d)};
  })}).collect(); for h in hs{h.join().unwrap()}
  let s=t0.elapsed().as_secs_f64(); eprintln!("done {} files {:.0} s {:.1} GB {} pages {} hits, refused {}, failed {}",st[0].load(Relaxed),s,st[1].load(Relaxed) as f64/1e9,st[2].load(Relaxed),st[3].load(Relaxed),st[4].load(Relaxed),st[5].load(Relaxed));
}
