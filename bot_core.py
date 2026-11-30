"""Core search logic for Baccalaurea Plus question bank bot."""
from __future__ import annotations
import json, re, unicodedata
from difflib import SequenceMatcher
from pathlib import Path

ARABIC_DIACRITICS = re.compile(r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]')
TATWEEL = '\u0640'

def normalize(text: str) -> str:
    text = unicodedata.normalize('NFKC', str(text or '')).lower()
    text = ARABIC_DIACRITICS.sub('', text).replace(TATWEEL, '')
    text = text.translate(str.maketrans({'أ':'ا','إ':'ا','آ':'ا','ى':'ي','ؤ':'و','ئ':'ي'}))
    text = re.sub(r'[^\w\s]', ' ', text, flags=re.UNICODE)
    return ' '.join(text.split())

def load_bank(path: str | Path = 'bank_questions_answers.json') -> list[dict]:
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    items = data.get('items') if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise ValueError('بنية ملف البنك غير صحيحة: لم يتم العثور على قائمة items')
    valid = []
    for row in items:
        if isinstance(row, dict) and row.get('question') and row.get('answer'):
            valid.append({k: row.get(k, '') for k in ('id','level_id','level_title','lesson','question','answer')})
    if not valid:
        raise ValueError('ملف البنك لا يحتوي على أسئلة وإجابات صالحة')
    return valid

def score(query: str, question: str) -> float:
    q, candidate = normalize(query), normalize(question)
    if not q or not candidate: return 0.0
    if q == candidate: return 1.0
    seq = SequenceMatcher(None, q, candidate).ratio()
    q_tokens, c_tokens = set(q.split()), set(candidate.split())
    overlap = len(q_tokens & c_tokens) / max(1, len(q_tokens))
    # Exact substring is useful when the platform adds a short prefix/suffix.
    substring = 0.96 if (q in candidate or candidate in q) else 0.0
    return max(seq, 0.78 * seq + 0.22 * overlap, substring)

def search_bank(query: str, bank: list[dict], limit: int = 3) -> list[tuple[float, dict]]:
    ranked = [(score(query, row['question']), row) for row in bank]
    ranked.sort(key=lambda x: x[0], reverse=True)
    return ranked[:limit]
