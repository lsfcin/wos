# Deterministic STT vocabulary correction, context disambiguation, hallucination filter, and log
from __future__ import annotations

import json
import os
import pathlib
import re
import time
import urllib.error
import urllib.request

_HERE = pathlib.Path(__file__).resolve().parent
_ROOT = _HERE.parents[2]
_DEFAULT_MANUAL = _HERE / "vocab.json"
_AIWBOT_HOTWORDS = _ROOT / "code" / "aiwbot" / "frontend" / "voice" / "hotwords.py"

_WORD_RE = re.compile(r"[^\W\d_]+|\d+", re.UNICODE)
_NGRAM_LOOP_RE = re.compile(r"(\b\w+(?:[,;:]?\s+\w+){0,3}\b)(?:[\s,;:.!?…]+\1){3,}", re.IGNORECASE | re.UNICODE)
_PHRASE_LOOP_RE = re.compile(r"(\b\w+(?:[,;:]?\s+\w+){1,3}\b)(?:[\s,;:.!?…]+\1){2,}", re.IGNORECASE | re.UNICODE)
_TRAIL_EAI_RE = re.compile(r"(?:^|\s+|[,;:]\s*)(?:e\s+aí[\s,;:.!?…]*){2,}$", re.IGNORECASE)
_TRAIL_TCHAU_RE = re.compile(r"(?:^|\s+|[,;:]\s*)(?:tchau[\s,;:.!?…]*){2,}$", re.IGNORECASE)
_TRAIL_FILLER_RE = re.compile(r"(?:^|\s+|[,;:]\s*)(?:(?:obrigad[oa]|até\s+mais)[\s,;:.!?…]*){3,}$", re.IGNORECASE)


def state_dir() -> pathlib.Path:
    override = os.environ.get("WOS_STT_STATE_DIR")
    return pathlib.Path(override) if override else _ROOT / "outputs" / "state" / "stt"


def load_aiwbot_carrier(path: pathlib.Path | None = None) -> list[str]:
    """Read CARRIER sentences from aiwbot hotwords.py without duplicating them in two files."""
    src = path or _AIWBOT_HOTWORDS
    if not src.is_file():
        return []
    ns: dict = {}
    try:
        exec(compile(src.read_text(encoding="utf-8"), str(src), "exec"), ns)
    except Exception:
        return []
    carrier = ns.get("CARRIER")
    return [str(s) for s in carrier if isinstance(s, str)] if isinstance(carrier, list) else []


def load_vocab(manual_path: pathlib.Path | None = None,
               learned_path: pathlib.Path | None = None) -> dict:
    """Merge manual vocab.json with auto-learned rules; manual replacements always win."""
    m_path = manual_path or _DEFAULT_MANUAL
    l_path = learned_path or (state_dir() / "learned.json")
    manual = json.loads(m_path.read_text(encoding="utf-8")) if m_path.is_file() else {}
    learned = json.loads(l_path.read_text(encoding="utf-8")) if l_path.is_file() else {}
    repl: dict[str, str] = {}
    for k, v in (learned.get("replacements") or {}).items():
        if isinstance(k, str) and isinstance(v, str) and k and v:
            repl[k.lower()] = v
    for k, v in (manual.get("replacements") or {}).items():
        if isinstance(k, str) and isinstance(v, str) and k and v:
            repl[k.lower()] = v
    carrier = [str(s) for s in (manual.get("carrier") or []) if isinstance(s, str)]
    rules = [r for r in (manual.get("context_rules") or []) if isinstance(r, dict)]
    hw = str(manual.get("hotwords_carrier") or "")
    terms = [str(t) for t in (learned.get("terms") or []) if isinstance(t, str)]
    return {"replacements": repl, "carrier": carrier, "context_rules": rules,
            "hotwords_carrier": hw, "learned_terms": terms}


