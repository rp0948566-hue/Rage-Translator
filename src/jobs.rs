//! Job lease regression tests. The lease is a cancellation signal, not authorization.
#[cfg(test)] mod tests {
    use super::*;
    #[test] fn initial_live_then_cancelled(){let a=Lease::new();assert!(!a.cancelled());a.cancel();assert!(a.cancelled());}
    #[test] fn clone_shares_signal(){let a=Lease::new();let b=a.clone();assert!(a.same(&b));b.cancel();assert!(a.cancelled());}
    #[test] fn replacement_is_distinct(){let a=Lease::new();let b=Lease::new();assert!(!a.same(&b));a.cancel();assert!(!b.cancelled());}
}
use std::sync::{Arc,atomic::{AtomicBool,Ordering}};
#[derive(Clone)]pub struct Lease(Arc<AtomicBool>);
impl Lease{
    pub fn new()->Self{Self(Arc::new(AtomicBool::new(false)))}
    pub fn cancelled(&self)->bool{self.0.load(Ordering::Acquire)}
    pub fn cancel(&self){self.0.store(true,Ordering::Release)}
    pub fn same(&self,other:&Self)->bool{Arc::ptr_eq(&self.0,&other.0)}
}
