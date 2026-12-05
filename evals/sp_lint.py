#!/usr/bin/env python3
"""Deterministic Simple Persian violation counter for benchmark runs and hooks.

Counts mechanical violations that regexes can catch: sentence length,
colloquial contractions, bureaucratic verbs/passives, banned modals, hedging,
Finglish verbs/nouns, semicolons, em-dashes, bad abbreviations, Persian
orthography defects (Arabic ي/ك, Latin comma/question mark, broken می space),
slop phrases, trailing conditions, synonym rotation, and project preferred
terms from `.simple-persian.json`.

Known ceiling: this is a regex pass, not a morphological analyzer or parser.
It undercounts nuanced grammar issues and can miscount sentence bounds in
unusual Markdown. Numbers from this tool compare two texts run through the same
version; they are not a formal compliance verdict.

Usage:
  python3 sp_lint.py --type procedural file.md
  cat text.md | python3 sp_lint.py --type descriptive -
  python3 sp_lint.py --type descriptive --detail --config .simple-persian.json file.md
  python3 sp_lint.py --self-test
"""
import html
import json
import pathlib
import re
import sys
import tempfile
from collections import Counter

# Persian letters, marks, and joiners excluding punctuation (، ؛ ؟) and digits.
FA_WORD_CHAR = r"\u0621-\u065f\u066e-\u06d3\u06d5\u200c\u200d"
WB_L = rf"(?<![{FA_WORD_CHAR}])"
WB_R = rf"(?![{FA_WORD_CHAR}])"

PERSIAN_LETTER = re.compile(r"[\u0621-\u064a\u067e\u0686\u0698\u06a9\u06af\u06cc]")

COLLOQUIAL = re.compile(
    WB_L
    + r"(?:میشه|می‌شه|نمیشه|نمی‌شه|بشه|نشه|می‌خواد|میخواد|نمی‌خواد|نمیخواد|"
    r"می‌تونه|میتونه|نمی‌تونه|نمیتونه|می‌کنه|میکنه|نمی‌کنه|نمیکنه|"
    r"می‌کنن|میکنن|می‌کنین|میکنین|بکنین|کنین|بزنین|بدین|بگیرین|"
    r"بفرستین|بخونین|بنویسین|می‌ره|میره|میاد|می‌یاد|میده|می‌ده|"
    r"نمی‌ده|نمیده|واسه|توی|چطوری|چجوری|اینجوری|اونجوری|اینا|اونا|"
    r"چیه|کدوم|هیچی|دیگه|بذار|بذارید|نذارید|می‌ذاره|میذاره|بگم|بگیم|بگین)"
    + WB_R
)

BUREAUCRATIC_VERB = re.compile(
    WB_L
    + r"(?:می‌باشد|می‌باشند|میباشد|میباشند|می‌گردد|می‌گردند|میگردد|میگردند|"
    r"گردید|گردیده|خواهد\s+گردید|می‌نماید|می‌نمایند|مینماید|مینمایند|"
    r"نمایید|نمائید|بفرمایید|فرمایید|"
    r"مورد\s+[\u0621-\u065f\u066e-\u06d3\u200c]+(?:\s+[\u0621-\u065f\u066e-\u06d3\u200c]+){0,2}\s+قرار\s+(?:می‌گیرد|گیرد|گرفت|دهید|داد|بگیرد)|"
    r"اقدام\s+به\s+[\u0621-\u065f\u066e-\u06d3\u200c]+(?:\s+[\u0621-\u065f\u066e-\u06d3\u200c]+){0,2}\s+(?:کنید|نمایید|می‌کند|کرد|می‌کنند|کردند)|"
    r"نسبت\s+به\s+[\u0621-\u065f\u066e-\u06d3\u200c]+(?:\s+[\u0621-\u065f\u066e-\u06d3\u200c]+){0,2}\s+اقدام|"
    r"صورت\s+(?:می‌پذیرد|پذیرفت|می‌گیرد|گرفت)|"
    r"انجام\s+(?:می‌گیرد|می‌پذیرد|پذیرفت)|"
    r"به\s+عمل\s+(?:می‌آید|آمد|آورید)|"
    r"توسط)"
    + WB_R
)

BANNED_MODAL = re.compile(
    WB_L
    + r"(?:بهتر\s+است|"
    r"توصیه\s+می‌شود|توصیه\s+میشود|پیشنهاد\s+می‌شود|پیشنهاد\s+میشود|"
    r"بایستی|می‌بایست|میبایست|لازم\s+است)"
    + WB_R
)

HEDGING = re.compile(
    WB_L + r"(?:ممکن\s+است|شاید|احتمالاً|احتمالا)" + WB_R
)

FINGLISH_VERB = re.compile(
    WB_L
    + r"(?:(?:چک|ران|فیکس|ست|دلیت|سیو|لاگین|ریستارت|اپدیت|آپدیت|لود|پارس|کانفیگ)"
    r"\s+(?:کنید|کنیم|کنند|کند|کرد|کردن|کرده|می‌کند|میکند|می‌شود|میشود|شد|شده)|"
    r"کانفیگ(?:ها|های|ِ)?|ارور(?:ها|های|ی)?|آپشن(?:ها|های)?|اپشن(?:ها|های)?)"
    + WB_R
)

BAD_ABBREV_LATIN = re.compile(r"(?<![A-Za-z])(e\.g\.|i\.e\.|etc\.?)(?=[\s,،)]|$)", re.I)
BAD_ABBREV_FA = re.compile(WB_L + r"(?:و\s*غیره|و\s*امثالهم|الخ)" + WB_R)