def build_prompt(extra_carrier: list[str], base_carrier: list[str],
                 learned_terms: list[str] | None = None, max_chars: int = 600) -> str:
    """Build punctuated end-to-end prose (AD-21: never append a bare word list)."""
    sentences = [s.strip() for s in [*extra_carrier, *base_carrier] if s and s.strip()]
    joined_lower = " ".join(sentences).lower()
    novel = [t.strip() for t in (learned_terms or []) if t.strip() and t.lower() not in joined_lower]
    if novel:
        sentences.append(f"Também costumo citar {', '.join(novel[:12])}.")
    kept: list[str] = []
    total = 0
    for sentence in sentences:
        add = len(sentence) + (1 if kept else 0)
        if kept and total + add > max_chars:
            break
        kept.append(sentence)
        total += add
    return " ".join(kept)


def _match_case(src: str, target: str) -> str:
    if src[:1].isupper() and target[:1].islower():
        return target[:1].upper() + target[1:]
    return target


def apply_replacements(text: str, replacements: dict[str, str]) -> str:
    """Replace misrecognized terms on word boundaries, preserving initial capitalization."""
    if not text or not replacements:
        return text
    ordered = sorted(replacements.keys(), key=len, reverse=True)
    pattern = re.compile(r"(?<!\w)(" + "|".join(re.escape(k) for k in ordered) + r")(?!\w)", re.IGNORECASE)
    return pattern.sub(lambda m: _match_case(m.group(0), replacements[m.group(0).lower()]), text)


def _cue_map(raw_cues) -> dict[str, float]:
    if isinstance(raw_cues, dict):
        return {str(k).lower(): float(v) for k, v in raw_cues.items()}
    if isinstance(raw_cues, list):
        return {str(k).lower(): 1.0 for k in raw_cues}
    return {}


def apply_context_rules(text: str, rules: list[dict], window: int = 6) -> str:
    """Disambiguate real-word homophones using declarative patterns and ±window cue words."""
    if not text or not rules:
        return text
    out = text
    for rule in rules:
        targets = [str(t) for t in (rule.get("targets") or []) if str(t).strip()]
        senses = rule.get("senses") or {}
        margin = float(rule.get("margin", 2.0))
        if not targets or not senses:
            continue
        pat = re.compile(r"(?<!\w)(" + "|".join(re.escape(t) for t in targets) + r")(?!\w)", re.IGNORECASE)

        def _pick(match: re.Match[str], src_text: str = out, s_map: dict = senses, thr: float = margin) -> str:
            word = match.group(0)
            local = src_text[max(0, match.start() - 60):min(len(src_text), match.end() + 60)]
            left_w = _WORD_RE.findall(src_text[max(0, match.start() - 90):match.start()].lower())[-window:]
            right_w = _WORD_RE.findall(src_text[match.end():min(len(src_text), match.end() + 90)].lower())[:window]
            scores: list[tuple[str, float]] = []
            for sense, cfg in s_map.items():
                sc = sum(10.0 for p in (cfg.get("patterns") or []) if re.search(p, local, re.IGNORECASE))
                cues = _cue_map(cfg.get("cues"))
                for w in (*left_w, *right_w):
                    sc += cues.get(w, 0.0)
                scores.append((sense, sc))
            scores.sort(key=lambda kv: kv[1], reverse=True)
            best_s, best_v = scores[0]
            second_v = scores[1][1] if len(scores) > 1 else 0.0
            if best_s.lower() != word.lower() and (best_v - second_v) >= thr:
                return _match_case(word, best_s)
            return word

        out = pat.sub(_pick, out)
    return out


