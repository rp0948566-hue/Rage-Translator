//! Linux dual-engine authorization. A pinned Blood executable independently
//! checks revision state before any approved prompt is returned for copying.
//! No user prompt data or approval secrets cross the process boundary.
#[cfg(target_os="linux")]
pub fn authorize(current:u64,checked:u64,approved:u64,sealed:bool,ticket:bool,pending:bool,expired:bool,lease:&crate::jobs::Lease)->Result<(),&'static str>{
    use std::{process::{Command,Stdio},time::{Instant,Duration},thread};
    if lease.cancelled(){return Err("Cancelled independent authorization")}
    if !crate::config::blood_guard_ready(){return Err("Independent authorization engine missing or modified; copy blocked")}
    let flags=[sealed,ticket,pending,expired].map(|b|if b{"1"}else{"0"});
    let mut c=Command::new("./bin/rage-blood-guard")
        .args([current.to_string(),checked.to_string(),approved.to_string()])
        .args(flags).stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null()).spawn()
        .map_err(|_|"Independent authorization engine unavailable; copy blocked")?;
    let start=Instant::now();
    loop{
        if lease.cancelled(){let _=c.kill();let _=c.wait();return Err("Cancelled independent authorization")}
        match c.try_wait(){
            Ok(Some(status))=>return if status.success(){Ok(())}else{Err("Independent authorization denied; copy blocked")},
            Ok(None) if start.elapsed()<Duration::from_secs(2)=>thread::sleep(Duration::from_millis(1)),
            _=>{let _=c.kill();let _=c.wait();return Err("Independent authorization timed out; copy blocked")}
        }
    }
}
// Windows is still a development preview; this is not a Blood runtime claim.
#[cfg(not(target_os="linux"))]
pub fn authorize(_:u64,_:u64,_:u64,_:bool,_:bool,_:bool,_:bool,_:&crate::jobs::Lease)->Result<(),&'static str>{Ok(())}
