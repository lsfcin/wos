# Passive STT self-learning: span-aligned mining, 4C two-stage promotion, and audit
from __future__ import annotations

import datetime as dt
import difflib
import json
import os
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
import refine  # noqa: E402
from refine import add_manual_replacement  # noqa: E402,F401

_STOPWORDS = frozenset({
    "para", "com", "que", "uma", "uns", "umas", "por", "dos", "das", "nos", "nas",
    "como", "mais", "mas", "isso", "isto", "esse", "essa", "este", "esta", "aqui",
    "ali", "tem", "ter", "fazer", "pode", "vou", "vai", "então", "porque", "sobre",
})


def _parse_iso_ts(value: str | int | float | None) -> float | None:
    if isinstance(value, (int, float)): return float(value)
    if not isinstance(value, str) or not value.strip(): return None
    try: return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError: return None


def _extract_text(content) -> str:
    if isinstance(content, str): return content.strip()
    if isinstance(content, list):
        return " ".join(p.strip() for c in content if isinstance(c, dict)
                        and c.get("type") in ("text", "input_text") for p in [c.get("text", "")] if p.strip())
    return ""


def _parse_msg_row(obj: dict) -> tuple[float, str] | None:
    ts = _parse_iso_ts(obj.get("timestamp") or obj.get("created_at") or obj.get("ts"))
    if ts is None: return None
    text = ""
    if obj.get("type") == "user" and isinstance(obj.get("message"), dict):
        text = _extract_text(obj["message"].get("content"))
    elif obj.get("type") == "USER_INPUT":
        raw = _extract_text(obj.get("content") or obj.get("text"))
        m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw, re.DOTALL)
        text = m.group(1).strip() if m else raw
    elif obj.get("role") == "user":
        text = _extract_text(obj.get("content") or obj.get("text"))
    elif isinstance(obj.get("payload"), dict):
        p = obj["payload"]
        if p.get("role") == "user" or p.get("type") == "user_message":
            text = _extract_text(p.get("content") or p.get("message") or p.get("text"))
    return (ts, text) if text else None


def collect_user_messages(roots: list[pathlib.Path] | None = None,
                          max_age_days: float = 14.0,
                          since_ts: float | None = None) -> list[tuple[float, str]]:
    """Collect (timestamp, text) user messages from recent local agent transcripts."""
    cutoff = max(dt.datetime.now().timestamp() - max_age_days * 86400.0, since_ts or 0.0)
    home = pathlib.Path.home()
    defaults = [home / ".claude" / "projects", home / ".codex" / "sessions",
                home / ".gemini" / "antigravity-cli" / "brain"]
    msgs: list[tuple[float, str]] = []
    for root in (roots if roots is not None else defaults):
        if not root.exists(): continue
        is_agy = "antigravity-cli" in root.as_posix()
        for jsonl in root.rglob("*.jsonl"):
            if is_agy and (jsonl.name != "transcript.jsonl" or "/chunks/" in jsonl.as_posix()):
                continue
            try:
                if jsonl.stat().st_mtime < cutoff: continue
                with jsonl.open("r", encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        if line.strip() and ("user" in line or "USER_INPUT" in line):
                            try:
                                parsed = _parse_msg_row(json.loads(line))
                                if parsed: msgs.append(parsed)
                            except ValueError: continue
            except OSError: continue
    msgs.sort(key=lambda item: item[0])
    return msgs


def _tokens(text: str) -> list[str]:
    return re.findall(r"[^\W\d_](?:[\w+-]*[\w])?", text, re.UNICODE)


def _pair_similar(wrong: str, right_low: str) -> bool:
    if difflib.SequenceMatcher(None, wrong, right_low).ratio() >= 0.45:
        return True
    return difflib.SequenceMatcher(None, re.sub(r"[\s+-]+", "", wrong), re.sub(r"[\s+-]+", "", right_low)).ratio() >= 0.45


def _best_span(d_tok: list[str], s_tok: list[str]) -> tuple[float, list[str]]:
    d_low, s_low = [t.lower() for t in d_tok], [t.lower() for t in s_tok]
    if len(s_tok) <= int(len(d_tok) * 1.4):
        span = s_tok
    else:
        blocks = [b for b in difflib.SequenceMatcher(None, d_low, s_low, autojunk=False).get_matching_blocks() if b.size >= 3]
        if not blocks:
            return 0.0, []
        b0, b1 = blocks[0], blocks[-1]
        start, end = max(0, b0.b - b0.a - 1), min(len(s_tok), b1.b + b1.size + (len(d_tok) - (b1.a + b1.size)) + 1)
        span = s_tok[start:end]
    return difflib.SequenceMatcher(None, " ".join(d_low), " ".join(t.lower() for t in span)).ratio(), span


def _extract_pairs(dictated: str, sent: str) -> tuple[float, list[tuple[str, str, str]]]:
    d_tok, s_tok = _tokens(dictated.strip()), _tokens(sent.strip())
    if not d_tok or not s_tok: return 0.0, []
    sim, span_tok = _best_span(d_tok, s_tok)
    if sim < 0.65 or sim >= 1.0: return sim, []
    d_low, s_low, out = [t.lower() for t in d_tok], [t.lower() for t in span_tok], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, d_low, s_low, autojunk=False).get_opcodes():
        d_len, s_len = i2 - i1, j2 - j1
        if tag != "replace" or d_len not in (1, 2) or s_len not in (1, 2): continue
        left_ok = i1 > 0 and j1 > 0 and d_low[i1 - 1] == s_low[j1 - 1]
        right_ok = i2 < len(d_low) and j2 < len(s_low) and d_low[i2] == s_low[j2]
        if (d_len > 1 or s_len > 1) and len(d_low) > 2 and not (left_ok or right_ok): continue
        wrong, right = " ".join(d_low[i1:i2]), " ".join(span_tok[j1:j2])
        r_low = right.lower()
        if wrong == r_low or len(wrong) < 3 or len(r_low) < 3: continue
        if all(w in _STOPWORDS for w in wrong.split()) or all(w in _STOPWORDS for w in r_low.split()): continue
        if not _pair_similar(wrong, r_low) and not (left_ok and right_ok): continue
        ctx = f"{' '.join(d_tok[max(0, i1-3):min(len(d_tok), i2+3)])} => {' '.join(span_tok[max(0, j1-3):min(len(span_tok), j2+3)])}"
        out.append((wrong, right, ctx))
    return sim, out


