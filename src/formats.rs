//! Static, local rendering profiles. These are formatting preferences, not trained
//! model-specific optimizers or claims about current provider behavior.
pub struct Profile {pub id:&'static str,pub header:&'static str,pub extra:&'static str}
const CODING:&str="Execution guidance (where applicable): identify the affected files and current behavior before editing; follow existing project conventions. Keep the requested scope and constraints intact. If implementation is requested, make the smallest complete change, run relevant checks where available, and report what passed, failed, or could not be verified. Ask about material ambiguities rather than inventing requirements.";
const CHAT:&str="Response guidance: follow the requested output format and constraints. Distinguish facts, assumptions and missing information; clarify material ambiguity. Verify consequential claims using available evidence when appropriate, and do not claim work or checks you have not performed.";
pub const PROFILES:&[Profile]=&[
    Profile { id: "General",header:"Request",extra:CHAT },
    Profile { id: "Plain",header:"",extra:"" },
    Profile { id: "Cursor",header:"Request for Cursor",extra:CODING },
    Profile { id: "Claude Code",header:"Request for Claude Code",extra:CODING },
    Profile { id: "Codex",header:"Request for Codex",extra:CODING },
    Profile { id: "ChatGPT",header:"Request for ChatGPT",extra:CHAT },
    Profile { id: "Claude",header:"Request for Claude",extra:CHAT },
    Profile { id: "Gemini",header:"Request for Gemini",extra:CHAT },
    Profile { id: "GitHub Copilot",header:"Request for GitHub Copilot",extra:CODING },
    Profile { id: "Windsurf",header:"Request for Windsurf",extra:CODING },
    Profile { id: "Perplexity",header:"Request for Perplexity",extra:"If factual research is requested, use verifiable sources and distinguish unsupported claims." },
];
pub fn get(id:&str)->Option<&'static Profile>{PROFILES.iter().find(|p|p.id==id)}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn unique_and_known(){
        let mut seen=std::collections::HashSet::new();
        for p in PROFILES{assert!(seen.insert(p.id));assert_eq!(get(p.id).unwrap().header,p.header);}
        assert_eq!(get("Plain").unwrap().extra,"");
        assert!(get("unknown").is_none());
    }
}
