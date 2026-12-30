//! Conservative preservation guard. Does not prove semantic equivalence.

fn protected(w: &str)->bool {
    w.chars().any(char::is_numeric) || w.contains(['/', '\\', '_', '`', '"', '“', '”', '=']) || w.starts_with('-') || w.chars().skip(1).any(char::is_uppercase) ||
    matches!(w.to_lowercase().as_str(),"if"|"when"|"after"|"before"|"unless"|"until"|"while"|"otherwise"|"without"|"except"|"only"|"never"|"no"|"not"|"don't"|"unchanged"|"or"|"mat"|"nahi"|"nahin"|"sirf"|"मत"|"नहीं"|"सिर्फ"|"पहले"|"बाद"|"अगर")
}
fn guarded(s:&str)->Vec<Vec<String>>{
    let mut result=Vec::new();let mut part=String::new();let mut chars=s.chars().peekable();
    let mut add=|p:&str| {
        let words:Vec<_>=p.split_whitespace().map(|w|w.trim_matches(|c:char| matches!(c,','|';'|'!'|'?'|'…')).to_owned()).filter(|w|!w.is_empty()).collect();
        if words.iter().any(|w|protected(w)){result.push(words);}
    };
    while let Some(c)=chars.next(){
        if matches!(c,'\n'|';'|'!'|'?'|'।')||(c=='.'&&chars.peek().map_or(true,|n|n.is_whitespace())){add(&part);part.clear();}else{part.push(c);}
    }
    add(&part);result
}
pub fn protected_reasons(canonical:&str,proposed:&str)->Vec<String>{
    if canonical==proposed{return vec![]}
    let mut r=vec![];
    if guarded(canonical)!=guarded(proposed){r.push("Protected clauses differ. Revise the source explicitly instead.".into());}
    if canonical.contains(['`','"','“','”','‘','’','\''])||proposed.contains(['`','"','“','”','‘','’','\'']){r.push("Quoted or code-bearing text changed. Preserve it or edit the source explicitly.".into());}
    if proposed.trim().is_empty(){r.push("Candidate is empty.".into());}
    r
}
pub fn reasons(canonical:&str,proposed:&str)->Vec<String>{
    if canonical==proposed{return vec![]}
    let mut r=protected_reasons(canonical,proposed);
    // A lexical match on selected protected clauses is insufficient: even
    // "enable logs" -> "disable logs" changes intent without a protected word.
    // Until independent semantic validation exists, authorize the deterministic
    // draft only. Meaning-changing user edits must be made in the source.
    if r.is_empty(){r.push("The rewritten draft differs from the verified source. Edit Your words to change the request, then review again.".into());}
    r
}
#[cfg(test)]mod tests{use super::*;
#[test]fn swaps(){for(a,b)in [("Jump 120 ms after leaving. Jump 80 ms before landing.","Jump 120 ms before landing. Jump 80 ms after leaving."),("Keep width 128 and height 64.","Keep height 128 and width 64."),("Do not disable sync. Enable logs.","Disable sync. Do not enable logs."),("Use src/AuthV2.rs.","Use src/authv2.rs."),("Keep v1.10.0.","Keep v1.1.0."),("Use SQLite or Postgres.","Use SQLite and Postgres."),("Do not edit. Do not edit.","Do not edit.")]{assert!(!reasons(a,b).is_empty(),"{a} -> {b}");}}
#[test]fn unprotected_intent(){for(a,b)in [
("Enable logging.","Disable logging."),("Use Redis.","Use Memcached."),("Send email to Alice.","Send email to Bob."),("Build the parser. Then write tests.","Write tests. Then build the parser."),
("Create a report. Include sources.","Create a report."),("Summarize the file.","Summarize the file. Delete it.")
]{assert!(!reasons(a,b).is_empty(),"{a} -> {b}");}}
#[test]fn ordered_clauses(){assert!(!reasons("First use port 80. Then use port 81.","Then use port 81. First use port 80.").is_empty());}
#[test]fn proposals_are_not_approvals(){assert!(protected_reasons("Fix this ugly panel.","Fix this panel.").is_empty());assert!(!reasons("Fix this ugly panel.","Fix this panel.").is_empty());assert!(!protected_reasons("Keep 120 ms.","Keep 200 ms.").is_empty());}
#[test]fn same(){assert!(reasons("Keep 120 ms.","Keep 120 ms.").is_empty());assert!(!reasons("Fix this ugly panel.","Fix this panel.").is_empty());}}
