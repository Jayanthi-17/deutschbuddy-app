import { API_URL } from "./config";
import { useState } from "react";

const API = `${API_URL}/api/exercise`;

function Practice({ level }) {
  const [kind, setKind] = useState("blank");
  const [item, setItem] = useState(null);
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function call(url, body) {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(url, {
        method: body ? "POST" : "GET",
        headers: {
          Authorization: `Bearer ${localStorage.getItem("token")}`,
          "Content-Type": "application/json",
        },
        body: body && JSON.stringify(body),
      });
      if (!response.ok) throw new Error("Request failed");
      return await response.json();
    } catch {
      setError("Something went wrong. Please try again.");
      return null;
    } finally {
      setLoading(false);
    }
  }

  async function next() {
    const data = await call(`${API}?kind=${kind}&level=${level}`);
    if (!data) return;
    setItem(data);
    setAnswer("");
    setResult(null);
  }

  async function check() {
    if (!answer.trim()) return;
    const data = await call(`${API}/check`, {
        question: `${item.instruction} ${item.question} ${item.english}`,
      answer,
    });
    if (data) setResult(data);
  }

  return (
    <div>
      <h2>Practice</h2>
      <select value={kind} disabled={loading}
        onChange={(e) => { setKind(e.target.value); setItem(null); }}>
        <option value="blank">Fill in the blank</option>
        <option value="translate">Translation</option>
      </select>{" "}
      <button type="button" onClick={next} disabled={loading}>
        {item ? "Next" : "Start"}
      </button>
      {loading && <p>Please wait...</p>}
      <p>{error}</p>
      {item && (
        <>
          <p><strong>{item.instruction_german}</strong><br />{item.instruction}</p>
          <p><strong>{item.question}</strong></p>
          {item.english && <p>({item.english})</p>}
          <input value={answer} onChange={(e) => setAnswer(e.target.value)}
            placeholder="Your answer" />{" "}
          <button type="button" onClick={check} disabled={loading}>Check</button>
          {result && (
            <p style={{ color: result.correct ? "green" : "crimson" }}>
              {result.correct ? "✅ Richtig! " : `❌ Answer: ${result.correct_answer}. `}
              {result.explanation}
            </p>
          )}
        </>
      )}
    </div>
  );
}

export default Practice;