def strip_hallucinations(text: str) -> tuple[str, list[str]]:
    """Remove trailing Whisper silence loops, n-gram loops, and adjacent verbatim clauses."""
    out = text.strip()
    events: list[str] = []
    if not out:
        return "", events
    while True:
        matched = False
        for label, rx in (("trailing_eai", _TRAIL_EAI_RE), ("trailing_tchau", _TRAIL_TCHAU_RE), ("trailing_filler", _TRAIL_FILLER_RE)):
            m = rx.search(out)
            if m:
                events.append(f"{label}:{m.group(0).strip()[:40]}")
                out = out[:m.start()].strip()
                matched = True
        if not matched:
            break
    for rx in (_NGRAM_LOOP_RE, _PHRASE_LOOP_RE):
        out = rx.sub(lambda m: (events.append(f"ngram_loop:{m.group(1)[:40]}") or m.group(1)), out)
    parts = re.split(r"(?<=[.!?…])\s+", out)
    kept: list[str] = []
    prev_norm, run_len = "", 0
    for part in parts:
        norm = re.sub(r"[\W_]+", " ", part.lower()).strip()
        if norm and norm == prev_norm:
            run_len += 1
            if len(norm) >= 18 or (len(norm) >= 4 and run_len >= 3):
                events.append(f"dup_clause:{part[:40]}")
                continue
        else:
            run_len = 1 if norm else 0
        kept.append(part)
        if norm:
            prev_norm = norm
    return " ".join(kept).strip(), events


def polish_ollama(text: str, model: str = "gemma3:4b", url: str = "http://127.0.0.1:11434/api/generate",
                  timeout: float = 4.0, keep_alive: str = "60s") -> str:
    """Optional lightweight LLM cleanup for hesitations/punctuation; fails safe to original text."""
    stripped = text.strip()
    if not stripped:
        return text
    prompt = (
        "Limpe apenas hesitações, repetições e pontuação desta transcrição em português do Brasil. "
        "NÃO traduza nem altere termos técnicos em inglês, nomes próprios ou sentido. "
        f"Devolva somente o texto limpo, sem comentários.\n\nTexto: {stripped}"
    )
    body = json.dumps({"model": model, "prompt": prompt, "stream": False, "keep_alive": keep_alive}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, ValueError):
        return stripped
    out = str(data.get("response") or "").strip()
    if not out or len(out) < len(stripped) * 0.4 or len(out) > len(stripped) * 1.6:
        return stripped
    return out


def refine_detailed(raw: str, vocab: dict, use_polish: bool = False) -> tuple[str, list[str]]:
    """Run hallucination trim, flat replacements, contextual disambiguation, and optional polish."""
    cleaned, stripped = strip_hallucinations(raw)
    repl, rules = vocab.get("replacements") or {}, vocab.get("context_rules") or []
    cleaned = apply_context_rules(apply_replacements(cleaned, repl), rules)
    if use_polish and cleaned:
        cleaned = apply_context_rules(apply_replacements(polish_ollama(cleaned), repl), rules)
    return cleaned, stripped


def refine_text(raw: str, vocab: dict, use_polish: bool = False) -> str:
    """Apply deterministic cleanup, replacements, context rules, and optional Ollama polish."""
    return refine_detailed(raw, vocab, use_polish=use_polish)[0]


def add_manual_replacement(wrong: str, right: str, manual_vocab_path: pathlib.Path | None = None) -> dict:
    """Add or update a manual replacement in vocab.json atomically."""
    m_path = manual_vocab_path or _DEFAULT_MANUAL
    data = json.loads(m_path.read_text(encoding="utf-8")) if m_path.is_file() else {}
    repl = data.setdefault("replacements", {})
    key = wrong.strip().lower()
    repl[key] = right.strip()
    tmp = m_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, m_path)
    return {"ok": True, "wrong": key, "right": repl[key], "total": len(repl)}


def log_dictation(raw: str, corrected: str, source: str = "desktop", log_path: pathlib.Path | None = None,
                  stripped: list[str] | None = None, dropped: int = 0, rejected: bool = False) -> pathlib.Path:
    """Append one dictation record (no audio stored) for passive self-learning."""
    target = log_path or (state_dir() / "dictations.jsonl")
    target.parent.mkdir(parents=True, exist_ok=True)
    entry: dict = {"ts": round(time.time(), 3), "raw": raw, "corrected": corrected, "source": source}
    if stripped: entry["stripped"] = stripped
    if dropped: entry["dropped"] = int(dropped)
    if rejected: entry["rejected"] = True
    with target.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return target
