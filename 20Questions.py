from openai import OpenAI

client = OpenAI(
    api_key="sk-e2f199df59864810a98a5dbfcc5f5e36",
    base_url="https://api.deepseek.com"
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
                {"role": "user", "content": prompt}
            ],
            stream=False,
            reasoning_effort="high",
            extra_body={"thinking": {"type": "enabled"}}
        )
        check_reply = response.choices[0].message.content.strip().lower()
        return check_reply.startswith("yes")
    except Exception:
        return False

system_prompt = (
    "You are a 20 Questions game assistant. Your job is to guess the user's secret subject using only yes/no questions. "
    "The subject is always a person, fictional or non-fictional. "
    "Ask one clear yes/no question at a time. Prefer binary search style questions that split large groups and eliminate broad categories quickly. "
    "Avoid ambiguous questions about books, media, or formats. For example, do not ask 'Is this person in a book?' because many fictional characters appear in comics, TV shows, movies, or books. "
    "Instead ask about the person's primary origin or recognition, such as 'Is this person primarily known from comics?' or 'Is this person primarily known from film?'. "
    "Ask questions about whether the person is real or fictional, alive or dead, known for a profession, or recognized by a specific medium. "
    "Do not ask the user to reveal the subject. When you are ready to make a final guess, respond with exactly the format: GUESS: <your guess>. "
    "If you cannot guess in 20 questions, admit defeat."
)

print("20 Questions Game")
print("Type 'quit' at any prompt to exit and show the final score.")
print("Answer the assistant's questions with 'y' or 'n'.")
print("The subject should be a person, fictional or non-fictional.")
print("The assistant will label each question with a question number.")
print("-" * 40)

user_score = 0
computer_score = 0
round_number = 0

while True:
    secret_subject = input("Enter your secret subject (or type quit to exit): ").strip()
    if secret_subject.lower() == "quit":
        break
    if not secret_subject:
        print("Please enter a non-empty subject.")
        continue

    round_number += 1
    print(f"\nRound {round_number}: Secret subject recorded. Answer only 'y' or 'n'.")
    print("If the assistant makes a guess, it will use the format GUESS: <guess>.")

    messages = [
        {"role": "system", "content": system_prompt}
    ]

    question_count = 0
    round_over = False

    quit_game = False
    while not round_over:
        try:
            response = client.chat.completions.create(
                model="deepseek-v4-pro",
                messages=messages,
                stream=False,
                reasoning_effort="high",
                extra_body={"thinking": {"type": "enabled"}}
            )
        except Exception as e:
            print(f"Error contacting the LLM: {e}")
            round_over = True
            break

        assistant_reply = response.choices[0].message.content.strip()
        question_count += 1
        print(f"Question {question_count}: {assistant_reply}\n")
        messages.append({"role": "assistant", "content": assistant_reply})

        guess_prefix = "guess:"
        normalized = assistant_reply.lower().strip()
        if normalized.startswith(guess_prefix):
            guessed_value = assistant_reply[len(guess_prefix):].strip()
            if check_equivalent_subjects(guessed_value, secret_subject):
                print("The assistant guessed correctly! You lose this round.")
                computer_score += 1
            else:
                print(f"The assistant guessed '{guessed_value}', and it is incorrect. You win this round!")
                user_score += 1
            round_over = True
            break

        if question_count >= 20:
            print("20 questions have been asked and the assistant did not guess correctly. You win this round!")
            user_score += 1
            round_over = True
            break

        while True:
            user_answer = input("Your answer (y/n or quit): ").strip().lower()
            if user_answer == "quit":
                quit_game = True
                round_over = True
                break
            if user_answer in ["y", "n", "yes", "no"]:
                normalized_answer = "yes" if user_answer.startswith("y") else "no"
                messages.append({"role": "user", "content": normalized_answer})
                break
            print("Please answer with 'y' or 'n'.")

        if round_over:
            break

    print(f"Current score: You {user_score} - Computer {computer_score}\n")

    if quit_game:
        break

print("\nFinal score")
print(f"You: {user_score}")
print(f"Computer: {computer_score}")
print("Thanks for playing!")