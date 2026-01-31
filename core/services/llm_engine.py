import os
import json
import re
from groq import Groq
from dotenv import load_dotenv
import pyphen
import re
# ... existing imports

load_dotenv()

# Use the new Llama 3.3 model
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL_NAME = "llama-3.3-70b-versatile"


def simplify_text(text, level="5th Grade"):
    prompt = f"""
    Rewrite the following text to a {level} reading level. 
    Keep it concise and factual. Do not add intro/outro text.
    Text: {text}
    """
    try:
        completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL_NAME,
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"AI Error: {e}"


def generate_summary_points(text):
    """
    Generates 3 HTML bullet points for the 'Key Takeaways' card.
    """
    prompt = f"""
    Analyze the text and extract exactly 3 key takeaways.
    Return them as a standard HTML unordered list (<ul> with 3 <li> tags).
    Do not use Markdown. Do not include 'Here is the summary'. Just the HTML.

    Text: {text}
    """
    try:
        completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL_NAME,
        )
        return completion.choices[0].message.content
    except Exception as e:
        return "<ul><li>Summary not available.</li></ul>"


def apply_bionic(text):
    words = text.split()
    bionic_words = []

    for word in words:
        # 1. Clean the word for the JavaScript function (Remove quotes/punctuation)
        # This prevents syntax errors in the onclick event
        clean_word = re.sub(r"[^a-zA-Z]", "", word)

        # 2. Bionic Logic (Bold first half)
        split_idx = len(word) // 2
        if len(word) > 1:
            bold_part = word[:split_idx + 1]
            normal_part = word[split_idx + 1:]
            formatted_word = f"<b>{bold_part}</b>{normal_part}"
        else:
            formatted_word = f"<b>{word}</b>"

        # 3. Wrap in span
        # Only add click event if it's a real word (len > 0)
        if len(clean_word) > 0:
            bionic_words.append(
                f'<span class="interactive-word" onclick="defineWord(\'{clean_word}\')">{formatted_word}</span>')
        else:
            bionic_words.append(formatted_word)

    return " ".join(bionic_words)


# --- INTERACTIVE FEATURES ---

def generate_quiz_json(text):
    prompt = f"""
    Based on the text below, generate 3 multiple-choice questions.
    Return ONLY valid JSON.
    Format:
    {{
        "questions": [
            {{
                "question": "Question text?",
                "options": ["A", "B", "C", "D"],
                "answer": 0 
            }}
        ]
    }}
    Text: {text}
    """
    try:
        completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL_NAME,
            response_format={"type": "json_object"}
        )
        return completion.choices[0].message.content
    except Exception as e:
        return "{}"


def get_definition(word, context_text):
    prompt = f"""
    Define the word "{word}" simply, in 1 sentence. 
    Context: {context_text[:500]}...
    """
    completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=MODEL_NAME,
    )
    return completion.choices[0].message.content


def chat_with_context(context, question):
    prompt = f"""
    Context: {context}
    User Question: {question}
    Answer the question simply based on the context. Keep it short (under 50 words).
    """
    completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=MODEL_NAME,
    )
    return completion.choices[0].message.content



def apply_syllabification(text):
    dic = pyphen.Pyphen(lang='en_US')
    words = text.split()
    syllable_html = []

    for word in words:
        # Clean word for the click event
        clean_word = re.sub(r"[^a-zA-Z]", "", word)

        # Get syllables (returns "hy-phen-a-tion")
        syllables = dic.inserted(word).split('-')

        colored_word = ""
        for i, syl in enumerate(syllables):
            # Alternating colors: Even index = Black, Odd index = Blue
            color_class = "syl-even" if i % 2 == 0 else "syl-odd"
            colored_word += f'<span class="{color_class}">{syl}</span>'

        # Wrap in clickable span (Reuse the definition logic!)
        if len(clean_word) > 0:
            syllable_html.append(
                f'<span class="interactive-word" onclick="addToTricky(\'{clean_word}\'); defineWord(\'{clean_word}\')">{colored_word}</span>')
        else:
            syllable_html.append(colored_word)

    return " ".join(syllable_html)


# ... existing code ...

def generate_mindmap_code(text):
    prompt = f"""
    Create a simple Mermaid.js flowchart to explain the main concepts of this text.
    Return ONLY the code. Do not use markdown blocks (```). Do not include 'graph TD' inside the code block if you use markdown.
    Start the code strictly with 'graph TD'.
    Use simple short labels (max 4 words per node).

    Example output format:
    graph TD
    A[Main Topic] --> B[Subconcept]
    A --> C[Subconcept 2]
    C --> D[Detail]

    Text: {text}
    """
    try:
        completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL_NAME,
        )
        code = completion.choices[0].message.content
        # Clean up potential markdown formatting from AI
        code = code.replace("```mermaid", "").replace("```", "").strip()
        return code
    except Exception as e:
        return "graph TD\nA[Error] --> B[Could not generate graph]"


def rewrite_with_persona(text, persona):
    prompts = {
        "gamer": "Rewrite this using analogies from video games (Minecraft, Fortnite, RPGs). Use terms like 'XP', 'Level Up', 'Boss Fight', 'Loot'. Keep it educational but fun.",
        "genz": "Rewrite this using Gen-Z slang (no cap, bet, vibe check, tea). Use emojis. Keep it short and punchy.",
        "professor": "Rewrite this in a structured, academic format using bullet points, logical connectors (Therefore, However), and formal tone."
    }

    selected_prompt = prompts.get(persona, "Rewrite this simply.")

    prompt = f"""
    {selected_prompt}

    Text: {text}
    """

    try:
        completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL_NAME,
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"Error rewriting text: {e}"

def generate_flashcards(text):
    prompt = f"""
    Create 5 study flashcards from this text.
    Return ONLY JSON list of objects:
    [
        {{"front": "Term", "back": "Definition"}},
        ...
    ]
    Text: {text}
    """
    try:
        completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=MODEL_NAME,
            response_format={"type": "json_object"}
        )
        return completion.choices[0].message.content
    except:
        return "[]"