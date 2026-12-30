//! Native platform services. Windows uses the OS CSPRNG; no shell or clock fallback.
use std::io;
use std::process::Command;

#[cfg(unix)]
pub fn random(bytes: &mut [u8]) -> io::Result<()> {
    use std::io::Read;
    std::fs::File::open("/dev/urandom")?.read_exact(bytes)
}

#[cfg(windows)]
#[allow(unsafe_code)]
pub fn random(bytes: &mut [u8]) -> io::Result<()> {
    #[link(name="bcrypt")]
    extern "system" {
        fn BCryptGenRandom(algorithm: *mut std::ffi::c_void, buffer: *mut u8, length: u32, flags: u32) -> i32;
    }
    let size = u32::try_from(bytes.len()).map_err(|_| io::Error::new(io::ErrorKind::InvalidInput, "Entropy request too large"))?;
    // SAFETY: null algorithm handle selects the system preferred RNG (flag 2).
    // The mutable slice supplies a valid writable allocation of exactly size bytes.
    let status = unsafe { BCryptGenRandom(std::ptr::null_mut(), bytes.as_mut_ptr(), size, 2) };
    if status < 0 { return Err(io::Error::new(io::ErrorKind::Other, "Windows CSPRNG unavailable")); }
    Ok(())
}

#[cfg(not(any(unix,windows)))]
pub fn random(_: &mut [u8]) -> io::Result<()> {
    Err(io::Error::new(io::ErrorKind::Unsupported,"No platform CSPRNG"))
}

pub fn open_browser(url: &str) -> io::Result<()> {
    #[cfg(target_os="linux")]
    { Command::new("xdg-open").arg(url).spawn()?; }
    #[cfg(target_os="macos")]
    { Command::new("open").arg(url).spawn()?; }
    #[cfg(windows)]
    {
        let root = std::env::var_os("SystemRoot").ok_or_else(||io::Error::new(io::ErrorKind::NotFound,"Windows system root missing"))?;
        Command::new(std::path::PathBuf::from(root).join("explorer.exe")).arg(url).spawn()?;
    }
    #[cfg(not(any(target_os="linux",target_os="macos",windows)))]
    { let _=url; return Err(io::Error::new(io::ErrorKind::Unsupported,"Open the local URL manually")); }
    Ok(())
}

#[cfg(test)]
mod tests {
    #[test]
    fn independent_os_entropy(){
        let mut a=[0;24];let mut b=[0;24];
        super::random(&mut a).unwrap();super::random(&mut b).unwrap();
        assert_ne!(a,[0;24]);assert_ne!(a,b);
    }
}
