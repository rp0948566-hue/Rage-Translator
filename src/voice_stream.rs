//! Session-bound chunked PCM capture and cancellable rolling ASR previews.
//! No preview is a final transcript. The final decode uses the exact sealed
//! recording. Model weights remain resident by default; each preview re-decodes the prefix.
use crate::{jobs::Lease,js,random_hex,transcribe_wav};
use std::{collections::HashMap,sync::{Mutex,OnceLock},time::{Duration,Instant}};
const CAPACITY:usize=4;
const MAX_BYTES:usize=800_000;
const CHUNK_MAX:usize=32_000;
const IDLE:Duration=Duration::from_secs(90);
#[derive(Default)]
struct Capture {
    pcm:Vec<u8>, next:u32, last_preview:usize, previous:String,
    lang:String, reduce:bool, sealed:bool, pending:Option<Lease>,
}
impl Capture {
    fn append(&mut self,packet:&[u8])->Result<(),&'static str>{
        if self.sealed||packet.len()<6||packet.len()>CHUNK_MAX+4||(packet.len()-4)%2!=0{return Err("Invalid audio chunk")}
        let seq=u32::from_le_bytes(packet[..4].try_into().unwrap());
        if seq!=self.next{return Err("Audio sequence discontinuity; recording discarded")}
        if self.pcm.len()+packet.len()-4>MAX_BYTES{return Err("Audio duration limit exceeded")}
        self.pcm.extend_from_slice(&packet[4..]);self.next+=1;Ok(())
    }
    fn seal(&mut self,b:&[u8])->Result<(),&'static str>{
        if b.len()!=8{return Err("Invalid audio end")}
        let packets=u32::from_le_bytes(b[..4].try_into().unwrap());
        let samples=u32::from_le_bytes(b[4..].try_into().unwrap()) as usize;
        if packets!=self.next||samples!=self.pcm.len()/2||self.pcm.is_empty(){return Err("Audio end does not match capture; recording discarded")}
        self.sealed=true;Ok(())
    }
}
impl Drop for Capture{fn drop(&mut self){if let Some(l)=&self.pending{l.cancel()}}}
struct Entry {capture:Capture,touched:Instant}
static STORE:OnceLock<Mutex<HashMap<String,Entry>>>=OnceLock::new();
fn store()->&'static Mutex<HashMap<String,Entry>>{STORE.get_or_init(||Mutex::new(HashMap::new()))}
fn wav(pcm:&[u8])->Vec<u8>{
    let n=pcm.len() as u32;let mut b=Vec::with_capacity(44+pcm.len());b.extend(b"RIFF");b.extend((36+n).to_le_bytes());b.extend(b"WAVEfmt ");b.extend(16u32.to_le_bytes());b.extend(1u16.to_le_bytes());b.extend(1u16.to_le_bytes());b.extend(16000u32.to_le_bytes());b.extend(32000u32.to_le_bytes());b.extend(2u16.to_le_bytes());b.extend(16u16.to_le_bytes());b.extend(b"data");b.extend(n.to_le_bytes());b.extend(pcm);b
}
fn common_prefix(a:&str,b:&str)->String{a.split_whitespace().zip(b.split_whitespace()).take_while(|(x,y)|x==y).map(|(x,_)|x).collect::<Vec<_>>().join(" ")}
pub fn route(path:&str,b:&[u8])->Result<String,&'static str>{
    let p=path.strip_prefix("/voice-stream/").ok_or("Unknown audio route")?;
    let mut map=store().lock().map_err(|_|"Audio store unavailable")?;
    map.retain(|_,e|e.touched.elapsed()<IDLE);
    if p=="start"{
        let profile=std::str::from_utf8(b).map_err(|_|"Invalid profile")?;
        let(lang,reduce)=match profile.strip_suffix("/denoise"){Some(v)=>(v,true),None=>(profile,false)};
        if !["en","hi","auto"].contains(&lang){return Err("Invalid profile")}
        if crate::config::asr_model().is_none(){return Err("Verified speech model unavailable")}
        if map.len()>=CAPACITY{return Err("Too many active audio captures")}
        let id=random_hex().map_err(|_|"Entropy unavailable")?;
        if map.contains_key(&id){return Err("Capture ID collision; retry")}
        let mut capture=Capture::default();capture.lang=lang.into();capture.reduce=reduce;
        map.insert(id.clone(),Entry{capture,touched:Instant::now()});
        return Ok(js(&id));
    }
    let (action,id)=p.split_once('/').ok_or("Missing audio capture ID")?;
    if id.len()!=48||!id.bytes().all(|x|x.is_ascii_hexdigit()){return Err("Invalid audio capture ID")}
    if action=="cancel"{
        if !b.is_empty(){return Err("Invalid cancellation")}
        map.remove(id);return Ok("true".into());
    }
    let entry=map.get_mut(id).ok_or("Audio capture expired or cancelled")?;
    entry.touched=Instant::now();
    let c=&mut entry.capture;
    if action=="chunk"{
        if let Err(e)=c.append(b){map.remove(id);return Err(e)}
        return Ok(format!("{{\"next\":{},\"samples\":{}}}",c.next,c.pcm.len()/2));
    }
    if action!="preview"&&action!="finish"{return Err("Unknown audio operation")}
    if c.pending.is_some(){
        // Finish supersedes a provisional preview, never another final decode.
        if action=="finish"&&!c.sealed{if let Some(l)=c.pending.take(){l.cancel();}}
        else{return Err("Audio inference already pending")}
    }
    let previous_preview=c.last_preview;
    if action=="preview"{
        if !b.is_empty()||c.sealed||c.pcm.len()<80_000||c.pcm.len().saturating_sub(c.last_preview)<80_000{return Err("Not enough new audio for preview")}
        c.last_preview=c.pcm.len();
    }else if let Err(e)=c.seal(b){map.remove(id);return Err(e)}
    let lease=Lease::new();c.pending=Some(lease.clone());
    let audio=wav(&c.pcm);let lang=c.lang.clone();let reduce=c.reduce;let samples=c.pcm.len()/2;
    drop(map);
    let result=transcribe_wav(&lang,reduce,&audio,Some(&lease));
    let mut map=store().lock().map_err(|_|"Audio store unavailable")?;
    let e=map.get_mut(id).ok_or("Audio capture cancelled")?;
    let c=&mut e.capture;
    // A cancelled old preview must not revoke the newer sealed recording.
    if !c.pending.as_ref().is_some_and(|l|l.same(&lease)){return Err("Stale audio inference")}
    if e.touched.elapsed()>=IDLE||lease.cancelled(){map.remove(id);return Err("Audio capture expired or cancelled")}
    c.pending=None;e.touched=Instant::now();
    if result==Err(crate::VOICE_BUSY){
        // No decode occurred. Preserve exact sealed audio for bounded retry.
        if action=="preview"{c.last_preview=previous_preview;}
        return Err(crate::VOICE_BUSY)
    }
    if action=="finish"{map.remove(id);return result.map(|s|js(&s));}
    let text=result?;
    let stable=common_prefix(&c.previous,&text);
    c.previous=text.clone();
    Ok(format!("{{\"stable\":{},\"draft\":{},\"samples\":{samples}}}",js(&stable),js(&text)))
}
#[cfg(test)]
mod tests{
 use super::*;
 fn packet(seq:u32,n:usize)->Vec<u8>{let mut b=seq.to_le_bytes().to_vec();b.resize(4+2*n,0);b}
 fn end(seq:u32,n:u32)->Vec<u8>{let mut b=seq.to_le_bytes().to_vec();b.extend(n.to_le_bytes());b}
 #[test]fn sequence_and_length(){let mut c=Capture::default();assert!(c.append(&packet(0,1024)).is_ok());assert!(c.append(&packet(0,1024)).is_err());assert!(c.append(&packet(2,1024)).is_err());assert!(c.append(&packet(1,1024)).is_ok());assert!(c.seal(&end(2,2048)).is_ok());assert!(c.seal(&end(2,2048)).is_ok());assert!(c.seal(&end(2,2047)).is_err());assert!(c.append(&packet(2,1)).is_err());assert!(crate::audio::valid_wav(&wav(&c.pcm)));}
 #[test]fn missing_tail(){let mut c=Capture::default();c.append(&packet(0,16)).unwrap();assert!(c.seal(&end(2,32)).is_err());assert!(c.seal(&end(1,17)).is_err());}
 #[test]fn limit(){let mut c=Capture::default();for i in 0..25{c.append(&packet(i,16000)).unwrap();}assert!(c.append(&packet(25,1)).is_err());}
 #[test]fn unstable_hypothesis(){assert_eq!(common_prefix("Keep sync enabled","Keep sync disabled"),"Keep sync");assert_eq!(common_prefix("Delete logs","Keep logs"),"");assert_eq!(common_prefix("","Hello"),"");}
 #[test]fn cancellation_lease(){let l=Lease::new();let mut c=Capture::default();c.pending=Some(l.clone());drop(c);assert!(l.cancelled());}
}
