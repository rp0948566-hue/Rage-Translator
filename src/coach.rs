//! Advisory-only prompt coaching. Suggestions never modify intent, approvals or delivery.
#[derive(Debug,PartialEq,Eq)]
pub struct Suggestion { pub kind: &'static str, pub message: &'static str }
fn has(s:&str, words:&[&str])->bool { words.iter().any(|word|s.contains(word)) }
pub fn advise(source:&str, reference:&str, clarification:&str)->Vec<Suggestion>{
    let text=source.to_lowercase();
    if text.trim().is_empty(){return vec![]}
    let mut v=Vec::new();
    let bug=has(&text,&["broken","crash","jumps","flicker","freez","fails","lag","doesn't work","not working","bug","galat","nahi chal"]);
    let trigger=has(&text,&["when ","after ","before ","if ","while ","on clicking","on tap","jab ","ke baad"]);
    let expected=has(&text,&["should ","expected","instead","want ","must ","allow ","keep ","preserve "]);
    let scope=has(&text,&["only ","do not ","don't ","unchanged","keep ","without ","except ","mat ","sirf ","मत","सिर्फ"]);
    let parallel=has(&text,&["swarm","agents in parallel","parallel agents","multiple agents"]);
    let risky=has(&text,&["delete everything","wipe","erase all","remove all files","delete the project"]);
    let reference_needed=has(&text,&["reference","screenshot","image 2","like the video","attached","second image","as shown"]);
    if risky {v.push(Suggestion{kind:"Reversibility",message:"Separate diagnosis from destructive changes. Confirm exactly what may be removed and preserve a rollback point."});}
    if reference_needed && reference.trim().is_empty(){v.push(Suggestion{kind:"Reference",message:"Attach or select the relevant evidence. Describe the exact part you want to use; do not assume unseen details."});}
    if bug && !trigger {v.push(Suggestion{kind:"Reproduction",message:"What action or condition triggers the problem? Include the smallest reproducible example if available."});}
    if bug && !expected {v.push(Suggestion{kind:"Expected behavior",message:"What should happen instead of the observed problem?"});}
    if parallel {v.push(Suggestion{kind:"Independent work",message:"Divide genuinely independent tasks; assign ownership and merge only after shared checks. Do not grant more permissions or spend automatically."});}
    if !scope && (bug||has(&text,&["build ","fix ","change ","refactor ","redesign "])){v.push(Suggestion{kind:"Scope",message:"Is there any behavior, file or platform that must remain unchanged?"});}
    if bug && !has(&text,&["test","verify","reproduce","benchmark","acceptance"]){v.push(Suggestion{kind:"Verification",message:"Specify a repeatable check that would demonstrate the issue is fixed."});}
    // A blocking clarification is already shown in its own control.
    if !clarification.is_empty(){v.retain(|s|s.kind!="Expected behavior"&&s.kind!="Reproduction"&&s.kind!="Reference");}
    // Learned classifier is a fallback for coaching only. It cannot approve,
    // rewrite, block delivery or supersede any explicit rule.
    if v.is_empty()&&clarification.is_empty(){
        if let Some(label)=crate::coach_model::suggest(source){
            let hint=match label{
                "repro"=>Some(Suggestion{kind:"Reproduction",message:"If this is a failure, describe the action that triggers it and what should happen."}),
                "scope"=>Some(Suggestion{kind:"Scope",message:"Consider stating the boundaries of the requested change."}),
                "reference" if reference.trim().is_empty()=>Some(Suggestion{kind:"Reference",message:"If a reference is needed, supply its relevant details."}),
                "verification"=>Some(Suggestion{kind:"Verification",message:"Consider including a repeatable acceptance check."}),
                "risk"=>Some(Suggestion{kind:"Reversibility",message:"Check authorization and rollback before irreversible changes."}),
                _=>None
            };
            if let Some(h)=hint{v.push(h);}
        }
    }
    v.truncate(3);v
}
#[cfg(test)] mod tests { use super::*;
#[test]fn empty(){assert!(advise("","", "").is_empty());}
#[test]fn scoped_bug(){let v=advise("Fix mobile flicker when image loads. Keep desktop unchanged.","","");assert!(!v.iter().any(|s|s.kind=="Scope"||s.kind=="Reproduction"));assert!(v.iter().any(|s|s.kind=="Verification"));}
#[test]fn risk(){assert_eq!(advise("Delete everything and swarm agents.","","")[0].kind,"Reversibility");}
#[test]fn no_phantom_reference(){assert!(!advise("Use attached screenshot.","Selected data","").iter().any(|s|s.kind=="Reference"));}
}
