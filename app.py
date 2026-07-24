"""
Shuffled — backend
-------------------
A tiny Flask server that does two jobs:

1. Serves the frontend (templates/index.html).
2. Exposes /api/generate-quiz?topic=... which asks Claude to write
   8 real trivia questions about whatever topic the user typed, and
   returns them as JSON in the exact shape the frontend expects.

Why a backend at all? The Anthropic API needs a secret API key.
That key can never live in frontend JS (anyone could view-source and
steal it), so this server holds the key and relays requests instead.

If no API key is configured, or the API call fails for any reason,
this endpoint just returns an error — the frontend already knows how
to gracefully fall back to its own local question generator, so the
app keeps working either way.
"""

import os
import re
import json

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import anthropic

load_dotenv()  # pulls ANTHROPIC_API_KEY (and anything else) from a local .env file

app = Flask(__name__)

API_KEY = os.environ.get("ANTHROPIC_API_KEY")
client = anthropic.Anthropic(api_key=API_KEY) if API_KEY else None

# The model asked to write quiz questions. Swap to "claude-haiku-4-5-20251001"
# for a cheaper/faster (slightly less polished) option.
MODEL = "claude-sonnet-5"

SYSTEM_PROMPT = """You write trivia questions for a game called Shuffled.

Given a single topic (a word or short phrase), generate exactly 8 trivia
questions about it.

Rules:
- Mix of types: at least 2 "mcq" (4 options each), at least 2 "tf"
  (true/false), and at least 1 "oneword" (short factual answer).
- Every question and answer must be factually correct. Do not invent facts.
- Keep questions concise, engaging, and appropriately challenging —
  not trivially easy, not obscure trivia-night-only difficulty.
- If the topic is too vague, offensive, or nonsensical to build real
  trivia from, do your best with whatever genuine angle exists (word
  origin, category it belongs to, general knowledge adjacent to it).

Respond with ONLY valid JSON. No markdown fences, no commentary, no
text before or after the JSON object. Match this exact shape:

{
  "questions": [
    {"type": "mcq", "q": "...", "options": ["...", "...", "...", "..."], "answer": 0},
    {"type": "tf", "q": "...", "answer": true},
    {"type": "oneword", "q": "...", "answer": ["primary answer", "accepted alt spelling"]}
  ]
}

For "mcq", "answer" is the zero-based index of the correct option.
For "tf", "answer" is a JSON boolean.
For "oneword", "answer" is an array of acceptable lowercase answer
strings (include a no-spaces version if the answer is multiple words).
Output exactly 8 questions total, in the "questions" array."""


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/generate-quiz")
def generate_quiz():
    topic = (request.args.get("topic") or "").strip()
    if not topic:
        return jsonify({"error": "missing_topic"}), 400
    if len(topic) > 60:
        return jsonify({"error": "topic_too_long"}), 400

    # Questions the frontend has already shown for this topic (this browser
    # only) — passed so a replayed topic doesn't just get the same deck back.
    avoid_raw = request.args.get("avoid", "")
    avoid_list = []
    if avoid_raw:
        try:
            parsed = json.loads(avoid_raw)
            if isinstance(parsed, list):
                avoid_list = [str(q) for q in parsed][:20]
        except json.JSONDecodeError:
            pass

    if client is None:
        # No ANTHROPIC_API_KEY set — tell the frontend so it can fall back locally.
        return jsonify({"error": "no_api_key"}), 503

    user_message = f"Topic: {topic}"
    if avoid_list:
        avoid_block = "\n".join(f"- {q}" for q in avoid_list)
        user_message += (
            "\n\nThe player has already seen these questions on this topic. "
            "Write 8 entirely new questions covering different facts or angles "
            "— do not repeat or lightly reword any of these:\n" + avoid_block
        )

    try:
        message = client.messages.create(
            model=MODEL,
            max_tokens=1600,
            temperature=1.0,  # higher temperature so repeat requests for the same topic diversify
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        raw = "".join(block.text for block in message.content if block.type == "text").strip()
        raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()

        data = json.loads(raw)
        questions = data.get("questions", [])
        if not questions:
            raise ValueError("model returned no questions")

        return jsonify({"topic": topic, "questions": questions})

    except json.JSONDecodeError:
        return jsonify({"error": "bad_model_output"}), 502
    except Exception as exc:  # noqa: BLE001 — surfaced to logs, not to the client
        app.logger.exception("Quiz generation failed for topic=%r", topic)
        return jsonify({"error": "generation_failed", "detail": str(exc)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port)