def diff_token_pairs(dictated: str, sent: str) -> list[tuple[str, str]]:
    """Return conservative 1..2-token correction pairs when sent (or a span of it) matches dictated."""
    return [(w, r) for w, r, _c in _extract_pairs(dictated, sent)[1]]


def _known_targets(manual_only: dict) -> tuple[bool, set[str], set[str]]:
    has_corpus = bool(manual_only.get("carrier") or manual_only.get("hotwords_carrier") or manual_only.get("context_rules"))
    keys = {k.lower() for k in (manual_only.get("replacements") or {})}
    known = {str(v).lower() for v in (manual_only.get("replacements") or {}).values()}
    for r in (manual_only.get("context_rules") or []):
        keys.update(str(t).lower() for t in (r.get("targets") or []))
        known.update(str(s).lower() for s in (r.get("senses") or {}))
    for text in [manual_only.get("hotwords_carrier") or "", *(manual_only.get("carrier") or [])]:
        known.update(tok.lower() for tok in _tokens(str(text)) if len(tok) >= 3)
    return has_corpus, keys, known


def _pending_dictations(log_path: pathlib.Path, last_ts: float) -> tuple[list[tuple[float, str]], float]:
    pending, max_ts = [], last_ts
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        try: row = json.loads(line)
        except ValueError: continue
        d_ts = float(row.get("ts") or 0.0)
        if d_ts <= last_ts or row.get("rejected"): continue
        max_ts = max(max_ts, d_ts)
        txt = str(row.get("corrected") or row.get("raw") or "").strip()
        if txt: pending.append((d_ts, txt))
    return pending, max_ts


