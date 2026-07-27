import re
import nltk
import math
import os
import sys
import urllib.parse
import language_tool_python
import urllib.request
from deep_translator import GoogleTranslator
from nltk import text
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer
from sumy.summarizers.luhn import LuhnSummarizer
from deep_translator import GoogleTranslator
import urllib.request
import re


# Download required NLTK data 
for pkg in ['punkt', 'stopwords', 'punkt_tab']:
    try:
        nltk.download(pkg, quiet=True)
    except Exception:
        pass
# LanguageTool 
_grammar_tool = None

def _get_grammar_tool():
    global _grammar_tool
    if _grammar_tool is None:
        try:
            import language_tool_python
            _grammar_tool = language_tool_python.LanguageTool('en-US')
        except Exception as e:
            print(f"[GRAMMAR TOOL ERROR] {e}")
            _grammar_tool = False
    return _grammar_tool

def _is_online():
    try:
        urllib.request.urlopen('http://google.com', timeout=1)
        return True
    except:
        return False

def check_grammar(text: str, force_offline: bool = False) -> dict:
    if not text.strip():
        return {'error': 'Please Provide Text To Check.'}
    #ONLINE: LanguageTool Public API
    if not force_offline and _is_online():
        try:
            import requests
            response = requests.post(
                'https://api.languagetool.org/v2/check',
                data={'text': text, 'language': 'en-US'},
                timeout=10
            )
            data    = response.json()
            matches = data.get('matches', [])
            errors = []
            for m in matches:
                replacements = [r['value'] for r in m['replacements'][:4]]
                errors.append({
                    'message':     m['message'],
                    'context':     m['context']['text'],
                    'offset':      m['offset'],
                    'length':      m['length'],
                    'suggestions': replacements,
                    'category':    m['rule']['category']['name'],
                    'rule_id':     m['rule']['id'],
                })
            corrected    = text
            offset_shift = 0
            sorted_matches = sorted(matches, key=lambda x: x['offset'])

            for m in sorted_matches:
                replacements = [r['value'] for r in m['replacements'][:1]]
                if not replacements:
                    continue
                rule_id = m['rule']['id']
                if any(skip in rule_id for skip in ['SPELL', 'MORFOLOGIK', 'HUNSPELL', 'TYPO']):
                    continue
                offset    = m['offset'] + offset_shift
                length    = m['length']
                best      = replacements[0]
                corrected = corrected[:offset] + best + corrected[offset + length:]
                offset_shift += len(best) - length

            return {
                'success':     True,
                'original':    text,
                'corrected':   corrected,
                'errors':      errors,
                'error_count': len(errors),
                'has_errors':  len(errors) > 0,
            }

        except Exception:
            pass
    #OFFLINE: Local LanguageTool 
    tool = _get_grammar_tool()
    if tool:
        import language_tool_python
        try:
            matches = tool.check(text)
            corrected = language_tool_python.utils.correct(text, matches)
            errors = []
            for m in matches:
                errors.append({
                    'message': m.message,
                    'context': str(m.context),
                    'offset': m.offset,
                    'length': m.error_length,  
                    'suggestions': m.replacements[:3],
                    'category': str(m.category),
                    'rule_id': m.rule_id,     
                })
            return {
                'success': True,
                'mode': 'offline',
                'original': text,
                'corrected': corrected,
                'errors': errors,
                'error_count': len(errors),
                'has_errors': len(errors) > 0,
            }
        except Exception as e:
            print("OFFLINE ERROR:", e)
            return {
                'success': False,
                'error': str(e)
            }
        
#TRANSLATION
SUPPORTED_LANGUAGES = {
    'en':    'English',
    'ur':    'Urdu',
    'ar':    'Arabic',
    'fr':    'French',
    'es':    'Spanish',
    'de':    'German',
    'zh-CN': 'Chinese (Simplified)',
    'hi':    'Hindi',
    'pt':    'Portuguese',
    'ru':    'Russian',
    'ja':    'Japanese',
    'ko':    'Korean',
    'it':    'Italian',
    'tr':    'Turkish',
    'nl':    'Dutch',
    'fa':    'Persian',
    'sw':    'Swahili',
}
_EN_MY_NAME_IS_PATTERN = re.compile(
    r"^\s*my\s+name\s+is\s+([a-zA-Z][a-zA-Z\-\'\s]{0,40})\s*[\.!?]?\s*$",
    re.IGNORECASE,
)
_KNOWN_URDU_NAME_MAP = {
    'manan': 'منان',
}
def _latin_name_to_urdu(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z]", "", name).lower()
    if not cleaned:
        return ''
    if cleaned in _KNOWN_URDU_NAME_MAP:
        return _KNOWN_URDU_NAME_MAP[cleaned]
    # Lightweight fallback transliteration 
    digraphs = {
        'sh': 'ش', 'ch': 'چ', 'kh': 'خ', 'gh': 'غ', 'ph': 'ف',
        'th': 'ت', 'dh': 'د', 'zh': 'ژ', 'aa': 'ا', 'ee': 'ی',
        'oo': 'و', 'ai': 'ے', 'ei': 'ے', 'ou': 'و',
    }
    singles = {
        'a': '', 'e': '', 'i': '', 'o': '', 'u': '',
        'b': 'ب', 'c': 'ک', 'd': 'د', 'f': 'ف', 'g': 'گ',
        'h': 'ہ', 'j': 'ج', 'k': 'ک', 'l': 'ل', 'm': 'م',
        'n': 'ن', 'p': 'پ', 'q': 'ق', 'r': 'ر', 's': 'س',
        't': 'ت', 'v': 'و', 'w': 'و', 'x': 'کس', 'y': 'ی',
        'z': 'ز',
    }
    out = []
    i = 0
    while i < len(cleaned):
        pair = cleaned[i:i + 2]
        if len(pair) == 2 and pair in digraphs:
            out.append(digraphs[pair])
            i += 2
            continue
        out.append(singles.get(cleaned[i], ''))
        i += 1

    urdu = ''.join(out)
    return urdu if urdu else name