ARABIC_CHAR = re.compile(r"[\u064a\u0643]+")
LATIN_PUNCT = re.compile(r"[\u0621-\u065f\u066e-\u06d3\u06d5][,?]")
BROKEN_MI = re.compile(
    WB_L
    + r"ن?می[ \t]+(?:شود|شوند|شوی|شوید|شوم|شد|کند|کنند|کنی|کنید|کنم|کرد|"
    r"دهد|دهند|دهی|دهید|دهم|داد|تواند|توانند|توانی|توانید|توانم|توانست|"
    r"رود|روند|روی|روید|روم|رفت|آید|آیند|آیید|آمد|گیرد|گیرند|گیرید|گرفت|"
    r"سازد|ساخت|نویسد|نوشت|خواند|فرستد|فرستاد|بندد|بست|ماند|خواست|خواهد|"
    r"داند|دانست|گوید|گفت|گذارد|گذاشت|افتد|افتاد|برد|آورد|زند|زد|"
    r"دارد|داشت|بیند|دید|رسد|رسید|پردازد|یابد|یافت|افزاید|کاهد|پذیرد|"
    r"باشید|باشند|باشد)"
    + WB_R
)
BROKEN_HA = re.compile(rf"[\u0621-\u065f\u066e-\u06d3\u06d5][ \t]+ها(?:ی|یی)?{WB_R}")
BROKEN_BE_ADV = re.compile(
    WB_L + r"به[ \t]+(?:صورت|عنوان|طور|درستی|محض|ویژه|تازگی|تنهایی|وضوح|دقت)" + WB_R
)
BROKEN_JABEJAYI = re.compile(WB_L + r"جابجا(?:یی)?" + WB_R)
BROKEN_HE_YE = re.compile(r"ه\u200cی" + WB_R)

SLOP_CORE_TERMS = [
    "به‌طور یکپارچه",
    "به‌راحتی",
    "به‌سادگی",
    "شایان ذکر است",
    "قدرتمند",
    "تحول‌آفرین",
    "حیاتی",
]
SLOP_TSV = pathlib.Path(__file__).resolve().parent / "slop.tsv"


def _term_to_regex(term):
    """Compile a Persian slop phrase allowing space/ZWNJ variation and optional he-hamza."""
    esc = re.escape(term)
    esc = esc.replace(r"\ ", r"[\u0654]?[\s\u200c]+")
    esc = esc.replace("\u200c", r"[\s\u200c]?")
    return esc


def slop_pattern():
    """Union of the measured core list and evals/slop.tsv (term, category, swap)."""
    terms = list(SLOP_CORE_TERMS)
    if SLOP_TSV.exists():
        for line in SLOP_TSV.read_text(encoding="utf-8").splitlines():
            term = line.split("\t")[0].strip()
            if term and term not in terms:
                terms.append(term)
    terms.sort(key=len, reverse=True)
    alts = "|".join(_term_to_regex(t) for t in terms)
    return re.compile(WB_L + "(?:" + alts + ")" + WB_R)


SLOP = slop_pattern()
TRAILING_COND = re.compile(rf"(?:[ \t]+|\n){WB_L}(اگر|در[ \t]+صورتی[ \t]+که|چنانچه){WB_R}")
LEADING_COND = re.compile(
    rf"^(?:(?:حتی|همچنین|اما|پس|سپس|بنابراین|بله|خیر|نه|در\s+نتیجه|در\s+نهایت)(?:[،,]?\s+))?(?:حتی\s+)?(?:اگر|در\s+صورتی\s+که|چنانچه){WB_R}"
)
DASH = re.compile(
    r"—|(?<![\d\u06f0-\u06f9])–(?![\d\u06f0-\u06f9])"
    r"|(?<= )--(?= )|(?<=[^\s\d\u06f0-\u06f9]{2}) - (?=[^\s\d\u06f0-\u06f9]{2})"
)
SEMICOLON = re.compile(r"[;؛]")

ROTATION_SETS = [
    ("config-settings", re.compile(WB_L + r"(پیکربندی|تنظیمات|کانفیگ)(?:‌ها|های|ِ)?" + WB_R)),
    ("verify-confirm", re.compile(WB_L + r"(اطمینان\s+حاصل|صحت[\u200c ]?سنجی|ت[اأ]یید|چک)(?:ِ|‌ها)?" + WB_R)),
    ("error-fault", re.compile(WB_L + r"(خطا|ارور|ایراد|اشکال)(?:‌ها|های|ی|ِ)?" + WB_R)),
]

LIMITS = {"procedural": 20, "descriptive": 25}

ALL_CATEGORIES = (
    "sentence_over_limit",
    "colloquial",
    "bureaucratic_verb",
    "banned_modal",
    "hedging",
    "finglish_verb",
    "semicolon",
    "em_dash",
    "bad_abbrev",
    "orthography",
    "slop_word",
    "trailing_condition",
    "synonym_rotation",
    "preferred_term",
)

DEFAULT_SEVERITY = {
    "sentence_over_limit": "warning",
    "hedging": "warning",
    "synonym_rotation": "warning",
    "trailing_condition": "warning",
    "colloquial": "error",
    "bureaucratic_verb": "error",
    "banned_modal": "error",
    "finglish_verb": "error",
    "semicolon": "error",
    "em_dash": "error",
    "bad_abbrev": "error",
    "orthography": "error",
    "slop_word": "error",
    "preferred_term": "error",
}

CONFIG_FILENAME = ".simple-persian.json"
VALID_SEVERITIES = ("error", "warning", "off")


def _normalize_term(term):
    """Normalize whitespace, Arabic ي/ك, and ASCII case for config term matching."""
    cleaned = re.sub(r"\s+", " ", normalize_persian(str(term)).strip())
    return cleaned.casefold()


