import { API_URL } from "./config";
import { useState, useEffect } from "react";
import Quiz from "./Quiz";
import Practice from "./Practice";

const API = `${API_URL}/api`;
const GREETING = { sender: "bot", text: "Hallo! Ready to learn German?" };

async function request(path, body) {
  const headers = { Authorization: `Bearer ${localStorage.getItem("token")}` };
  if (body) headers["Content-Type"] = "application/json";
  const response = await fetch(API + path, {
    method: body ? "POST" : "GET",
    headers,
    body: body && JSON.stringify(body),
  });
  if (response.status === 401) logout();
  if (!response.ok) throw new Error("Request failed");
  return response.json();
}

function logout() {
  localStorage.removeItem("token");
  window.location.reload();
}

function speak(text) {
  window.speechSynthesis.cancel();
  const speech = new SpeechSynthesisUtterance(text);
  speech.lang = "de-DE";
  speech.rate = 0.9;
  window.speechSynthesis.speak(speech);
}

function App() {
  const [chats, setChats] = useState([]);
  const [level, setLevel] = useState(localStorage.getItem("level") || "easy");
  const [chatId, setChatId] = useState(null); // null means a new chat
  const [messages, setMessages] = useState([GREETING]);
  const [input, setInput] = useState("");
  const [words, setWords] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    request("/chats").then(setChats).catch(console.error);
    request("/words").then(setWords).catch(console.error);
  }, []);
  const [panel, setPanel] = useState(null);
  function newChat() {
    setChatId(null);
    setMessages([GREETING]);
  }
  
  const [menuOpen, setMenuOpen] = useState(false);

  async function openChat(id) {
    setLoading(true);
    try {
      const saved = await request(`/chats/${id}/messages`);
      setChatId(id);
      setMessages([GREETING, ...saved]);
    } catch {
      alert("Could not open the chat.");
    }
    setLoading(false);
  }

  async function sendMessage(event) {
    event.preventDefault();
    const text = input.trim();
    if (!text || loading) return;

    setMessages((old) => [...old, { sender: "user", text }]);
    setInput("");
    setLoading(true);

    try {
      const card = await request("/chat", { message: text, chat_id: chatId, level });
      setMessages((old) => [...old, { sender: "bot", card: { ...card, said: text } }]);
      setChatId(card.chat_id);
      setChats(await request("/chats"));
    } catch {
      setMessages((old) => [...old, { sender: "bot", text: "Sorry, please try again." }]);
    }
    setLoading(false);
  }

  async function saveWord(german, english) {
    try {
      await request("/words", { german, english });
      setWords(await request("/words"));
    } catch {
      alert("Could not save the word.");
    }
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
    recognition.onresult = (event) => setInput(event.results[0][0].transcript);
    recognition.onerror = (event) => alert(`Mic error: ${event.error}`);
    recognition.start();
  }

    return (
    <div className="layout">
      <button type="button" className="menu" onClick={() => setMenuOpen(true)}>☰</button>
      {menuOpen && <div className="backdrop" onClick={() => setMenuOpen(false)} />}
      <aside
        className={menuOpen ? "open" : ""}
        onClick={(e) => e.target.tagName === "BUTTON" && setMenuOpen(false)}
      >
        <button type="button" onClick={() => { newChat(); setPanel(null); }} disabled={loading}>
          + New chat
        </button>
        {chats.map((chat) => (
          <button
            key={chat.id}
            type="button"
            className={chat.id === chatId ? "chat active" : "chat"}
            onClick={() => { openChat(chat.id); setPanel(null); }}
            disabled={loading}
          >
            {chat.title}
          </button>
        ))}
      </aside>

      <main>
        <h1>DeutschBuddy</h1>

        <div className="tools">
          <button type="button" onClick={() => setPanel(null)}>💬 Chat</button>
          <button type="button" onClick={() => setPanel("words")}>⭐ My Words</button>
          <button type="button" onClick={() => setPanel("quiz")}>🧠 Quiz</button>
          <button type="button" onClick={logout}>Log out</button>
          <button type="button" onClick={() => setPanel("practice")}>✏️ Practice</button>
          <select
            value={level}
            onChange={(e) => {
              setLevel(e.target.value);
              localStorage.setItem("level", e.target.value);
            }}
          >
            <option value="easy">Beginner</option>
            <option value="medium">Elementary</option>
            <option value="hard">Intermediate</option>
          </select>
        </div>
        {panel === "practice" && (
          <div className="card">
            <Practice level={level} />
          </div>
        )}
        {panel === "quiz" && (
          <div className="card">
            <Quiz />
          </div>
        )}

        {panel === "words" && (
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
        )}

        {panel === null && (
          <>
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
                <div key={index} className="card">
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
            {loading && <p>Buddy is thinking...</p>}

            <form onSubmit={sendMessage}>
              <input
                value={input}
                onChange={(event) => setInput(event.target.value)}
                placeholder="Type a message"
              />
              <button type="button" onClick={() => listen("de-DE")}>🎤 German</button>
              <button type="button" onClick={() => listen("en-IN")}>🎤 English</button>
              <button type="submit" disabled={loading}>Send</button>
            </form>
          </>
        )}
      </main>
    </div>
  );
}

export default App;