def _maybe_fix_name_sentence(original_text: str, translated_text: str, source_lang: str, target_lang: str) -> str:
    if target_lang != 'ur':
        return translated_text
    if source_lang not in ('auto', 'en'):
        return translated_text

    match = _EN_MY_NAME_IS_PATTERN.match(original_text)
    if not match:
        return translated_text

    name = match.group(1).strip()
    urdu_name = _latin_name_to_urdu(name)
    if not urdu_name:
        return translated_text
    return f'میرا نام {urdu_name} ہے'
def _split_text(text: str, max_len: int = 4500) -> list:
    words = text.split()
    chunks = []
    current_chunk = []
    current_length = 0
    for word in words:
        word_length = len(word) + 1  
        if current_length + word_length > max_len and current_chunk:
            chunks.append(' '.join(current_chunk))
            current_chunk = [word]
            current_length = word_length
        else:
            current_chunk.append(word)
            current_length += word_length
    
    if current_chunk:
        chunks.append(' '.join(current_chunk))
    return chunks
def translate_text(text: str, target_lang: str, source_lang: str = 'auto', force_offline: bool = False) -> dict:
    if not text.strip():
        return {'success': False, 'error': 'Please Provide Text To Translate.'}
    if target_lang not in SUPPORTED_LANGUAGES:
        return {'success': False, 'error': f'Language "{target_lang}" not supported.'}

    # ONLINE MODE: Google Translate
    if not force_offline and _is_online():
        try:
            chunks = _split_text(text, max_len=4500)
            translated_chunks = []
            for chunk in chunks:
                translator = GoogleTranslator(source=source_lang, target=target_lang)
                translated_chunks.append(translator.translate(chunk))

            translated = ' '.join(translated_chunks)
            return {
                'success':          True,
                'mode':             'online',
                'original':         text,
                'translated':       translated,
                'source_lang':      source_lang,
                'target_lang':      target_lang,
                'target_lang_name': SUPPORTED_LANGUAGES.get(target_lang, target_lang),
            }
        except Exception as e:
            return {'success': False, 'error': f'Online Translation Failed: {str(e)}'}

    # OFFLINE MODE: Argos Translate
    else:
        import types
        mock_stanza = types.ModuleType('stanza')
        mock_stanza.download = lambda *args, **kwargs: None
        sys.modules['stanza'] = mock_stanza

        try:
            os.environ.setdefault('ARGOS_CHUNK_TYPE', 'MINISBD')
            import argostranslate.package
            import argostranslate.translate

            src = 'en' if source_lang == 'auto' else source_lang
            tgt = 'zh' if target_lang == 'zh-CN' else target_lang
            src = 'zh' if src == 'zh-CN' else src

            installed_languages = argostranslate.translate.get_installed_languages()
            from_lang = next((l for l in installed_languages if l.code == src), None)
            to_lang   = next((l for l in installed_languages if l.code == tgt), None)

            if not from_lang or not to_lang:
                return {
                    'success': False,
                    'error': f'Offline models for {src} to {tgt} Are Not Installed. Please Download Them While Online.'
                }

            translation_model = from_lang.get_translation(to_lang)
            translated = translation_model.translate(text)

            return {
                'success':          True,
                'mode':             'offline',
                'original':         text,
                'translated':       translated,
                'source_lang':      src,
                'target_lang':      target_lang,
                'target_lang_name': SUPPORTED_LANGUAGES.get(target_lang, target_lang),
            }
        except ImportError as ie:
            import traceback
            print(f"IMPORT ERROR TRACE: \n{traceback.format_exc()}")
            return {'success': False, 'error': f'Import Error: {str(ie)}'}
        except Exception as e:
            import traceback
            print(f"GENERAL ERROR TRACE: \n{traceback.format_exc()}")
            return {'success': False, 'error': f'Detailed Error: {type(e).__name__} - {str(e)}'}
