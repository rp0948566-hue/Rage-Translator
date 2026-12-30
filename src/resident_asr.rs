//! Framed private pipe protocol to a pinned local Whisper worker.
//! One worker at a time, bounded response and request, fresh decoder state per
//! invocation; on cancellation/failure kill and reap rather than reuse the pipe.
#[cfg(target_os="linux")]
mod linux {
    use std::{io::{Read,Write},process::{Child,ChildStdin,ChildStdout,Command,Stdio},sync::{Mutex,mpsc},thread,time::{Duration,Instant}};
    use crate::jobs::Lease;
    struct Worker{child:Child,stdin:Option<ChildStdin>,stdout:Option<ChildStdout>}
    impl Drop for Worker{fn drop(&mut self){let _=self.child.kill();let _=self.child.wait();}}
    static WORKER:Mutex<Option<Worker>>=Mutex::new(None);
    fn read_frame(o:&mut ChildStdout)->Result<String,&'static str>{
        let mut h=[0u8;5];o.read_exact(&mut h).map_err(|_|"Speech worker disconnected")?;
        let n=u32::from_le_bytes(h[1..].try_into().unwrap()) as usize;
        if n>65535||h[0]>2{return Err("Invalid speech worker frame")}
        let mut b=vec![0;n];o.read_exact(&mut b).map_err(|_|"Incomplete speech worker frame")?;
        if h[0]==2&&n==0{return Ok(String::new())}
        if h[0]!=0{return Err("Speech inference failed")}
        String::from_utf8(b).map_err(|_|"Invalid speech worker text")
    }
    impl Worker{
        fn start(model:&str,lease:Option<&Lease>)->Result<Self,&'static str>{
            let mut child=Command::new("./bin/rage-asr").arg(model).arg("models/ggml-silero-v5.1.2.bin").stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().map_err(|_|"Resident speech engine unavailable")?;
            let stdin=child.stdin.take();let stdout=child.stdout.take();let mut w=Self{child,stdin,stdout};
            if w.exchange(None,lease)?!="RTASR2"{return Err("Invalid speech worker handshake")}
            Ok(w)
        }
        fn exchange(&mut self,packet:Option<Vec<u8>>,lease:Option<&Lease>)->Result<String,&'static str>{
            let mut i=self.stdin.take().ok_or("Speech worker input unavailable")?;
            let mut o=self.stdout.take().ok_or("Speech worker output unavailable")?;
            let (tx,rx)=mpsc::sync_channel(1);
            let handle=thread::spawn(move||{
                let result=(||{
                    if let Some(p)=packet{i.write_all(&p).map_err(|_|"Speech worker write failed")?;i.flush().map_err(|_|"Speech worker flush failed")?;}
                    read_frame(&mut o)
                })();
                let _=tx.send((i,o,result));
            });
            let start=Instant::now();
            loop{
                if lease.is_some_and(Lease::cancelled)||start.elapsed()>Duration::from_secs(24){
                    let _=self.child.kill();let _=self.child.wait();let _=handle.join();
                    return Err("Speech inference cancelled or timed out");
                }
                match rx.recv_timeout(Duration::from_millis(10)){
                    Ok((i,o,result))=>{
                        let _=handle.join(); self.stdin=Some(i);self.stdout=Some(o);
                        return result;
                    }
                    Err(mpsc::RecvTimeoutError::Timeout)=>continue,
                    Err(mpsc::RecvTimeoutError::Disconnected)=>{let _=handle.join();return Err("Speech worker exchange failed")}
                }
            }
        }
    }
    pub fn infer(model:&str,lang:&str,wav:&[u8],lease:Option<&Lease>)->Result<String,&'static str>{
        if lease.is_some_and(Lease::cancelled){return Err("Cancelled stale inference")}
        if !crate::audio::valid_wav(wav){return Err("Invalid audio")}
        let mut slot=WORKER.lock().map_err(|_|"Speech worker unavailable")?;
        if !crate::config::asr_resident_ready(){slot.take();return Err("Resident speech worker missing or modified")}
        if slot.is_none(){*slot=Some(Worker::start(model,lease)?)}
        let id=match lang{"en"=>0,"hi"=>1,"auto"=>2,_=>return Err("Invalid language")};
        let pcm=&wav[44..];let mut frame=Vec::with_capacity(5+pcm.len());frame.push(id);frame.extend((pcm.len() as u32).to_le_bytes());frame.extend(pcm);
        let result=slot.as_mut().unwrap().exchange(Some(frame),lease);
        if result.is_err()||lease.is_some_and(Lease::cancelled){slot.take();return Err("Speech inference failed or cancelled; worker reset")}
        result.map(|s|s.trim().to_owned())
    }
}
#[cfg(target_os="linux")]
pub use linux::infer;
#[cfg(not(target_os="linux"))]
pub fn infer(_: &str,_:&str,_:&[u8],_:Option<&crate::jobs::Lease>)->Result<String,&'static str>{Err("Resident speech unavailable on this platform")}
