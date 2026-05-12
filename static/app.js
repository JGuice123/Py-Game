const subjectInput = document.getElementById("subjectInput");
const startBtn = document.getElementById("startBtn");
const newRoundBtn = document.getElementById("newRoundBtn");
const yesBtn = document.getElementById("yesBtn");
const noBtn = document.getElementById("noBtn");
const quitBtn = document.getElementById("quitBtn");
const setupPanel = document.getElementById("setupPanel");
const gamePanel = document.getElementById("gamePanel");
const questionBox = document.getElementById("questionBox");
const loader = document.getElementById("loader");
const historyList = document.getElementById("historyList");
const scoreLabel = document.getElementById("scoreLabel");
const roundLabel = document.getElementById("roundLabel");
const statusMessage = document.getElementById("statusMessage");

let currentGameId = null;
let currentRound = 0;
let gameFinished = false;
let currentQuestionNumber = null;
let currentQuestionText = "";

startBtn.addEventListener("click", startGame);
yesBtn.addEventListener("click", () => submitAnswer("yes"));
noBtn.addEventListener("click", () => submitAnswer("no"));
quitBtn.addEventListener("click", quitGame);
newRoundBtn.addEventListener("click", resetToSetup);

function setMessage(text) {
  statusMessage.textContent = text;
  statusMessage.style.display = text ? "block" : "none";
}

function showLoading(show) {
  loader.classList.toggle("hidden", !show);
}

function updateScore(userScore, computerScore) {
  scoreLabel.textContent = `You ${userScore} - Computer ${computerScore}`;
}

function setQuestion(questionText) {
  questionBox.textContent = questionText || "Waiting for the next question...";
}

function appendHistory(entry) {
  const item = document.createElement("li");
  item.textContent = entry;
  historyList.appendChild(item);
}

function appendQA(questionNumber, questionText, answerText) {
  const item = document.createElement("li");
  item.textContent = `Q${questionNumber}: ${questionText} — A: ${answerText}`;
  historyList.appendChild(item);
}

function enableAnswerButtons(enabled) {
  yesBtn.disabled = !enabled;
  noBtn.disabled = !enabled;
}

function showGamePanel() {
  setupPanel.classList.add("hidden");
  gamePanel.classList.remove("hidden");
}

function resetToSetup() {
  currentGameId = null;
  gameFinished = false;
  currentRound = 0;
  subjectInput.value = "";
  historyList.innerHTML = "";
  setQuestion("Waiting for the first question...");
  updateScore(0, 0);
  setMessage("");
  showSetupPanel();
}

function showSetupPanel() {
  setupPanel.classList.remove("hidden");
  gamePanel.classList.add("hidden");
}

async function startGame() {
  const subject = subjectInput.value.trim();
  if (!subject) {
    setMessage("Please enter a secret subject before starting the game.");
    return;
  }

  setMessage("");
  enableAnswerButtons(false);
  showLoading(true);

  try {
    const response = await fetch("/api/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ subject }),
    });
    const data = await response.json();

    if (!response.ok) {
      setMessage(data.error || "Unable to start the game.");
      return;
    }

    currentGameId = data.gameId;
    currentRound = data.roundNumber;
    gameFinished = data.finished;
    currentQuestionNumber = data.questionNumber || null;
    currentQuestionText = data.question || "";
    roundLabel.textContent = `Round ${currentRound}`;
    updateScore(data.userScore, data.computerScore);
    historyList.innerHTML = "";

    if (data.question) {
      setQuestion(`Question ${data.questionNumber}: ${data.question}`);
      enableAnswerButtons(!gameFinished);
    }

    if (data.finished) {
      setMessage(data.message || "Game over.");
      enableAnswerButtons(false);
    } else {
      setMessage("Answer the question with Yes or No.");
    }

    showGamePanel();
  } catch (error) {
    setMessage("Network error while starting the game.");
  } finally {
    showLoading(false);
  }
}

async function submitAnswer(answer) {
  if (gameFinished || !currentGameId) {
    return;
  }

  if (currentQuestionNumber && currentQuestionText) {
    appendQA(currentQuestionNumber, currentQuestionText, answer);
    currentQuestionNumber = null;
    currentQuestionText = "";
  }

  setMessage("");
  enableAnswerButtons(false);
  showLoading(true);

  try {
    const response = await fetch("/api/answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ gameId: currentGameId, answer }),
    });
    const data = await response.json();

    if (!response.ok) {
      setMessage(data.error || "Unable to process the answer.");
      enableAnswerButtons(!gameFinished);
      return;
    }

    updateScore(data.userScore, data.computerScore);
    roundLabel.textContent = `Round ${data.roundNumber}`;

    if (data.question) {
      if (data.finished) {
        appendHistory(`Assistant: ${data.question}`);
      } else {
        currentQuestionNumber = data.questionNumber;
        currentQuestionText = data.question;
        setQuestion(`Question ${data.questionNumber}: ${data.question}`);
        enableAnswerButtons(true);
      }
    }

    if (data.finished) {
      setQuestion(data.message || "Game over.");
      setMessage(data.message || "Game over.");
      gameFinished = true;
      enableAnswerButtons(false);
    } else {
      setMessage("Answer the next question with Yes or No.");
    }
  } catch (error) {
    setMessage("Network error while submitting the answer.");
    enableAnswerButtons(true);
  } finally {
    showLoading(false);
  }
}

async function quitGame() {
  if (!currentGameId) {
    resetToSetup();
    return;
  }

  showLoading(true);
  try {
    const response = await fetch("/api/answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ gameId: currentGameId, answer: "quit" }),
    });
    const data = await response.json();
    if (response.ok) {
      setMessage(data.message || "Game ended.");
      gameFinished = true;
      setQuestion(data.message || "Game ended.");
      enableAnswerButtons(false);
    } else {
      setMessage(data.error || "Unable to quit the game.");
    }
  } catch (error) {
    setMessage("Network error while quitting the game.");
  } finally {
    showLoading(false);
  }
}

resetToSetup();
