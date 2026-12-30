//! Trained, original synthetic advisory classifier. It can abstain and has no
//! authority over clarification, trust boundaries, approval or prompt text.
mod weights { include!("coach_weights.rs"); }
const LABELS:[&str;6]=["none","repro","scope","reference","verification","risk"];
const THRESHOLD:i32=weights::THRESHOLD;
fn hash(s:&str)->usize{
    let mut h=2166136261u32;
    for b in s.bytes(){h=(h^u32::from(b)).wrapping_mul(16777619);}
    h as usize%weights::DIM
}
fn stem(w:&str)->&str{
    for suffix in ["ing","ed","es","s"]{
        if let Some(root)=w.strip_suffix(suffix){if root.len()>=4{return root}}
    }
    w
}
fn predict(text:&str)->(&'static str,i32){
    let lower=text.to_ascii_lowercase();
    let words:Vec<_>=lower.split(|c:char|!c.is_ascii_alphanumeric()).filter(|w|!w.is_empty()).collect();
    let mut scores=weights::BIAS;
    let mut add=|f:usize|for (i,s) in scores.iter_mut().enumerate(){*s+=i32::from(weights::WEIGHTS[i][f]);};
    for w in &words{add(hash(&format!("w:{w}")));}
    for pair in words.windows(2){add(hash(&format!("b:{} {}",pair[0],pair[1])));}
    let roots:Vec<_>=words.iter().map(|w|stem(w)).collect();
    for w in &roots{add(hash(&format!("s:{w}")));}
    let groups:Vec<_>=weights::GROUPS.iter().filter(|(_,group)|roots.iter().any(|w|group.contains(w))).map(|(name,_)|*name).collect();
    for (i,g) in groups.iter().enumerate(){
        add(hash(&format!("g:{g}")));
        for b in &groups[i+1..]{add(hash(&format!("p:{g} {b}")));}
    }
    let mut order=[0,1,2,3,4,5];
    order.sort_by_key(|&i|std::cmp::Reverse(scores[i]));
    (LABELS[order[0]],scores[order[0]]-scores[order[1]])
}
pub fn suggest(text:&str)->Option<&'static str>{
    if !text.is_ascii()||text.len()>8192{return None}
    let (label,margin)=predict(text);
    if margin>=THRESHOLD&&label!="none"{Some(label)}else{None}
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn frozen_python_rust_parity(){
        let cases=include_str!("../trainer/qualification/coach_model_vectors.tsv");
        let mut n=0;
        for row in cases.lines(){
            let mut v=row.split('\t');
            let text=v.next().unwrap();let label=v.next().unwrap();let margin=v.next().unwrap().parse::<i32>().unwrap();
            assert_eq!(predict(text),(label,margin),"{text}");n+=1;
        }
        assert_eq!(n,168);
    }
    #[test]fn short_abstains(){assert_eq!(suggest(""),None);assert_eq!(suggest("hello"),None);}
}
