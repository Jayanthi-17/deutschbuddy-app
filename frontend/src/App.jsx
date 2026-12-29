import { useState } from "react";

function App() {
  const [message, setMessage] = useState("Not checked yet");
  const [loading, setLoading] = useState(false);

  async function checkBackend() {
    setLoading(true);
    try {
      const response = await fetch("http://127.0.0.1:8000/api/health");
      if (!response.ok) throw new Error("Request failed");
      const data = await response.json();
      setMessage(data.message);
    } catch {
      setMessage("Could not reach the backend.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <h1>DeutschBuddy</h1>
      <button onClick={checkBackend} disabled={loading}>
        {loading ? "Checking..." : "Test connection"}
      </button>
      <p>{message}</p>
    </main>
  );
}

export default App;