def find_config(start_path):
    """Walk up from start_path to locate the nearest .simple-persian.json file."""
    p = pathlib.Path(start_path).expanduser().resolve()
    start_dir = p if p.is_dir() else p.parent
    for directory in (start_dir, *start_dir.parents):
        candidate = directory / CONFIG_FILENAME
        if candidate.is_file():
            return candidate
    return None


def load_config(path):
    """Load and validate a .simple-persian.json project override config."""
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Config must be a JSON object: {path}")

    limits = {}
    if "limits" in raw:
        if not isinstance(raw["limits"], dict):
            raise ValueError("config 'limits' must be an object")
        for key, val in raw["limits"].items():
            if key not in LIMITS:
                raise ValueError(f"unknown limit type {key!r}")
            if isinstance(val, bool) or not isinstance(val, int) or val <= 0:
                raise ValueError(f"limit for {key!r} must be a positive integer")
            limits[key] = val

    approved_terms = []
    if "approved_terms" in raw:
        if not isinstance(raw["approved_terms"], list):
            raise ValueError("config 'approved_terms' must be a list of strings")
        approved_terms = [str(t).strip() for t in raw["approved_terms"] if str(t).strip()]

    preferred_terms = {}
    if "preferred_terms" in raw:
        if not isinstance(raw["preferred_terms"], dict):
            raise ValueError("config 'preferred_terms' must be an object")
        for bad, good in raw["preferred_terms"].items():
            b, g = str(bad).strip(), str(good).strip()
            if b and g:
                preferred_terms[b] = g

    allow_words = []
    if "allow_words" in raw:
        if not isinstance(raw["allow_words"], list):
            raise ValueError("config 'allow_words' must be a list of strings")
        allow_words = [str(w).strip() for w in raw["allow_words"] if str(w).strip()]

    severities = {}
    if "severities" in raw:
        if not isinstance(raw["severities"], dict):
            raise ValueError("config 'severities' must be an object")
        for cat, sev in raw["severities"].items():
            if cat not in ALL_CATEGORIES:
                raise ValueError(f"unknown severity category {cat!r}")
            if sev not in VALID_SEVERITIES:
                raise ValueError(f"invalid severity {sev!r} for {cat!r} (expected {VALID_SEVERITIES})")
            severities[cat] = sev

    return {
        "limits": limits,
        "approved_terms": approved_terms,
        "preferred_terms": preferred_terms,
        "allow_words": allow_words,
        "severities": severities,
    }


def _term_pattern(term):
    """Build a boundary-aware regex for a Persian or ASCII config term."""
    norm = normalize_persian(term.strip())
    if PERSIAN_LETTER.search(norm):
        return re.compile(WB_L + _term_to_regex(norm) + WB_R)
    return re.compile(r"(?<![A-Za-z0-9_])" + re.escape(norm) + r"(?![A-Za-z0-9_])", re.I)


def _preferred_term_pattern(term):
    """Match a preferred term and common Persian inflection suffixes on single Persian words."""
    norm = normalize_persian(term.strip())
    if PERSIAN_LETTER.search(norm):
        if len(norm.split()) == 1 and not norm.endswith(("ها", "های", "هایی")):
            return re.compile(WB_L + _term_to_regex(norm) + r"(?:\u200c?ها(?:ی|یی)?|ی|\u0650)?" + WB_R)
        return re.compile(WB_L + _term_to_regex(norm) + WB_R)
    return re.compile(r"(?<![A-Za-z0-9_])" + re.escape(norm) + r"(?![A-Za-z0-9_])", re.I)


def _approved_terms_regex(terms):
    """Compile a single regex matching any multi-word approved term longest-first."""
    multi = sorted({t.strip() for t in terms if len(t.split()) > 1}, key=len, reverse=True)
    if not multi:
        return None
    parts = []
    for term in multi:
        norm = normalize_persian(term)
        if PERSIAN_LETTER.search(norm):
            parts.append(WB_L + _term_to_regex(norm) + WB_R)
        else:
            parts.append(r"(?<![A-Za-z0-9_])" + re.escape(norm) + r"(?![A-Za-z0-9_])")
    return re.compile("|".join(parts), re.I)


def _count_sentence_words(sentence, approved_rx=None):
    """Count words in a sentence, treating multi-word approved terms as one word."""
    s = approved_rx.sub("APPROVEDTERM", sentence) if approved_rx is not None else sentence
    return len(s.split())


def normalize_persian(text):
    """Normalize Arabic ي/ك to Persian ی/ک (1-to-1 length preserving)."""
    return text.replace("\u064a", "\u06cc").replace("\u0643", "\u06a9")


HTML_BLOCK_DROP = re.compile(
    r"<!--[\s\S]*?-->"
    r"|<(head|style|script|noscript|template|svg|pre|h[1-6]|summary)\b[^>]*>[\s\S]*?</\1\s*>",
    re.I,
)
HTML_CODE = re.compile(r"<code\b[^>]*>[\s\S]*?</code\s*>", re.I)
HTML_INLINE_TAG = re.compile(
    r"</?(?:strong|em|b|i|u|s|span|a|mark|small|sub|sup|abbr|cite|q|del|ins|kbd|samp|var|time|label|bdi|bdo)\b[^>]*>",
    re.I,
)
HTML_BLOCK_END = re.compile(
    r"([^\s.!؟?:])[ \t]*(?:</(?:p|li|div|td|th|tr|dt|dd|blockquote|figcaption|caption|section|article|header|footer|aside|main)\s*>|<(?:br|hr)\b[^>]*/?>)",
    re.I,
)
HTML_KNOWN_TAG = re.compile(
    r"</?(?:!DOCTYPE|html|body|title|meta|link|div|p|ul|ol|li|dl|dt|dd|details|blockquote|figure|figcaption|section|article|header|footer|aside|main|nav|table|thead|tbody|tfoot|tr|td|th|caption|colgroup|col|img|hr|br|form|fieldset|legend|button|input|select|option|textarea|iframe)\b[^>]*>",
    re.I,
)


