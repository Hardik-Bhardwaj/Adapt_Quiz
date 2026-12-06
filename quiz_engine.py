import re
import random
from collections import Counter, defaultdict

STOP = set("""
a an the and or but if then than of to in on at by for from with as is are was were be been
being this that these those it its their his her they them he she we you your i our not no
can could should would may might will shall do does did done have has had into about over
under after before between through during also such each other more most some any all only
when where which who what why how use used using based called known means example examples
one two three first second third new important different same often generally
""".split())

def clean_sentences(text):
    text = re.sub(r"\[Page\s+\d+\]", " ", text)
    text = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+", text)
    result, seen = [], set()
    for sentence in parts:
        sentence = sentence.strip(" \t\n-•")
        words = re.findall(r"[A-Za-z][A-Za-z'-]{3,}", sentence)
        if 9 <= len(words) <= 48 and len(sentence) >= 65:
            key = re.sub(r"\W+", "", sentence.lower())
            if key not in seen:
                seen.add(key)
                result.append(sentence)
    return result

def keywords(sentence):
    words = re.findall(r"[A-Za-z][A-Za-z'-]{3,}", sentence)
    counts = Counter(w.lower() for w in words if w.lower() not in STOP)
    return [word for word, _ in counts.most_common(8)]

def topic_for(sentence):
    terms = keywords(sentence)
    return terms[0].title() if terms else "General"

def make_options(answer, all_terms, seed_text):
    # Distractors are drawn from other key terms; answer position is shuffled.
    pool = []
    for term in all_terms:
        term = term.strip()
        if len(term) >= 4 and term.lower() != answer.lower() and term.lower() not in {x.lower() for x in pool}:
            pool.append(term)
    pool.sort(key=lambda item: (abs(len(item) - len(answer)), item.lower()))
    distractors = pool[:3]
    fallback = ["Concept", "Process", "Method", "Structure", "Function", "Principle", "System"]
    for item in fallback:
        if len(distractors) == 3:
            break
        if item.lower() != answer.lower() and item.lower() not in {x.lower() for x in distractors}:
            distractors.append(item)
    options = [answer] + distractors[:3]
    random.Random(seed_text + answer).shuffle(options)
    return options

def generate_quiz(document_text, count=8, focus_topics=None, exclude_questions=None):
    sentences = clean_sentences(document_text)
    if not sentences:
        raise ValueError("No suitable complete sentences were found. Use a text-based PDF with readable paragraphs.")
    focus = {str(t).lower() for t in (focus_topics or [])}
    excluded = set(exclude_questions or [])
    ranked = []
    for sentence in sentences:
        terms = keywords(sentence)
        if not terms:
            continue
        topic = topic_for(sentence)
        score = 10 if topic.lower() in focus else 0
        ranked.append((score, sentence, topic, terms))
    ranked.sort(key=lambda item: (-item[0], len(item[1])))
    all_terms = [term for _, _, _, terms in ranked for term in terms]
    chosen, topic_count = [], Counter()
    for _, sentence, topic, terms in ranked:
        if sentence in excluded or len(chosen) >= count:
            continue
        if topic_count[topic] >= 3 and len(ranked) > count:
            continue
        answer = terms[0]
        masked, n = re.subn(r"\b" + re.escape(answer) + r"\b", "________", sentence, count=1, flags=re.IGNORECASE)
        if n == 0:
            continue
        chosen.append({
            "question": "Choose the term that best completes the sentence:\n\n" + masked,
            "options": make_options(answer, all_terms, sentence),
            "answer": answer,
            "explanation": sentence,
            "topic": topic
        })
        topic_count[topic] += 1
    if not chosen:
        raise ValueError("Questions could not be generated from this PDF. Try a document with more explanatory paragraphs.")
    return chosen

def build_results(quiz, answers):
    details, stats = [], defaultdict(lambda: [0, 0])
    for index, question in enumerate(quiz):
        selected = answers.get(index)
        correct = selected == question["answer"]
        stats[question["topic"]][1] += 1
        if correct:
            stats[question["topic"]][0] += 1
        details.append({
            "question": question["question"],
            "topic": question["topic"],
            "selected": selected or "Not answered",
            "correct": question["answer"],
            "correct_flag": correct,
            "explanation": question["explanation"]
        })
    rows, weak = [], []
    for topic, (right, total) in stats.items():
        pct = round(right / total * 100)
        rows.append({"Topic": topic, "Correct": right, "Questions": total, "Accuracy": f"{pct}%"})
        if right < total:
            weak.append(topic)
    score = sum(1 for detail in details if detail["correct_flag"])
    return {
        "score": score, "total": len(quiz),
        "percentage": round(score / len(quiz) * 100) if quiz else 0,
        "details": details, "weak_topics": weak, "topic_rows": rows
    }

def generate_followup_quiz(document_text, result, old_quiz):
    excluded = [q["explanation"] for q in old_quiz]
    focus = result.get("weak_topics", [])
    if not focus:
        focus = list(dict.fromkeys(q["topic"] for q in old_quiz))
    return generate_quiz(document_text, count=min(8, max(5, len(old_quiz))), focus_topics=focus, exclude_questions=excluded)

def make_recommendation(first, second):
    change = second["percentage"] - first["percentage"]
    if change > 0:
        return f"Your accuracy improved by {change} percentage points. Keep revisiting the topics you missed and practise with fresh questions."
    if change < 0:
        return f"Your accuracy changed by {change} percentage points. Re-read the explanations for missed questions and revise the priority topics before trying again."
    return "Your accuracy stayed the same. Focus on the topics you missed, then test yourself again after revising your notes."
