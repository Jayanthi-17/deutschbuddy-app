import { useState } from "react";

function App() {
  const [messages, setMessages] = useState([
    { sender: "bot", text: "Hallo! Ready to learn German?" },
  ]);
  const [input, setInput] = useState("");

    async function sendMessage(event) {
    event.preventDefault();
    const text = input.trim();
    if (!text) return;

    setMessages((old) => [...old, { sender: "user", text }]);
    setInput("");

    let reply;
    try {
      const response = await fetch("http://127.0.0.1:8000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      if (!response.ok) throw new Error("Request failed");
      const data = await response.json();
      reply = data.reply;
    } catch {
      reply = "Sorry, I could not reach the server.";
    }

    setMessages((old) => [...old, { sender: "bot", text: reply }]);
  }

  return (
    <main>
      <h1>DeutschBuddy</h1>

      {messages.map((message, index) => (
        <p key={index}>
          <strong>{message.sender === "user" ? "You" : "Buddy"}:</strong>{" "}
          {message.text}
        </p>
      ))}

      <form onSubmit={sendMessage}>
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Type a message"
        />
        <button type="submit">Send</button>
      </form>
    </main>
  );
}

export default App;