def _strip_html(text):
    """Strip HTML blocks, tags, and entities while preserving exact line counts and sentence boundaries."""
    if "<" not in text:
        return text
    has_html = bool(
        HTML_BLOCK_DROP.search(text)
        or HTML_CODE.search(text)
        or HTML_INLINE_TAG.search(text)
        or HTML_KNOWN_TAG.search(text)
    )
    if not has_html:
        return text
    text = HTML_BLOCK_DROP.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    text = HTML_CODE.sub(lambda m: " CODESPAN " + ("\n" * m.group(0).count("\n")), text)
    text = HTML_INLINE_TAG.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    text = HTML_BLOCK_END.sub(lambda m: m.group(1) + ". " + ("\n" * m.group(0).count("\n")), text)
    text = HTML_KNOWN_TAG.sub(lambda m: " " + ("\n" * m.group(0).count("\n")), text)
    return html.unescape(text)


def strip_code(text):
    """Strip frontmatter, code blocks, inline code, HTML blocks/tags, headings, URLs, and table formatting while preserving line count."""
    text = text.replace("\r\n", "\n")
    text = re.sub(r"\A---\n[\s\S]*?\n---(?:\n|$)", lambda m: "\n" * m.group(0).count("\n"), text)
    text = re.sub(r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    text = re.sub(r"`[^`\n]+`", " CODESPAN ", text)
    text = _strip_html(text)
    text = re.sub(r"^#+\s.*$", " ", text, flags=re.M)
    text = re.sub(r"https?://[^\s)\]>]+", " URL ", text)
    text = re.sub(r"^\s*\|[\s:|-]+\|\s*$", " ", text, flags=re.M)
    text = re.sub(
        r"^\s*\|(.*)\|\s*$",
        lambda m: ". ".join(c.strip() for c in m.group(1).split("|") if c.strip()) + ". ",
        text,
        flags=re.M,
    )
    return text


def has_persian(text, min_chars=15):
    """Return True if prose (outside code and headings) has at least min_chars Persian letters."""
    prose = strip_code(text)
    return len(PERSIAN_LETTER.findall(prose)) >= min_chars


def sentences(text):
    """Split prose into sentence units, keeping list items as independent sentences."""
    text = re.sub(
        r"^\s*([-*]|(?:\d+|[\u06f0-\u06f9]+)\.)\s+(.*?)([.!؟?:])?\s*$",
        lambda m: m.group(2) + (m.group(3) or ".") + " ",
        text,
        flags=re.M,
    )
    parts = re.split(r"(?<=[.!؟?:])\s+|(?<=:\*\*)\s+", text)
    return [p.strip() for p in parts if len(p.strip().split()) >= 2]


def _normalize_stem(label, raw):
    stem = re.sub(r"\s+", " ", raw.strip())
    if label == "verify-confirm":
        stem = stem.replace("أ", "ا").replace("\u200c", " ")
    return stem


def _analyze(text, text_type, config=None):
    cfg = config or {}
    eff_limits = {**LIMITS, **cfg.get("limits", {})}
    eff_severity = {**DEFAULT_SEVERITY, **cfg.get("severities", {})}
    approved_terms = cfg.get("approved_terms", [])
    approved_norm = {_normalize_term(t) for t in approved_terms}
    allow_set = approved_norm | {_normalize_term(w) for w in cfg.get("allow_words", [])}
    approved_rx = _approved_terms_regex(approved_terms)

    raw_body = strip_code(text)
    body = normalize_persian(raw_body)
    sents = sentences(body)
    limit = eff_limits[text_type]
    hits = []

    def add(category, m, snippet=None):
        sev = eff_severity[category]
        if sev == "off":
            return
        line = body.count("\n", 0, m.start()) + 1
        hits.append({"category": category, "severity": sev, "text": (snippet or m.group(0)).strip(), "line": line})

    def locate(sentence, search_from):
        start = body.find(sentence, search_from)
        if start == -1 and sentence.endswith("."):
            start = body.find(sentence[:-1], search_from)
        return start if start != -1 else search_from

    def add_sentence(category, sentence, start):
        sev = eff_severity[category]
        if sev == "off":
            return
        line = body.count("\n", 0, start) + 1
        text_out = sentence if len(sentence) <= 80 else sentence[:80] + "…"
        hits.append({"category": category, "severity": sev, "text": text_out, "line": line})

    pos = 0
    lengths = []
    for s in sents:
        pos = locate(s, pos)
        n = _count_sentence_words(s, approved_rx)
        lengths.append(n)
        if n > limit:
            add_sentence("sentence_over_limit", s, pos)
        m = TRAILING_COND.search(s)
        if m:
            line_start = s.rfind("\n", 0, m.start()) + 1
            if m.start() - line_start >= 4 and not LEADING_COND.match(s):
                add_sentence("trailing_condition", s, pos)
        pos += max(len(s), 1)

    for m in COLLOQUIAL.finditer(body):
        add("colloquial", m)
    for m in BUREAUCRATIC_VERB.finditer(body):
        if _normalize_term(m.group(0)) not in allow_set:
            add("bureaucratic_verb", m)
    for m in BANNED_MODAL.finditer(body):
        if _normalize_term(m.group(0)) not in allow_set:
            add("banned_modal", m)
    for m in HEDGING.finditer(body):
        if _normalize_term(m.group(0)) not in allow_set:
            add("hedging", m)
    for m in FINGLISH_VERB.finditer(body):
        if _normalize_term(m.group(0)) not in allow_set:
            add("finglish_verb", m)
    for m in SEMICOLON.finditer(body):
        add("semicolon", m)
    for m in DASH.finditer(body):
        add("em_dash", m)
    for m in BAD_ABBREV_LATIN.finditer(body):
        add("bad_abbrev", m)
    for m in BAD_ABBREV_FA.finditer(body):
        add("bad_abbrev", m)
    for m in ARABIC_CHAR.finditer(raw_body):
        add("orthography", m)
    for m in LATIN_PUNCT.finditer(body):
        add("orthography", m)
    for m in BROKEN_MI.finditer(body):
        add("orthography", m)
    for m in BROKEN_HA.finditer(body):
        add("orthography", m)
    for m in BROKEN_BE_ADV.finditer(body):
        if _normalize_term(m.group(0)) not in allow_set:
            add("orthography", m)
    for m in BROKEN_JABEJAYI.finditer(body):
        if _normalize_term(m.group(0)) not in allow_set:
            add("orthography", m)
    for m in BROKEN_HE_YE.finditer(body):
        add("orthography", m)
    for m in SLOP.finditer(body):
        if _normalize_term(m.group(0)) not in allow_set:
            add("slop_word", m)
    for name, rx in ROTATION_SETS:
        seen = {}
        for m in rx.finditer(body):
            stem = _normalize_stem(name, m.group(1))
            if _normalize_term(stem) in approved_norm or _normalize_term(m.group(0)) in approved_norm:
                continue
            seen.setdefault(stem, m)
        for m in list(seen.values())[1:]:
            add("synonym_rotation", m, f"{m.group(0)} ({name})")
    pref_spans = []
    for bad, good in sorted(cfg.get("preferred_terms", {}).items(), key=lambda kv: len(kv[0]), reverse=True):
        if _normalize_term(bad) in approved_norm:
            continue
        rx = _preferred_term_pattern(bad)
        for m in rx.finditer(body):
            s_idx, e_idx = m.start(), m.end()
            if any(not (e_idx <= ps or s_idx >= pe) for ps, pe in pref_spans):
                continue
            pref_spans.append((s_idx, e_idx))
            add("preferred_term", m, f"{m.group(0)} -> {good}")

    hits.sort(key=lambda h: h["line"])
    counts = {cat: 0 for cat in ALL_CATEGORIES}
    for h in hits:
        counts[h["category"]] += 1
    words = max(1, len(body.split()))
    return hits, counts, words, sents, lengths


def lint_detail(text, text_type, config=None):
    """Return every violation hit with category, severity, matched text, and 1-based line number."""
    hits, _, _, _, _ = _analyze(text, text_type, config=config)
    return hits


def lint(text, text_type, config=None):
    """Return summary violation counts, severities, and metrics for prose."""
    hits, counts, words, sents, lengths = _analyze(text, text_type, config=config)
    total = sum(counts.values())
    errors_total = sum(1 for h in hits if h["severity"] == "error")
    warnings_total = sum(1 for h in hits if h["severity"] == "warning")
    return {
        "type": text_type,
        "words": words,
        "sentences": len(sents),
        "mean_sentence_words": round(sum(lengths) / max(1, len(lengths)), 1),
        "longest_sentence_words": max(lengths, default=0),
        "violations": counts,
        "violations_total": total,
        "errors_total": errors_total,
        "warnings_total": warnings_total,
        "violations_per_100w": round(100.0 * total / words, 2),
    }


BOLD = re.compile(r"\*\*[^*\n]+\*\*")
HEADER = re.compile(r"^#{1,6}\s", re.M)
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)]|[\u06f0-\u06f9]+[.)])\s", re.M)


