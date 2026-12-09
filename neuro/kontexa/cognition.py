"""Deterministic lexical, rhythmic and editorial signals for Kontexa.

Signals describe textual evidence; they do not establish authorial intent.
Interpretations and branch selection require explicit editorial approval.
"""
from __future__ import annotations
from collections import Counter, defaultdict
import hashlib
import json
import re
from typing import Any

_WORD = re.compile(r"[^\W_][\w’'-]*", re.UNICODE)
_HEADING = re.compile(r"(?m)^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
_VOWELS = re.compile(r"[aeiouyаеёиоуыэюяіїєӕøåäöü]+", re.I)
_STOP = set("a an the and or but if than so as at by for from in into of on to up with is are was were be been this that these those it its they them we you he she и а но если то как при для от до из в на над под по за к с у о не ни что чтобы это этот эта эти он она оно они его её мы вы я а чи або якщо як при для від до із на під по за з у про це цей ця ці він вона вони його її ми ви я".split())
_MAX_DECISIONS = 100


def _mask(text: str) -> str:
    """Mask non-prose syntax while preserving exact newline positions."""
    def blank(value: str) -> str:
        return "".join(char if char in "\r\n" else " " for char in value)

    lines = text.splitlines(keepends=True)
    output: list[str] = []
    in_fence = False
    fence_char = ""
    fence_size = 0
    for line in lines:
        if not in_fence:
            opening = re.match(r"^ {0,3}(\x60{3,}|~{3,})", line)
            if opening:
                marker = opening.group(1)
                in_fence = True
                fence_char = marker[0]
                fence_size = len(marker)
                output.append(blank(line))
                continue
        else:
            closing = re.match(r"^ {0,3}(\x60+|~+)[ \t]*(?:\r?\n)?$", line)
            output.append(blank(line))
            if closing and closing.group(1)[0] == fence_char and len(closing.group(1)) >= fence_size:
                in_fence = False
                fence_char = ""
                fence_size = 0
            continue
        output.append(line)
    text = "".join(output)

    def replace(pattern: str) -> None:
        nonlocal text
        text = re.sub(pattern, lambda match: blank(match.group(0)), text)

    for pattern in (
        r"(?s)<!--.*?(?:-->|$)",
        r"(?m)^(?: {4}|\t).*$",
        r"\x60+[^\x60\n]*\x60+",
        r"https?://[^\s)>]+|mailto:[^\s)>]+",
        r"<[^>]+>",
        r"\]\([^)]*\)",
        r"(?m)^ {0,3}#{1,6}[ \t]*",
        r"(?m)^\s*(?:[-+*]|\d+[.)])\s+",
        r"[*_~]{1,3}",
    ):
        replace(pattern)
    return text

def _sections(text: str) -> list[dict[str, Any]]:
    matches = list(_HEADING.finditer(text))
    result = []
    if matches:
        if matches[0].start() and text[:matches[0].start()].strip():
            result.append({"id":"section:opening","label":"Opening","start":0,"end":matches[0].start(),"text":text[:matches[0].start()]})
        for i, match in enumerate(matches):
            end = matches[i+1].start() if i+1 < len(matches) else len(text)
            result.append({"id":f"section:{i+1}","label":match.group(2).strip(),"start":match.start(),"end":end,"text":text[match.start():end]})
    else:
        parts = re.split(r"\n[ \t]*\n+", text)
        cursor = 0
        for i, part in enumerate(parts):
            if not part:
                continue
            start = text.find(part, cursor)
            if start < 0: start = cursor
            end = start + len(part)
            result.append({"id":f"section:{i+1}","label":f"Block {i+1}","start":start,"end":end,"text":part})
            cursor = end
        if len(result) < 2 and len(text) > 1:
            cut = text.find(" ", len(text)//2)
            if cut > 0:
                result = [{"id":"section:1","label":"Opening half","start":0,"end":cut,"text":text[:cut]},
                          {"id":"section:2","label":"Closing half","start":cut,"end":len(text),"text":text[cut:]}]
    if len(result) > 160:
        result = result[:159] + [{"id":"section:tail","label":"Remaining sections","start":result[159]["start"],"end":len(text),"text":text[result[159]["start"]:]}]
    return result


def _timeline(sections: list[dict[str, Any]]) -> dict[str, Any]:
    found = defaultdict(list)
    counts = defaultdict(Counter)
    for section in sections:
        visible = _mask(section["text"])
        words = [(m.group(0).casefold(), m.start(), m.end()) for m in _WORD.finditer(visible)]
        for size in (3, 2):
            for i in range(max(0, len(words)-size+1)):
                row = words[i:i+size]
                if any(w in _STOP for w,_,_ in row): continue
                phrase = " ".join(word for word, _, _ in row)
                if len(phrase) < 5: continue
                counts[phrase][section["id"]] += 1
                a,b = row[0][1],row[-1][2]
                found[phrase].append({"section_id":section["id"],"section":section["label"],
                    "position":section["start"]+a,"excerpt":visible[max(0,a-48):min(len(visible),b+64)].strip()[:150]})
    motifs=[]
    order={s["id"]:s["start"] for s in sections}
    for phrase, events in found.items():
        by=counts[phrase]
        if len(by)<2 or len(events)<2: continue
        seq=[n for sid,n in sorted(by.items(),key=lambda x:order.get(x[0],0))]
        mid=max(1,len(seq)//2); early=sum(seq[:mid]); late=sum(seq[mid:])
        trajectory="intensifying" if len(by)>=3 and late>early*1.35 else "fading" if len(by)>=3 and early>late*1.35 else "recurring" if len(by)>=3 else "reappearing"
        motifs.append({"id":"motif:"+hashlib.sha256(phrase.encode()).hexdigest()[:12],"motif":phrase,
            "occurrences":len(events),"section_count":len(by),"section_ids":[s["id"] for s in sections if s["id"] in by],
            "trajectory":trajectory,"events":sorted(events,key=lambda e:e["position"])[:10],
            "confidence":"structural_signal_not_semantic_proof",
            "interpretation":"lexical recurrence only; symbolic meaning requires editorial confirmation"})
    motifs.sort(key=lambda x:(-x["section_count"],-x["occurrences"],x["motif"]))
    motifs=motifs[:20]
    trail=[]
    for motif in motifs:
        for left,right in zip(motif["events"],motif["events"][1:]):
            trail.append({"from":left["section_id"],"to":right["section_id"],"motif_id":motif["id"],"relation":"reappears_as"})
    return {"motifs":motifs,"vector_trail":trail[:80],"section_count":len(sections)}


def _prosody(text: str) -> dict[str, Any]:
    visible=_mask(text)
    words=[m.group(0) for m in _WORD.finditer(visible)]
    lines=[line.strip() for line in visible.splitlines() if line.strip()]
    sentences=[part.strip() for part in re.split(r"(?<=[.!?。！？…])\s+",visible) if part.strip()]
    sizes=[len(_WORD.findall(part)) for part in sentences]
    mean=sum(sizes)/len(sizes) if sizes else 0.0
    variance=sum((x-mean)**2 for x in sizes)/len(sizes) if sizes else 0.0
    syllables=lambda word:max(1,len(_VOWELS.findall(word))) if word else 0
    initials=Counter(w[0].casefold() for w in words if w)
    alliteration=[{"sound":k,"count":v} for k,v in initials.most_common(6) if v>=3]
    abstract_suffixes=("tion","ment","ness","ity","изм","ость","ение","ание","ство","ція","ість","ення")
    abstract=sum(w.casefold().endswith(abstract_suffixes) for w in words)
    line_metrics=[]
    for i,line in enumerate(lines[:120]):
        lw=_WORD.findall(line)
        line_metrics.append({"line":i+1,"characters":len(line),"words":len(lw),"syllables_estimate":sum(syllables(w) for w in lw)})
    return {"method":"heuristic vowel groups and punctuation; stress/phoneme realization is language-dependent",
        "word_count":len(words),"line_count":len(lines),"sentence_count":len(sentences),
        "syllables_estimate":sum(syllables(w) for w in words),
        "average_syllables_per_word":round(sum(syllables(w) for w in words)/len(words),2) if words else 0,
        "mean_words_per_sentence":round(mean,2),"sentence_length_variation":round(variance**0.5,2),
        "pause_marks_per_100_words":round(len(re.findall(r"[,;:—–.!?…]",visible))*100/len(words),2) if words else 0,
        "abstract_lexicon_ratio":round(abstract/len(words),3) if words else 0,
        "alliteration_candidates":alliteration,"line_metrics":line_metrics,
        "confidence":"approximate_reading_rhythm_not_phonetic_scansion"}


def analyze_score_layer(text: str) -> dict[str, Any]:
    """Return segment-local rhythm signals, excluding protected structural sentinels."""
    if not isinstance(text, str) or len(text) > 60_000 or "\x00" in text:
        raise ValueError("Score analysis expects valid text of at most 60,000 characters.")
    text.encode("utf-8", errors="strict")
    visible = re.sub(r"⟦KX\d{6}⟧", " ", text)
    return _prosody(visible)


def _tensions(text: str) -> list[dict[str, Any]]:
    patterns=[(r"[«“\"]([^»”\"\n]{2,72})[»”\"]","quoted_concept","Quoted expression may carry a marked authorial stance."),
      (r"\b(?:but|yet|however|although|но|однако|хотя|проте|однак)\b","contrast","Contrast can relocate emphasis across adjacent clauses."),
      (r"\b(?:like|as if|as though|словно|будто|наче|ніби)\b","figurative_signal","Possible comparison or metaphor; preserve the image before normalizing idiom."),
      (r"\b(?:bank|right|left|light|charge|scale|mean|draft|case|ключ|лук)\b","polysemy","Multiple common senses need context-based disambiguation.")]
    result=[]
    for pattern,kind,note in patterns:
        for match in re.finditer(pattern,text,re.I):
            a=max(0,text.rfind("\n",0,match.start())+1); b=text.find("\n",match.end()); b=len(text) if b<0 else b
            result.append({"id":f"gap:{kind}:{match.start()}","kind":kind,
                "anchor":match.group(1) if kind=="quoted_concept" else match.group(0),"position":match.start(),
                "excerpt":text[a:b].strip()[:220],"note":note,"status":"unresolved_editorial_choice"})
            if len(result)>=40:return sorted(result,key=lambda x:x["position"])
    return sorted(result,key=lambda x:x["position"])


def analyze_cognition(text: str) -> dict[str, Any]:
    if not isinstance(text,str) or len(text)>60_000 or "\x00" in text:
        raise ValueError("Cognitive analysis expects a valid document of at most 60,000 characters.")
    text.encode("utf-8",errors="strict")
    sections=_sections(text)
    outline=[{k:s[k] for k in ("id","label","start","end")} for s in sections]
    anchor=json.dumps(outline,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    sync=hashlib.sha256((anchor+"\0"+text).encode("utf-8")).hexdigest()
    timeline=_timeline(sections); score=_prosody(text); tensions=_tensions(text)
    return {"schema":"kontexa.cognition.v1","sync_anchor":sync,"sections":outline,
        "meaning_timeline":timeline,"score_layer":score,"tension_map":tensions,
        "pulse":{"characters":len(text),"sections":len(sections),"motifs":len(timeline["motifs"]),
          "tension_points":len(tensions),"mean_words_per_sentence":score["mean_words_per_sentence"],
          "rhythm_variation":score["sentence_length_variation"]},
        "provenance":"Structural and acoustic metrics are deterministic heuristics; motif meaning and authorial intent are not inferred as facts."}


def normalize_editorial_decisions(decisions: Any) -> list[dict[str, Any]]:
    if decisions is None:return []
    if not isinstance(decisions,list) or len(decisions)>_MAX_DECISIONS:
        raise ValueError(f"Editorial decisions must be a list of at most {_MAX_DECISIONS} items.")
    scopes={"voice","motif","rhythm","compensation","gap","register"}; result=[]; seen=set()
    for index,item in enumerate(decisions):
        if not isinstance(item,dict) or item.get("scope","voice") not in scopes:
            raise ValueError(f"Editorial decision {index+1} has an invalid scope or shape.")
        row={"scope":item.get("scope","voice")}
        for key in ("source_anchor","target_anchor","rule"):
            value=item.get(key,"")
            if not isinstance(value,str) or len(value)>2000 or any(ord(c)<32 and c not in "\n\t" for c in value):
                raise ValueError(f"Editorial decision {index+1} field '{key}' is invalid or too long.")
            row[key]=value.strip()
        if not row["rule"]:raise ValueError(f"Editorial decision {index+1} requires a rule.")
        if item.get("approved") is not True:
            raise ValueError("Only explicitly approved decisions may enter the resonance contract.")
        row["approved"]=True
        identity=tuple(row[k].casefold() for k in ("scope","source_anchor","target_anchor","rule"))
        if identity not in seen:seen.add(identity);result.append(row)
    return result


def parse_counterfactual_branches(raw: str) -> list[dict[str,str]]:
    if not isinstance(raw,str) or len(raw)>32_000:raise ValueError("Branch response exceeds its size limit.")
    cleaned=re.sub(r"^```(?:json)?\s*|\s*```$","",raw.strip(),flags=re.I)
    try:payload=json.loads(cleaned)
    except json.JSONDecodeError as error:raise ValueError("Provider did not return valid branch JSON.") from error
    entries=payload.get("branches") if isinstance(payload,dict) else None
    order=("literal","idiomatic","subtext","terminological")
    if not isinstance(entries,list) or len(entries)!=4:raise ValueError("Exactly four counterfactual branches are required.")
    result={}
    for item in entries:
        if not isinstance(item,dict) or item.get("strategy") not in order:raise ValueError("Branch strategy is invalid.")
        strategy=item["strategy"]
        if strategy in result:raise ValueError("Branch strategies must be unique.")
        row={"strategy":strategy}
        for key in ("text","meaning_gain","meaning_loss","adjacent_effect"):
            value=item.get(key,"")
            if not isinstance(value,str) or not value.strip() or len(value)>1200:raise ValueError("Branch field is invalid.")
            row[key]=value.strip()
        result[strategy]=row
    if set(result)!=set(order):raise ValueError("All four branch strategies are required.")
    return [result[name] for name in order]