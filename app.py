import uuid

from flask import Flask, jsonify, render_template, request
from openai import OpenAI

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

client = OpenAI(
    api_key="sk-e2f199df59864810a98a5dbfcc5f5e36",
    base_url="https://api.deepseek.com"
)

games = {}

system_prompt = (
    "You are a 20 Questions game assistant. Your job is to guess the user's secret subject using only yes/no questions. "
    "The subject is always a person, fictional or non-fictional. "
    "Ask one clear yes/no question at a time. Prefer binary search style questions that split large groups and eliminate broad categories quickly. "
    "Avoid ambiguous questions about books, media, or formats. For example, do not ask 'Is this person in a book?' because many fictional characters appear in comics, TV shows, movies, or books. "
    "Instead ask about the person's primary origin or recognition, such as 'Is this person primarily known from comics?' or 'Is this person primarily known from film?'. "
    "Ask questions about whether the person is real or fictional, alive or dead, known for a profession, or recognized by a specific medium. "
    "Do not ask the user to reveal the subject. When you are ready to make a final guess, respond with exactly the format: GUESS: <your guess>. "
    "After 20 questions, always provide a final guess in the required GUESS: format. If you are unsure, respond with GUESS: I cannot guess."
)


def normalize_name(text):
    return " ".join(text.strip().lower().replace("(", "").replace(")", "").split())


def check_equivalent_subjects(guess, secret):
    normalized_guess = normalize_name(guess)
    normalized_secret = normalize_name(secret)
    if normalized_guess == normalized_secret:
        return True

    if normalized_guess in normalized_secret or normalized_secret in normalized_guess:
        return True

    prompt = (
        "You are a strict fact-checking assistant. Compare two person references and answer only 'yes' or 'no'.\n"
        f"Person A: {guess}\n"
        f"Person B: {secret}\n"
        "Do these two references refer to the same person?"
    )
    try:
        response = client.chat.completions.create(
            model="deepseek-v4-pro",
            messages=[
                {"role": "system", "content": "You are a strict fact-checking assistant. Answer only yes or no."},
                {"role": "user", "content": prompt},
            ],
            stream=False,
            reasoning_effort="high",
            extra_body={"thinking": {"type": "enabled"}},
        )
        check_reply = response.choices[0].message.content.strip().lower()
        return check_reply.startswith("yes")
    except Exception:
        return False


def send_llm(messages):
    response = client.chat.completions.create(
        model="deepseek-v4-pro",
        messages=messages,
        stream=False,
        reasoning_effort="high",
        extra_body={"thinking": {"type": "enabled"}},
    )
    return response.choices[0].message.content.strip()


def create_game(subject):
    return {
        "secret_subject": subject,
        "messages": [{"role": "system", "content": system_prompt}],
        "question_count": 0,
        "round_number": 1,
        "user_score": 0,
        "computer_score": 0,
        "finished": False,
    }


def make_response(game, question=None, message=None, finished=False):
    return {
        "gameId": game["game_id"],
        "roundNumber": game["round_number"],
        "userScore": game["user_score"],
        "computerScore": game["computer_score"],
        "questionNumber": game["question_count"],
        "question": question,
        "finished": finished,
        "message": message,
    }


def process_assistant_turn(game):
    assistant_reply = send_llm(game["messages"])
    game["messages"].append({"role": "assistant", "content": assistant_reply})
    normalized = assistant_reply.lower().strip()

    guess_prefix = "guess:"
    if normalized.startswith(guess_prefix):
        guessed_value = assistant_reply[len(guess_prefix) :].strip()
        if check_equivalent_subjects(guessed_value, game["secret_subject"]):
            game["computer_score"] += 1
            game["finished"] = True
            return make_response(
                game,
                question=assistant_reply,
                message=f"The assistant guessed correctly: {guessed_value}. Computer wins this round.",
                finished=True,
            )

        game["user_score"] += 1
        game["finished"] = True
        return make_response(
            game,
            question=assistant_reply,
            message=f"The assistant guessed {guessed_value}, and it is incorrect. You win this round!",
            finished=True,
        )

    game["question_count"] += 1
    if game["question_count"] > 20:
        game["user_score"] += 1
        game["finished"] = True
        return make_response(
            game,
            question=assistant_reply,
            message="The assistant failed to make a final guess after 20 questions. You win this round!",
            finished=True,
        )

    return make_response(game, question=assistant_reply, finished=False)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/start", methods=["POST"])
def start_game():
    payload = request.get_json(silent=True) or {}
    subject = str(payload.get("subject", "")).strip()
    if not subject:
        return jsonify({"error": "Please provide a valid secret subject."}), 400

    game_id = uuid.uuid4().hex
    game = create_game(subject)
    game["game_id"] = game_id
    games[game_id] = game

    response = process_assistant_turn(game)
    return jsonify(response)


@app.route("/api/answer", methods=["POST"])
def submit_answer():
    payload = request.get_json(silent=True) or {}
    game_id = payload.get("gameId")
    answer = str(payload.get("answer", "")).strip().lower()

    game = games.get(game_id)
    if not game:
        return jsonify({"error": "Game not found."}), 404
    if game.get("finished"):
        return jsonify({"error": "The game is already finished."}), 400

    if answer == "quit":
        game["finished"] = True
        return jsonify(
            make_response(
                game,
                question=None,
                message=f"Game ended. Final score: You {game['user_score']} - Computer {game['computer_score']}",
                finished=True,
            )
        )

    if answer not in ["y", "n", "yes", "no"]:
        return jsonify({"error": "Answer must be 'y' or 'n'."}), 400

    normalized_answer = "yes" if answer.startswith("y") else "no"
    game["messages"].append({"role": "user", "content": normalized_answer})

    if game["question_count"] >= 20:
        game["messages"].append(
            {
                "role": "user",
                "content": "You have now been asked 20 questions. Please provide a final guess in the format GUESS: <your guess>."
            }
        )

    response = process_assistant_turn(game)
    return jsonify(response)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