def reader_check(text):
    """Count visible defects in a Persian chat reply.

    `sentences` is reported for reference and is not part of `visible_total`.
    """
    text = text.replace("\r\n", "\n")
    prose = re.sub(r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    prose = re.sub(r"`[^`\n]+`", " CODESPAN ", prose)
    prose_no_md = re.sub(r"^\s*(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|[\u06f0-\u06f9]+[.)]\s|\|)", "", prose, flags=re.M)
    prose_no_md = re.sub(r"^\s*[\s:|-]+$", "", prose_no_md, flags=re.M)
    sents = [p for p in re.split(r"(?<=[.!؟?])[\"')\]]*\s+|\n+", prose_no_md) if len(p.strip().split()) >= 2]
    norm_prose = normalize_persian(prose)
    counts = {
        "sentences": len(sents),
        "em_dash": len(DASH.findall(prose)),
        "bold_spans": len(BOLD.findall(prose)),
        "headers": len(HEADER.findall(prose)),
        "bullets": len(BULLET.findall(prose)),
        "colloquial": len(COLLOQUIAL.findall(norm_prose)),
    }
    words = max(1, len(prose_no_md.split()))
    visible = counts["em_dash"] + counts["bold_spans"] + counts["headers"] + counts["bullets"]
    return {"type": "reply", "words": words, "counts": counts, "visible_total": visible}


SLOP_FIXTURE = """با استفاده از سازوکار قدرتمند و تحول‌آفرین ما، تلاش‌های ناموفق به صورت خودکار دوباره اجرا می‌گردد، به طوری که این فرآیند توسط تیم ما به طور یکپارچه طراحی شده است تا همه خطاها را به‌خوبی مدیریت کند و با سرعت بالا و قابلیت‌های فراوان در تمام محیط‌های عملیاتی و تولیدی بدون هیچ وقفه‌ای اجرا شود.
بهتر است شما تنظیمات را چک کنید؛ همچنین میشه گفت ممکن است کانفیگِ زمان انتظار را ببینید، و غیره.
در صورتی که این مشکل ادامه داشت با پشتیبانی تماس بگیرید. با پشتیبانی تماس بگیرید اگر خطا ادامه داشت.
این يك خطای ساده است, و می شود آن را دید؟"""

CLEAN_FIXTURE = """سامانه بارگذاری ناموفق را دوباره اجرا می‌کند. این فرایند داده‌ها را درست نگه می‌دارد.

اگر خطا ادامه پیدا کرد، مطمئن شوید که گذرواژه درست است. سپس با پشتیبانی تماس بگیرید."""

ORTHO_FIXTURE = """این متن دارای ي عربی و ك عربی است.
در اینجا ویرگول لاتین, و علامت سوال لاتین? دیده می شود.
"""

DASH_FIXTURE = """استقرار شکست خورد — دیسک پر بود.
بارگذاری شکست خورد -- توکن منقضی شد.
تلاش دوباره شکست خورد - درگاه بسته بود.
از --force در محیط اصلی استفاده نکنید.
بازه 5 - 10 دقیقه است.
بازه ۵–۱۰ دقیقه و فصل 2024–2025 است.
روی تخته x - y = z بنویسید.
از پرچم `--config sqlpipe.yaml` استفاده کنید.
درپوش را بردارید:
   -   چهار پیچ را شل کنید.
"""

TABLE_FIXTURE = """\
| ستون اول | ستون دوم | ستون سوم |
|----------|----------|----------|
| متن کوتاه در خانه اول جدول برای بررسی دقیق | متن کوتاه در خانه دوم جدول | خانه سوم |
| داده بیشتر در این ردیف از جدول | داده دیگر در اینجا | مقدار پایانی |
"""

LIST_FIXTURE = """\
موردهای زیر در دسترس هستند:

- مورد نخست بدون نقطه در پایان خط اول
- مورد دوم بدون نقطه در پایان خط دوم
- مورد سوم بدون نقطه در پایان خط سوم

جمله بعدی متن است.
"""

CODEBLOCK_LINE_FIXTURE = """\
```python
def run():
    # می شود
    return 1
```
شما باید این فایل را بررسی نمایید.
"""

LABEL_LIST_FIXTURE = """\
**سرویس انجام می‌دهد:**

- احراز هویت کاربر و مدیریت نشست فعال در حافظه کوتاه
- بررسی دسترسی‌های خواندن و نوشتن برای هر مخزن داده
- ثبت رویدادهای خطا در فایل گزارش روزانه سرور
"""

YAML_FRONTMATTER_FIXTURE = """\
---
name: sample
description: short sentences, ی/ک, Persian; test
---
این جمله نخست است.
شما باید این فایل را بررسی نمایید.
"""

LONG_BULLET_LINE_FIXTURE = """\
موردهای زیر را بررسی کنید:

- مورد اول کوتاه است
- این مورد دوم بدون نقطه پایان نوشته شده است و عمداً بیش از بیست واژه دارد تا بررسی کنیم که شماره خط درست برگردانده می‌شود یا نه
"""

REPLY_FIXTURE = """**بله** — وضعیت بد است.

## چرا
- تاخیر بالا می‌رود.
- کاربرها منتظر می‌مانند.

اکنون آن را بررسی کنین. سپس مقیاس بدهید."""

HTML_FIXTURE = """<!-- نظر موقت؛ نباید شمرده شود -->
<style>
.box { color: red; font-size: 14px; }
</style>
<details>
<summary>خلاصه — عنوان</summary>
<h2>عنوان بخش — آزمایشی</h2>
<p>این متن از <strong>نام</strong> &amp; مقدار <code dir="ltr">kubectl get nodes; echo ok</code> استفاده می‌کند.</p>
<ul>
<li>مورد یکم کوتاه است</li>
<li>مورد دوم هم کوتاه است</li>
<li>مورد سوم هم کوتاه است</li>
<li>مورد چهارم کوتاه نیست چون باید همه چیز درست بماند</li>
</ul>
<pre dir="ltr">
kubectl get pods;
# می شود
</pre>
<p>این فایل را بررسی نمایید.</p>
</details>
<script>
const msg = "شما باید این را چک کنید؛";
</script>
"""


def self_test():
    slop = lint(SLOP_FIXTURE, "procedural")
    clean = lint(CLEAN_FIXTURE, "procedural")
    dashes = lint(DASH_FIXTURE, "procedural")
    ortho = lint(ORTHO_FIXTURE, "descriptive")

    assert slop["violations"]["sentence_over_limit"] >= 1, slop
    assert slop["violations"]["colloquial"] >= 1, slop
    assert slop["violations"]["bureaucratic_verb"] >= 1, slop
    assert slop["violations"]["banned_modal"] >= 1, slop
    assert slop["violations"]["hedging"] >= 1, slop
    assert slop["violations"]["finglish_verb"] >= 1, slop
    assert slop["violations"]["semicolon"] == 1, slop
    assert slop["violations"]["bad_abbrev"] >= 1, slop
    assert slop["violations"]["orthography"] >= 3, slop
    assert slop["violations"]["slop_word"] >= 3, slop
    assert slop["violations"]["trailing_condition"] >= 1, slop
    assert slop["violations"]["synonym_rotation"] >= 1, slop
    assert slop["errors_total"] + slop["warnings_total"] == slop["violations_total"], slop
    assert clean["violations_total"] == 0, clean
    assert clean["errors_total"] == 0 and clean["warnings_total"] == 0, clean

    assert ortho["violations"]["orthography"] == 5, ortho
    assert dashes["violations"]["em_dash"] == 3, dashes

    r = reader_check(REPLY_FIXTURE)["counts"]
    assert (r["sentences"], r["em_dash"], r["bold_spans"], r["headers"], r["bullets"], r["colloquial"]) == (5, 1, 1, 1, 2, 1), r
    assert reader_check("بله. وضعیت بد است چون تاخیر بالا می‌رود. اکنون مقیاس بدهید.")["visible_total"] == 0

    tricky = "او گفت \"توقف کن.\" سپس خراب شد.\n\n```\n# عنوان نیست\n**ضخیم نیست**\n- فهرست نیست\n```\n"
    t = reader_check(tricky)["counts"]
    assert (t["sentences"], t["headers"], t["bold_spans"], t["bullets"]) == (2, 0, 0, 0), t

    cell = lint("| ستون | مقدار |\n|---|---|\n| بهتر است سرویس را اجرا کنید | درست |\n", "descriptive")["violations"]
    assert cell["banned_modal"] == 1 and cell["sentence_over_limit"] == 0, cell

    assert sentences("- پیچ‌ها را شل کنید.\n- سپس ادامه بدهید") == ["پیچ‌ها را شل کنید.", "سپس ادامه بدهید."]
    assert lint(TABLE_FIXTURE, "descriptive")["violations"]["sentence_over_limit"] == 0
    assert lint(LIST_FIXTURE, "descriptive")["violations"]["sentence_over_limit"] == 0
    assert lint(LABEL_LIST_FIXTURE, "descriptive")["violations"]["sentence_over_limit"] == 0

    long_prose = "واژه " * 30
    assert lint(long_prose, "descriptive")["violations"]["sentence_over_limit"] >= 1

    assert lint("بله، اگر فایل وجود دارد، آن را بخوانید. همچنین اگر خطا ادامه پیدا کرد، گزارش را بخوانید.", "descriptive")["violations"]["trailing_condition"] == 0
    assert lint("ابزار گواهی را تایید نمی‌کند. مطمئن شوید که فایل درست است.", "descriptive")["violations"]["synonym_rotation"] == 0
    assert lint("این فایل ها را بخوانید.", "descriptive")["violations"]["orthography"] == 1
    assert lint("هاست سرور را بررسی کنید.", "descriptive")["violations"]["orthography"] == 0
    assert lint("این متن به صورت دقیق و به عنوان نمونه با جابجایی و نتیجه‌ی خوب است.", "descriptive")["violations"]["orthography"] == 4
    assert lint("این متن به‌صورت دقیق و به‌عنوان نمونه با جابه‌جایی و نتیجهٔ خوب است.", "descriptive")["violations"]["orthography"] == 0

    assert has_persian("این یک متن فارسی است برای آزمایش.")
    assert not has_persian("This is pure English markdown without Persian prose.")
    assert not has_persian("# فقط یک عنوان\n\nThis body is English.")

    # Line number must remain exact after a multi-line fenced code block or YAML frontmatter.
    cb_detail = lint_detail(CODEBLOCK_LINE_FIXTURE, "descriptive")
    assert len(cb_detail) == 1 and cb_detail[0]["line"] == 6 and cb_detail[0]["category"] == "bureaucratic_verb", cb_detail

    fm_detail = lint_detail(YAML_FRONTMATTER_FIXTURE, "descriptive")
    assert len(fm_detail) == 1 and fm_detail[0]["line"] == 6 and fm_detail[0]["category"] == "bureaucratic_verb", fm_detail

    # A long bullet item without a trailing period must report its own line number.
    bl_detail = lint_detail(LONG_BULLET_LINE_FIXTURE, "procedural")
    assert len(bl_detail) == 1 and bl_detail[0]["line"] == 4 and bl_detail[0]["category"] == "sentence_over_limit", bl_detail

    # Exact parity between lint_detail and lint counts & severities.
    detail = lint_detail(SLOP_FIXTURE, "procedural")
    assert len(detail) == slop["violations_total"], (len(detail), slop["violations_total"])
    assert all(h["line"] >= 1 and h["text"] and h["severity"] in ("error", "warning") for h in detail), detail
    detail_counts = Counter(h["category"] for h in detail)
    assert detail_counts == {k: v for k, v in slop["violations"].items() if v}, (detail_counts, slop["violations"])
    assert sum(1 for h in detail if h["severity"] == "error") == slop["errors_total"], slop
    assert sum(1 for h in detail if h["severity"] == "warning") == slop["warnings_total"], slop

    # Hedging and trailing_condition are warnings; weak directives stay errors.
    hedge_only = lint("این تغییر ممکن است اتصال‌های فعال را قطع کند.", "descriptive")
    assert hedge_only["violations"]["hedging"] == 1, hedge_only
    assert hedge_only["warnings_total"] == 1 and hedge_only["errors_total"] == 0, hedge_only
    trail_only = lint("گزارش را بخوانید اگر خطا ادامه داشت.", "procedural")
    assert trail_only["violations"]["trailing_condition"] == 1, trail_only
    assert trail_only["warnings_total"] == 1 and trail_only["errors_total"] == 0, trail_only
    directive = lint("بهتر است مسیر را بررسی کنید.", "procedural")
    assert directive["violations"]["banned_modal"] == 1 and directive["errors_total"] == 1, directive

    # Project-level config: approved_terms, preferred_terms, allow_words, limits, severities, and find_config.
    net_cfg = {
        "limits": {"procedural": 22},
        "approved_terms": ["Route Reflector", "Route Distinguisher", "BGP", "Next Hop"],
        "preferred_terms": {"دیتابیس": "پایگاه‌داده", "کانفیگ": "پیکربندی"},
        "allow_words": ["ممکن است"],
        "severities": {"synonym_rotation": "off"},
    }
    net_doc = "اگر Route Reflector و Route Distinguisher و Next Hop در BGP آماده باشند، پیکربندی را اعمال کنید."
    assert lint(net_doc, "procedural", config=net_cfg)["violations_total"] == 0, lint_detail(net_doc, "procedural", config=net_cfg)

    # Multi-word approved_terms count as 1 word each when checking sentence length.
    long_net = "در " + " ".join(["Route Reflector"] * 18) + " فعال است."
    assert lint(long_net, "procedural")["violations"]["sentence_over_limit"] == 1
    assert lint(long_net, "procedural", config=net_cfg)["violations"]["sentence_over_limit"] == 0

    pref_hit = lint_detail("ابتدا دیتابیس را بخوانید و کانفیگ را بسازید.", "procedural", config=net_cfg)
    assert [h["category"] for h in pref_hit].count("preferred_term") == 2, pref_hit
    assert all(h["severity"] == "error" and "->" in h["text"] for h in pref_hit if h["category"] == "preferred_term"), pref_hit

    inflect_hits = lint_detail("پکت، پکت‌ها، پکت‌های مسیر و یک پکتی رسید.", "descriptive", config={"preferred_terms": {"پکت": "بسته"}})
    assert [h["text"] for h in inflect_hits] == ["پکت -> بسته", "پکت‌ها -> بسته", "پکت‌های -> بسته", "پکتی -> بسته"], inflect_hits
    plural_override = lint_detail("همهٔ پکت‌ها با سرعت رسیدند.", "descriptive", config={"preferred_terms": {"پکت": "بسته", "پکت‌ها": "بسته‌ها"}})
    assert [h["text"] for h in plural_override] == ["پکت‌ها -> بسته‌ها"], plural_override

    hedge_allowed = lint("این تغییر ممکن است جلسه را قطع کند.", "descriptive", config=net_cfg)
    assert hedge_allowed["violations_total"] == 0, hedge_allowed

    rot_off = lint("ابتدا خطا را ببینید و سپس ارور بعدی را ثبت کنید.", "descriptive", config={"severities": {"synonym_rotation": "off", "finglish_verb": "off"}})
    assert rot_off["violations_total"] == 0, rot_off

    with tempfile.TemporaryDirectory() as tmpdir:
        root_dir = pathlib.Path(tmpdir)
        nested = root_dir / "docs" / "net"
        nested.mkdir(parents=True)
        cfg_file = root_dir / CONFIG_FILENAME
        cfg_file.write_text(json.dumps(net_cfg, ensure_ascii=False), encoding="utf-8")
        doc_file = nested / "bgp.md"
        doc_file.write_text(net_doc, encoding="utf-8")
        found = find_config(doc_file)
        assert found == cfg_file.resolve(), (found, cfg_file)
        loaded = load_config(found)
        assert loaded["limits"]["procedural"] == 22 and "Route Reflector" in loaded["approved_terms"], loaded

    html_rep = lint(HTML_FIXTURE, "procedural")
    html_detail = lint_detail(HTML_FIXTURE, "procedural")
    assert html_rep["violations"]["semicolon"] == 0, html_rep
    assert html_rep["violations"]["em_dash"] == 0, html_rep
    assert html_rep["violations"]["sentence_over_limit"] == 0, html_rep
    assert html_rep["violations"]["orthography"] == 0, html_rep
    assert len(html_detail) == 1 and html_detail[0]["line"] == 19 and html_detail[0]["category"] == "bureaucratic_verb", html_detail
    md_placeholder = "آدرس <ip> و مقدار <token> را بنویسید."
    assert "<ip>" in strip_code(md_placeholder) and "<token>" in strip_code(md_placeholder), strip_code(md_placeholder)

    print("self-test OK:", slop["violations_total"], "violations in slop fixture, 0 in clean")


USAGE = (
    "usage: sp_lint.py [--type procedural|descriptive|reply] "
    "[--config PATH | --no-config] [--gate | --strict-gate] [--detail] (FILE|-) | --self-test"
)


def main():
    args = sys.argv[1:]
    if "--self-test" in args:
        self_test()
        return 0
    gate = "--gate" in args
    if gate:
        args.remove("--gate")
    strict_gate = "--strict-gate" in args
    if strict_gate:
        args.remove("--strict-gate")
    no_config = "--no-config" in args
    if no_config:
        args.remove("--no-config")
    config_path = None
    if "--config" in args:
        i = args.index("--config")
        if i + 1 >= len(args):
            sys.exit("missing value after --config\n" + USAGE)
        config_path = args[i + 1]
        del args[i : i + 2]
    show_detail = "--detail" in args
    if show_detail:
        args.remove("--detail")
    text_type = "descriptive"
    if "--type" in args:
        i = args.index("--type")
        if i + 1 >= len(args):
            sys.exit("missing value after --type\n" + USAGE)
        text_type = args[i + 1]
        del args[i : i + 2]
    if text_type != "reply" and text_type not in LIMITS:
        sys.exit(f"unknown --type {text_type!r} (expected procedural, descriptive, or reply)\n{USAGE}")
    if len(args) != 1:
        sys.exit(USAGE)
    src = args[0]
    cfg = None
    if config_path is not None:
        try:
            cfg = load_config(config_path)
        except (OSError, json.JSONDecodeError, ValueError) as err:
            sys.exit(f"invalid --config {config_path}: {err}")
    elif not no_config and src != "-":
        discovered = find_config(src)
        if discovered is not None:
            try:
                cfg = load_config(discovered)
            except (OSError, json.JSONDecodeError, ValueError) as err:
                sys.exit(f"invalid {discovered}: {err}")
    if src == "-":
        text = sys.stdin.read()
    else:
        try:
            with open(src, encoding="utf-8") as fh:
                text = fh.read()
        except OSError as err:
            sys.exit(str(err))
    if text_type == "reply":
        report = reader_check(text)
    else:
        report = lint(text, text_type, config=cfg)
        if show_detail:
            report["hits"] = lint_detail(text, text_type, config=cfg)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if text_type == "reply":
        return 1 if (gate or strict_gate) and report["visible_total"] else 0
    if strict_gate and report["violations_total"]:
        return 1
    if gate and report["errors_total"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