def run(state_dir: pathlib.Path | None = None, manual_vocab_path: pathlib.Path | None = None,
        transcript_roots: list[pathlib.Path] | None = None, window_seconds: float = 180.0,
        min_count: int = 2, rescan: bool = False) -> dict:
    """Update learned.json idempotently using 4C two-stage promotion and a candidate review queue."""
    sdir = state_dir or refine.state_dir()
    log_path, learned_path = sdir / "dictations.jsonl", sdir / "learned.json"
    m_path = manual_vocab_path or (_HERE / "vocab.json")
    manual_only = json.loads(m_path.read_text(encoding="utf-8")) if m_path.is_file() else {}
    has_corpus, manual_keys, known_targets = _known_targets(manual_only)
    state = {} if (rescan or not learned_path.is_file()) else json.loads(learned_path.read_text(encoding="utf-8"))
    counts, evidence = state.get("counts") or {}, state.get("evidence") or {}
    last_ts = 0.0 if rescan else float(state.get("last_ts") or 0.0)
    prev_promoted, auto_log = dict(state.get("replacements") or {}), list(state.get("auto_log") or [])[-30:]
    if not log_path.is_file():
        return {"processed": 0, "promoted": 0, "replacements": {}, "terms": [], "candidates": []}
    pending, max_ts = _pending_dictations(log_path, last_ts)
    if not pending:
        return {"processed": 0, "promoted": len(prev_promoted), "replacements": prev_promoted,
                "terms": state.get("terms") or [], "candidates": state.get("candidates") or []}
    msgs = collect_user_messages(transcript_roots, since_ts=min(ts for ts, _ in pending) - 5.0)
    processed = 0
    for d_ts, dictated in pending:
        matches = [(*_extract_pairs(dictated, mt), mt, mts) for mts, mt in msgs if 0.0 <= (mts - d_ts) <= window_seconds]
        best = max(matches, key=lambda x: x[0], default=(0.0, [], "", 0.0))
        if best[1]:
            pid = f"{round(best[3])}:{best[2][:40]}"
            for wrong, right, snip in best[1]:
                ev = evidence.setdefault(wrong, {}).setdefault(right, {"prompts": [], "snippets": []})
                if pid not in ev["prompts"]:
                    ev["prompts"] = (ev["prompts"] + [pid])[-20:]
                    counts.setdefault(wrong, {})[right] = int(counts.get(wrong, {}).get(right, 0)) + 1
                if snip not in ev["snippets"] and len(ev["snippets"]) < 2:
                    ev["snippets"].append(snip)
            processed += 1
    promoted, term_scores, candidates, new_autos = {}, {}, [], 0
    for wrong, targets in counts.items():
        if wrong in manual_keys or not targets: continue
        ranked = sorted(targets.items(), key=lambda kv: kv[1], reverse=True)
        (top_word, top_n), second_n = ranked[0], (ranked[1][1] if len(ranked) > 1 else 0)
        snips = evidence.get(wrong, {}).get(top_word, {}).get("snippets") or []
        safe = (top_n >= min_count and (second_n == 0 or top_n >= 2 * second_n)
                and _pair_similar(wrong, top_word.lower()) and (not has_corpus or top_word.lower() in known_targets))
        if safe and (wrong in prev_promoted or new_autos < 5):
            promoted[wrong], term_scores[top_word] = top_word, term_scores.get(top_word, 0) + top_n
            if wrong not in prev_promoted:
                new_autos += 1; auto_log.append({"wrong": wrong, "right": top_word, "count": top_n, "snippets": snips})
        else:
            candidates.append({"wrong": wrong, "right": top_word, "count": top_n, "snippets": snips})
    candidates.sort(key=lambda c: c["count"], reverse=True)
    terms = [w for w, _ in sorted(term_scores.items(), key=lambda kv: kv[1], reverse=True)][:15]
    out = {"counts": counts, "evidence": evidence, "replacements": promoted, "terms": terms,
           "candidates": candidates[:40], "auto_log": auto_log[-30:], "last_ts": max_ts}
    sdir.mkdir(parents=True, exist_ok=True)
    tmp = learned_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, learned_path)
    return {"processed": processed, "promoted": len(promoted), "replacements": promoted,
            "terms": terms, "candidates": candidates[:40]}


def format_audit(state_dir: pathlib.Path | None = None) -> str:
    """Format ranked Stage-2 review candidates and recent auto-promotions for inspection."""
    lp = (state_dir or refine.state_dir()) / "learned.json"
    st = json.loads(lp.read_text(encoding="utf-8")) if lp.is_file() else {}
    cands, autos = st.get("candidates") or [], st.get("auto_log") or []
    lines = [f"Auto-promovidos ({len(st.get('replacements') or {})} ativos):"]
    lines.extend(f"  + {a['wrong']!r} -> {a['right']!r} ({a['count']}x)" for a in autos[-5:])
    lines.append(f"Candidatos para revisão ({len(cands)}):")
    lines.extend(f"  - {c['count']}x  {c['wrong']!r} -> {c['right']!r}" + (f" | {c['snippets'][0]}" if c.get("snippets") else "")
                 for c in cands[:15]) if cands else lines.append("  (nenhum candidato pendente)")
    lines.append("Aprovar: core/run tools/audio/dictate vocab add <errado> <certo>")
    return "\n".join(lines)