#PLAGIARISM DETECTION  (TF-IDF ML Model)
def check_plagiarism(input_text: str, documents: list, force_offline: bool = False) -> dict:
    if not input_text.strip():
        return {'success': False, 'error': 'Please provide text to check.'}
    results   = []
    max_score = 0.0
    #Compare against saved documents (TF-IDF)
    if documents:
        try:
            doc_texts    = [doc.content for doc in documents]
            all_texts    = [input_text] + doc_texts
            vectorizer   = TfidfVectorizer(stop_words='english', ngram_range=(1, 2), min_df=1)
            tfidf_matrix = vectorizer.fit_transform(all_texts)
            similarities = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()

            for i, doc in enumerate(documents):
                score = round(float(similarities[i]) * 100, 2)
                if score > max_score:
                    max_score = score
                results.append({
                    'source':     doc.title,
                    'similarity': score,
                    'severity':   _severity(score),
                    'type':       'Database Match',
                })
            results.sort(key=lambda x: x['similarity'], reverse=True)
        except Exception as e:
            pass
    # AI Content Detection using writing pattern analysis
    ai_score = _detect_ai_content(input_text)
    results.append({
        'source':     'AI Content Detector',
        'similarity': ai_score,
        'severity':   _severity(ai_score),
        'type':       'AI Generated Detection',
    })
    # C) Online plagiarism check via search patterns
    if not force_offline and _is_online():
        online_score = _online_plagiarism_check(input_text)
        if online_score > 0:
            results.append({
                'source':     'Web Content Match',
                'similarity': online_score,
                'severity':   _severity(online_score),
                'type':       'Online Match',
            })
            if online_score > max_score:
                max_score = online_score

    final_score = max(max_score, ai_score)

    return {
        'success':          True,
        'similarity_score': round(final_score, 2),
        'is_plagiarized':   final_score >= 40,
        'ai_score':         ai_score,
        'details':          results[:6],
    }


def _detect_ai_content(text: str) -> float:
    sentences = re.split(r'[.!?]+', text.strip())
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
    if len(sentences) < 2:
        return 0.0
    score = 0.0
    #Sentence length uniformity 
    lengths = [len(s.split()) for s in sentences]
    avg     = sum(lengths) / len(lengths)
    variance = sum((l - avg) ** 2 for l in lengths) / len(lengths)
    std_dev  = math.sqrt(variance)
    if std_dev < 4 and avg > 10:
        score += 25  
    words  = re.findall(r'\b[a-z]+\b', text.lower())
    if words:
        ttr = len(set(words)) / len(words)
        if ttr > 0.72:
            score += 20  
    #Transition word overuse
    ai_words   = ['however', 'furthermore', 'moreover', 'additionally',
                  'consequently', 'nevertheless', 'therefore', 'thus',
                  'in conclusion', 'it is important', 'it should be noted']
    word_count = len(words) if words else 1
    hits       = sum(text.lower().count(w) for w in ai_words)
    ratio      = hits / (word_count / 100)
    if ratio > 2:
        score += 25
    passive = len(re.findall(r'\b(is|are|was|were|been|being)\s+\w+ed\b', text, re.I))
    if passive / max(len(sentences), 1) > 0.4:
        score += 15
    # 5. Perfect punctuation (no contractions, very clean)
    contractions = len(re.findall(r"\b\w+n't\b|\b\w+'s\b|\b\w+'re\b", text))
    if contractions == 0 and len(sentences) > 4:
        score += 15

    return min(round(score, 2), 95.0)
def _severity(score: float) -> str:
    if score >= 75:
        return 'Critical'
    elif score >= 50:
        return 'High'
    elif score >= 25:
        return 'Medium'
    elif score > 0:
        return 'Low'
    else:
        return 'None'
def _online_plagiarism_check(text: str) -> float:
    try:
        import requests
        snippet = ' '.join(text.split()[:20])
        url     = f"https://api.duckduckgo.com/?q=%22{urllib.parse.quote(snippet)}%22&format=json"
        resp    = requests.get(url, timeout=5)
        data    = resp.json()
        if data.get('AbstractText') or data.get('RelatedTopics'):
            return 45.0
        return 0.0
    except:
        return 0.0
#SUMMARIZATION  (LSA Model)
def summarize_text(text: str, sentences_count: int = 3) -> dict:
    if not text.strip():
        return {'success': False, 'error': 'Please provide text to summarize.'}
    words = text.split()
    if len(words) < 30:
        return {'success': False, 'error': 'Text is too short to summarize (need at least 30 words).'}

    sentences_count = max(1, min(sentences_count, 8))

    try:
        parser    = PlaintextParser.from_string(text, Tokenizer('english'))
        summarizer = LsaSummarizer()
        summary_sentences = summarizer(parser.document, sentences_count)
        summary = ' '.join(str(s) for s in summary_sentences)

        if not summary.strip():
            # Fallback to Luhn
            summarizer2 = LuhnSummarizer()
            summary_sentences = summarizer2(parser.document, sentences_count)
            summary = ' '.join(str(s) for s in summary_sentences)

        orig_words = len(words)
        summ_words = len(summary.split())
        reduction  = round((1 - summ_words / orig_words) * 100, 1) if orig_words > 0 else 0

        return {
            'success':         True,
            'original':        text,
            'summary':         summary,
            'original_words':  orig_words,
            'summary_words':   summ_words,
        }
    except Exception as e:
        return {'success': False, 'error': str(e)}