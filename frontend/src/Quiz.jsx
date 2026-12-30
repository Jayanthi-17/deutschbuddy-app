import { useState } from "react";

const shuffle = (list) => [...list].sort(() => Math.random() - 0.5);

function Quiz({ words }) {
  const [question, setQuestion] = useState(null);
  const [result, setResult] = useState("");

  function nextQuestion() {
    const answer = shuffle(words)[0];
    const others = words
      .map((word) => word.english)
      .filter((english) => english !== answer.english);
    const wrong = shuffle([...new Set(others)]).slice(0, 2);
    setQuestion({ ...answer, options: shuffle([answer.english, ...wrong]) });
    setResult("");
  }

  function check(option) {
    setResult(
      option === question.english
        ? "Richtig! ✅"
        : `Not quite. It means: ${question.english}`
    );
  }

  if (words.length < 3) {
    return <div className="card">Save at least 3 words to start a quiz.</div>;
  }

  return (
    <div className="card">
      <h2>Quiz</h2>
      {question && (
        <>
          <p>What does <strong>{question.german}</strong> mean?</p>
          {question.options.map((option) => (
            <button key={option} type="button" disabled={result !== ""} onClick={() => check(option)}>
              {option}
            </button>
          ))}
          <p>{result}</p>
        </>
      )}
      <button type="button" onClick={nextQuestion}>
        {question ? "Next question" : "Start quiz"}
      </button>
    </div>
  );
}

export default Quiz;