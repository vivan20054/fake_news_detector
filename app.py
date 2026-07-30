from flask import Flask, request, jsonify, render_template
import re

app = Flask(__name__)

FAKE_KEYWORDS = [
    'BREAKING', 'SHOCKING', "YOU WON'T BELIEVE", 'SHARE BEFORE DELETED',
    "THEY DON'T WANT YOU TO KNOW", 'EXPOSED', 'BOMBSHELL', 'SECRET CURE',
    'CONSPIRACY', 'MIRACLE', 'DEEP STATE', 'ILLUMINATI', 'NWO', 'BANNED',
    'DELETED', 'WAKE UP', 'SHEEPLE', 'HOAX', 'SCAM ALERT', '100% PROOF',
    'UNDENIABLE', 'EXPLOSIVE', 'SCANDAL', 'COVER-UP', 'TRUTH REVEALED',
    'FAKE NEWS MEDIA', 'CENSORED'
]

CITATION_PATTERNS = [
    'according to', 'said', 'reported', 'study shows', 'research found',
    'data shows', 'experts say', 'officials stated', 'published in', 'cited',
    'quoted', 'source:', 'per', 'noted', 'confirmed'
]

CLICKBAIT_PATTERNS = [
    r"you won't believe", r"this will shock", r"must see", r"jaw-dropping",
    r"mind-blowing", r"what happens next", r"the truth about", r"they don't want",
    r"secret that", r"one weird trick", r"doctors hate", r"number \d+ will shock",
    r"click here", r"share now", r"going viral", r"BREAKING:", r"ALERT:",
    r"URGENT:", r"EXCLUSIVE:", r"REVEALED:"
]


def analyze_text(text):
    lower = text.lower()
    words = [w for w in text.split() if w]
    sentences = [s.strip() for s in re.split(r'[.!?]+', text) if len(s.strip()) > 5]
    word_count = len(words)

    # Emotional / sensational score
    emotional_hits = 0
    for kw in FAKE_KEYWORDS:
        emotional_hits += len(re.findall(re.escape(kw), text, re.IGNORECASE))
    emotional_ratio = min(emotional_hits / max(word_count / 20, 1), 1)
    emotional_score = round(100 - emotional_ratio * 80)

    # Citation / source credibility
    citation_count = sum(1 for p in CITATION_PATTERNS if p in lower)
    has_numbers = bool(re.search(r'\d+%|\$\d+|\d+ (million|billion|thousand)', text, re.IGNORECASE))
    has_quotes = bool(re.search(r'"[^"]{10,}"', text))
    source_score = min(round(citation_count * 12 + (10 if has_numbers else 0) + (15 if has_quotes else 0)), 100)

    # Clickbait score
    clickbait_hits = 0
    for p in CLICKBAIT_PATTERNS:
        try:
            if re.search(p, text, re.IGNORECASE):
                clickbait_hits += 1
        except Exception:
            pass
    all_caps_words = [w for w in words if len(w) > 3 and w == w.upper() and re.search(r'[A-Z]', w)]
    caps_ratio = len(all_caps_words) / max(word_count, 1)
    clickbait_score = max(0, round(100 - clickbait_hits * 18 - caps_ratio * 100))

    # Factual consistency
    avg_sent_len = word_count / max(len(sentences), 1)
    rhetoric_q = len(re.findall(r'\?', text))
    exclamations = len(re.findall(r'!', text))
    factual_score = max(20, min(100, round(
        65 + (15 if 8 < avg_sent_len < 35 else -10) - rhetoric_q * 5 - exclamations * 4
    )))

    # Writing quality
    has_paragraphs = '\n' in text
    length_ok = 60 <= word_count <= 800
    writing_score = min(100, round(
        55
        + (20 if length_ok else (-20 if word_count < 20 else 0))
        + (10 if has_paragraphs else 0)
        + (10 if len(sentences) > 2 else 0)
    ))

    # Overall weighted score
    overall = round(
        emotional_score * 0.25 + source_score * 0.30 +
        clickbait_score * 0.20 + factual_score * 0.15 + writing_score * 0.10
    )
    verdict = 'LIKELY REAL' if overall >= 70 else ('UNCERTAIN' if overall >= 40 else 'LIKELY FAKE')

    # Findings
    findings = []
    if emotional_hits > 0:
        found = [kw for kw in FAKE_KEYWORDS if re.search(re.escape(kw), text, re.IGNORECASE)]
        findings.append({'icon': '🚨', 'text': f'Contains {emotional_hits} sensational keyword(s): {", ".join(found[:3])}'})
    if citation_count >= 2:
        findings.append({'icon': '✅', 'text': f'{citation_count} credible citation pattern(s) detected'})
    if citation_count == 0:
        findings.append({'icon': '⚠️', 'text': 'No source citations or references found in the text'})
    if has_quotes:
        findings.append({'icon': '✅', 'text': 'Direct quotes found — suggests attributed reporting'})
    if caps_ratio > 0.1:
        findings.append({'icon': '🚨', 'text': f'High ALL-CAPS usage ({len(all_caps_words)} words) — common in sensationalist content'})
    if clickbait_hits > 0:
        findings.append({'icon': '⚠️', 'text': f'{clickbait_hits} clickbait phrase(s) detected'})
    if exclamations > 3:
        findings.append({'icon': '⚠️', 'text': f'Excessive exclamation marks ({exclamations}) — may indicate emotional manipulation'})
    if word_count < 50:
        findings.append({'icon': '⚠️', 'text': 'Very short article — insufficient content for full analysis'})
    if word_count > 200:
        findings.append({'icon': '✅', 'text': 'Article has substantial length — suggests thorough reporting'})
    if has_numbers:
        findings.append({'icon': '✅', 'text': 'Contains specific statistics or numerical data'})
    if not findings:
        findings.append({'icon': 'ℹ️', 'text': 'No strong signals detected — treat with general caution'})

    # Highlighted signals
    highlighted = []
    for kw in FAKE_KEYWORDS:
        try:
            for m in re.findall(re.escape(kw), text, re.IGNORECASE):
                if not any(h['word'] == m for h in highlighted):
                    highlighted.append({'word': m, 'type': 'danger'})
        except Exception:
            pass
    for p in CLICKBAIT_PATTERNS[:10]:
        try:
            for m in re.findall(p, text, re.IGNORECASE):
                if not any(h['word'] == m for h in highlighted):
                    highlighted.append({'word': m, 'type': 'warning'})
        except Exception:
            pass
    for p in CITATION_PATTERNS:
        if p in lower:
            highlighted.append({'word': p, 'type': 'good'})

    return {
        'overallScore': max(5, min(98, overall)),
        'verdict': verdict,
        'metrics': {
            'Emotional Language': emotional_score,
            'Source Credibility': source_score,
            'Factual Consistency': factual_score,
            'Clickbait Likelihood': clickbait_score,
            'Writing Quality': writing_score,
        },
        'findings': findings[:6],
        'highlighted': highlighted[:14],
    }


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/analyze', methods=['POST'])
def analyze():
    data = request.get_json()
    text = (data.get('text') or '').strip()
    if len(text) < 20:
        return jsonify({'error': 'Please provide at least 20 characters of text.'})
    return jsonify(analyze_text(text))


if __name__ == '__main__':
    print('🔍  TruthLens → http://localhost:5000')
    app.run(debug=True, port=5000)