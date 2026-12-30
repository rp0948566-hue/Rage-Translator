//! Standalone finite reference reducer. Compile with rustc --test, no dependency download.
//! Effects are counters only. This model never captures, inserts or sends user content.
#![forbid(unsafe_code)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
enum Phase {
    #[default]
    Open,
    Sealed,
    Checked,
    Approved,
    Cancelled,
    Written,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
struct Session {
    rev: u8,
    phase: Phase,
    lost_focus: bool,
    gap: bool,
}

impl Session {
    fn step(&mut self, event: &str) {
        use Phase::*;
        if matches!(self.phase, Cancelled | Written) { return }
        match event {
            "cancel" => self.phase = Cancelled,
            "edit" if self.rev < 2 => {
                self.rev += 1;
                self.phase = Open;
            }
            "edit" => {} // finite domain bound for these vectors only
            "stop" => if self.phase == Open { self.phase = Sealed },
            "blur" => self.lost_focus = true,
            "gap" => {
                self.gap = true;
                if self.phase != Open { self.phase = Sealed }
            }
            "pass0" | "pass1" | "pass2" => {
                let returned_rev = event.as_bytes()[4] - b'0';
                if !self.gap && self.phase == Sealed && returned_rev == self.rev {
                    self.phase = Checked;
                }
            }
            "approve" => if self.phase == Checked && !self.lost_focus {
                self.phase = Approved;
            },
            "insert" => if self.phase == Approved && !self.lost_focus && !self.gap {
                self.phase = Written;
            },
            _ => panic!("unknown fixture event: {event}"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn run(events: &str) -> Session {
        let mut s = Session::default();
        for ev in events.split(',') { s.step(ev); }
        s
    }

    #[test]
    fn all_reference_transitions() {
        let mut count=0;
        for row in include_str!("vectors.tsv").lines().skip(1) {
            let (events, expected)=row.split_once('\t').unwrap();
            let s=run(events);
            let got=format!("{},{:?},{},{}",s.rev,s.phase,s.lost_focus,s.gap);
            assert_eq!(got,expected,"{events}");
            count+=1;
        }
        assert_eq!(count,630);
    }

    #[test]
    fn new_revision_loses_authority() {
        let s=run("stop,pass0,approve,edit,stop,pass0,insert");
        assert_eq!((s.rev,s.phase),(1,Phase::Sealed));
    }

    #[test]
    fn no_delivery_after_cancel_or_blur() {
        assert_eq!(run("stop,pass0,approve,cancel,insert").phase,Phase::Cancelled);
        assert_ne!(run("stop,pass0,approve,blur,insert").phase,Phase::Written);
    }

    #[test]
    fn a_gap_blocks_later_passes() {
        assert_eq!(run("stop,pass0,approve,gap,pass0,approve,insert").phase,Phase::Sealed);
    }

    #[test]
    fn success_is_reachable_and_terminal() {
        let ok=run("edit,stop,pass1,approve,insert");
        assert_eq!(ok.phase,Phase::Written);
        assert_eq!(run("edit,stop,pass1,approve,insert,insert,cancel,edit"),ok);
    }
}
