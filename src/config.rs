//! Pinned local model integrity for this Ubuntu preview. Reject symlinks and
//! changes to ordinary file metadata after startup; local privileged mutation
//! and TOCTOU attacks are outside the trusted laptop boundary.
use std::{fs, path::{Path,PathBuf}, process::{Command,Stdio}, sync::OnceLock,time::SystemTime};
const AI_DIGEST:&str="6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e";
const AI_HELPER_DIGEST:&str="061f22592aec7cb709044e65609155b2e00722863d4d8da9fccc06d4b3c23583";
const ASR_HELPER_DIGEST:&str="724fe49eb89fbdfdaf323e54dfab268ce4d02cfe7e386ed175f5e1d62ab58cd0";
const ASR_DIGEST:&str="be07e048e1e599ad46341c8d2a135645097a538221678b7acdd1b1919c6e1b21";
#[derive(PartialEq,Eq)]
struct Fingerprint {len:u64,modified:SystemTime,#[cfg(unix)] dev:u64,#[cfg(unix)] ino:u64,#[cfg(unix)] ctime:i64,#[cfg(unix)] ctime_nsec:i64,#[cfg(unix)] mode:u32}
fn fingerprint(path:&Path)->Option<Fingerprint>{
    let m=fs::symlink_metadata(path).ok()?;
    if !m.file_type().is_file(){return None}
    #[cfg(unix)] use std::os::unix::fs::MetadataExt;
    Some(Fingerprint{len:m.len(),modified:m.modified().ok()?,#[cfg(unix)]dev:m.dev(),#[cfg(unix)]ino:m.ino(),#[cfg(unix)]ctime:m.ctime(),#[cfg(unix)]ctime_nsec:m.ctime_nsec(),#[cfg(unix)]mode:m.mode()})
}
struct Model {path:PathBuf,fingerprint:Fingerprint}
impl Model{
    fn verify(path:&str,digest:&str)->Option<Self>{
        let p=PathBuf::from(path);let before=fingerprint(&p)?;
        let output=Command::new("/usr/bin/sha256sum").arg("--").arg(&p).stdin(Stdio::null()).stderr(Stdio::null()).output().ok()?;
        if !output.status.success()||std::str::from_utf8(&output.stdout).ok()?.split_whitespace().next()!=Some(digest){return None}
        if fingerprint(&p)?!=before{return None}
        Some(Self{path:p,fingerprint:before})
    }
    fn unchanged(&self)->bool{fingerprint(&self.path).as_ref()==Some(&self.fingerprint)}
}
static AI:OnceLock<Option<Model>>=OnceLock::new();
const BASE_DIGEST:&str="60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe";
const SMALL_DIGEST:&str="ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb";
const ASR_PROFILES:&[(&str,&str,&str)]=&[
    ("base","models/ggml-base.bin",BASE_DIGEST),
    ("tiny","models/ggml-tiny.bin",ASR_DIGEST),
    ("small-q5_1","models/ggml-small-q5_1.bin",SMALL_DIGEST),
];
static ASR:OnceLock<Option<Model>>=OnceLock::new();
static AI_HELPER:OnceLock<Option<Model>>=OnceLock::new();
static ASR_HELPER:OnceLock<Option<Model>>=OnceLock::new();
#[cfg(target_os="linux")]
static RESIDENT_ASR:OnceLock<Option<Model>>=OnceLock::new();
#[cfg(target_os="linux")]
static VAD:OnceLock<Option<Model>>=OnceLock::new();
#[cfg(target_os="linux")]
static ASR_BACKEND:OnceLock<String>=OnceLock::new();
#[cfg(target_os="linux")]
pub fn use_resident_asr()->bool{ASR_BACKEND.get_or_init(||std::env::var("RAGE_ASR_BACKEND").unwrap_or_else(|_|"resident".into()))=="resident"}
#[cfg(not(target_os="linux"))]
pub fn use_resident_asr()->bool{false}
#[cfg(target_os="linux")]
pub fn asr_resident_ready()->bool{
    RESIDENT_ASR.get_or_init(||Model::verify("bin/rage-asr","13a26c655c915dde080c3ce9685901840b33eaae5b33332d1ac9822cd9b5dc61")).as_ref().is_some_and(Model::unchanged)
    && VAD.get_or_init(||Model::verify("models/ggml-silero-v5.1.2.bin","29940d98d42b91fbd05ce489f3ecf7c72f0a42f027e4875919a28fb4c04ea2cf")).as_ref().is_some_and(Model::unchanged)
}
#[cfg(target_os="linux")]
pub fn ai_ready()->bool{AI_HELPER.get_or_init(||Model::verify("bin/llama-cli",AI_HELPER_DIGEST)).as_ref().is_some_and(Model::unchanged) && AI.get_or_init(||Model::verify("models/qwen.gguf",AI_DIGEST)).as_ref().is_some_and(Model::unchanged)}
#[cfg(target_os="linux")]
pub fn asr_model()->Option<&'static str>{
    let backend=ASR_BACKEND.get_or_init(||std::env::var("RAGE_ASR_BACKEND").unwrap_or_else(|_|"resident".into()));
    if backend=="resident"{if !asr_resident_ready(){return None}}
    else if backend=="cli"{if !ASR_HELPER.get_or_init(||Model::verify("bin/whisper-cli",ASR_HELPER_DIGEST)).as_ref().is_some_and(Model::unchanged){return None}}
    else{return None}
    let m=ASR.get_or_init(||{
        let selected=std::env::var("RAGE_ASR_MODEL").unwrap_or_else(|_|"auto".into());
        ASR_PROFILES.iter().filter(|(id,_,_)|selected=="auto"||selected==*id)
          .find_map(|(_,p,d)|Model::verify(p,d))
    }).as_ref()?;
    if !m.unchanged(){return None}
    m.path.to_str()
}
#[cfg(target_os="linux")]
pub fn asr_ready()->bool{asr_model().is_some()}
#[cfg(not(target_os="linux"))]
pub fn ai_ready()->bool{false}
#[cfg(not(target_os="linux"))]
pub fn asr_model()->Option<&'static str>{None}
#[cfg(not(target_os="linux"))]
pub fn asr_ready()->bool{false}
pub fn warm_check(){let _=(ai_ready(),asr_ready());}
#[cfg(all(test,target_os="linux"))]mod tests{use super::*;
#[test]fn helper_pins(){assert!(Model::verify("bin/llama-cli",AI_HELPER_DIGEST).is_some());assert!(Model::verify("bin/whisper-cli",ASR_HELPER_DIGEST).is_some());assert!(Model::verify("bin/llama-cli",ASR_HELPER_DIGEST).is_none());}
#[test]fn bundled_asr_pinned(){assert!(Model::verify("models/ggml-tiny.bin",ASR_DIGEST).is_some());assert!(Model::verify("models/ggml-tiny.bin",AI_DIGEST).is_none());}
}

#[cfg(target_os="linux")]
static BLOOD_GUARD:OnceLock<Option<Model>>=OnceLock::new();
#[cfg(target_os="linux")]
pub fn blood_guard_ready()->bool {
    BLOOD_GUARD.get_or_init(||Model::verify("bin/rage-blood-guard","177ec1e624a50dbd686c9a0fdca12c24b7c6cdcfc115b2fe7edabe6f29f0a548")).as_ref().is_some_and(Model::unchanged)
}
