import { API_URL } from "./config";
import { useState } from "react";

function Quiz() {
  const [level, setLevel] = useState("easy");
  const [item, setItem] = useState(null);
  const [picked, setPicked] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function nextQuestion() {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/quiz?level=${level}`, {
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
      });
      if (!response.ok) throw new Error("Quiz failed");
      setItem(await response.json());
      setPicked("");
    } catch {
      setError("Could not get a question. Please try again.");
    }
    setLoading(false);
  }

  return (
    <div>
      <h2>Quiz</h2>
      <select value={level} onChange={(e) => setLevel(e.target.value)}>
        <option value="easy">Easy</option>
        <option value="medium">Medium</option>
        <option value="hard">Hard</option>
      </select>{" "}
      <button type="button" onClick={nextQuestion} disabled={loading}>
        {loading ? "Loading..." : item ? "Next question" : "Start"}
      </button>
      <p>{error}</p>
      {item && (
        <>
          <p><strong>{item.question}</strong></p>
          <p>({item.question_english})</p>
          {item.options.map((option) => (
            <p key={option}>
              <button type="button" disabled={picked !== ""} onClick={() => setPicked(option)}>
                {option}
              </button>
            </p>
          ))}
          {picked && (
            <p style={{ color: picked === item.answer ? "green" : "crimson" }}>
              {picked === item.answer
                ? "✅ Richtig! "
                : `❌ Wrong. You chose "${picked}". The answer is "${item.answer}". `}
              {item.explanation}
            </p>
          )}
        </>
      )}
    </div>
  );
}

export default Quiz;