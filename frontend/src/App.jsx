import Quiz from "./Quiz";
import { useState, useEffect } from "react";

function App() {
  const [messages, setMessages] = useState([
    { sender: "bot", text: "Hallo! Ready to learn German?" },
  ]);
  const [input, setInput] = useState("");
    const [words, setWords] = useState([]);
  const API = "http://127.0.0.1:8000/api/words";

  async function postWord(word) {
    const response = await fetch(API, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(word),
    });
    if (!response.ok) throw new Error("Save failed");
  }

  async function loadWords() {
    try {
      // move words saved earlier in the browser into the database
      const old = JSON.parse(localStorage.getItem("words") || "[]");
      for (const word of old) await postWord(word);
      localStorage.removeItem("words");

      const response = await fetch(API);
      if (!response.ok) throw new Error("Load failed");
      setWords(await response.json());
    } catch (error) {
      console.error(error);
    }
  }

  useEffect(() => {
    loadWords();
  }, []);

  useEffect(() => {
    async function loadMessages() {
      try {
        const response = await fetch("http://127.0.0.1:8000/api/messages");
        if (!response.ok) throw new Error("Load failed");
        const saved = await response.json();
        setMessages((old) => [old[0], ...saved]);
      } catch (error) {
        console.error(error);
      }
    }
    loadMessages();
  }, []);

  async function saveWord(german, english) {
    try {
      await postWord({ german, english });
      await loadWords();
    } catch {
      alert("Could not save the word.");
    }
  }

    async function sendMessage(event) {
    event.preventDefault();
    const text = input.trim();
    if (!text) return;

    setMessages((old) => [...old, { sender: "user", text }]);
    setInput("");

        let bot;
    try {
      const response = await fetch("http://127.0.0.1:8000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          history: messages.slice(1).slice(-10),
        }),
      });
      if (!response.ok) throw new Error("Request failed");
      const card = await response.json();
      bot = {
        sender: "bot",
        text: `${card.answer_german} (${card.answer_english})`,
        card: { ...card, said: text },
      };
    } catch {
      bot = { sender: "bot", text: "Sorry, I could not reach the server." };
    }

    setMessages((old) => [...old, bot]);
  }
  function speak(text) {
    window.speechSynthesis.cancel();
    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = "de-DE";
    speech.rate = 0.9;
    window.speechSynthesis.speak(speech);
  }  
  function listen(lang) {
    const Recognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) {
      alert("Voice input is not supported in this browser.");
      return;
    }
    const recognition = new Recognition();
    recognition.lang = lang;
    recognition.onresult = (event) => {
      setInput(event.results[0][0].transcript);
    };
    recognition.onerror = (event) => alert(`Mic error: ${event.error}`);
    recognition.start();
  }

  return (
    <main>
      <h1>DeutschBuddy</h1>

            {messages.map((message, index) => {
        const card = message.card;
        if (!card) {
          return (
            <p key={index}>
              <strong>{message.sender === "user" ? "You" : "Buddy"}:</strong>{" "}
              {message.text}
            </p>
          );
        }
        return (
            <div key={index} className="card" style={{ border: "1px solid #ccc", borderRadius: 8, padding: 12, marginBottom: 12 }}>
            <p><strong>You said:</strong> {card.said}</p>
            <p>
              <strong>German:</strong> {card.german}{" "}
              <button type="button" onClick={() => speak(card.german)}>🔊</button>
            </p>
            <p><strong>Say it:</strong> {card.pronunciation}</p>
            <p><strong>Meaning:</strong> {card.english}</p>
            <p>
              <strong>Buddy:</strong> {card.answer_german}{" "}
              <button type="button" onClick={() => speak(card.answer_german)}>🔊</button>{" "}
              ({card.answer_english})
            </p>
            <button type="button" onClick={() => saveWord(card.german, card.english)}>
              ⭐ Save word
            </button>
            {card.tip && <p><strong>Tip:</strong> {card.tip}</p>}
          </div>
        );
      })}

      <div className="card">
        <h2>My Words ({words.length})</h2>
        {words.map((word) => (
          <details key={word.german}>
            <summary>{word.german}</summary>
            <p>{word.english}</p>
            <button type="button" onClick={() => speak(word.german)}>🔊</button>
          </details>
        ))}
      </div>

      <Quiz words={words} />

      <form onSubmit={sendMessage}>
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Type a message"
        />
        <button type="button" onClick={() => listen("de-DE")}>🎤 German</button>
        <button type="button" onClick={() => listen("en-IN")}>🎤 English</button>
        <button type="submit">Send</button>
      </form>
    </main>
  );
}

export default App;