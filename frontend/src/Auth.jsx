import { API_URL } from "./config";
import { useState } from "react";
import App from "./App";

function Auth() {
  const [token, setToken] = useState(localStorage.getItem("token"));
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(path) {
    setError("Please wait, the server may take a minute to wake up...");
    try {
      const response = await fetch(`${API_URL}/api/${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const data = await response.json();
      if (!response.ok) {
        setError(typeof data.detail === "string" ? data.detail
          : "Username needs 3+ characters and password 8+.");
      } else if (path === "register") {
        await submit("login");
      } else {
        localStorage.setItem("token", data.token);
        setToken(data.token);
      }
    } catch {
      setError("Could not reach the server.");
    }
  }

  if (token) return <App />;

  return (
    <main>
      <h1>DeutschBuddy</h1>
      <div className="card">
        <p><input placeholder="Username" value={username}
          onChange={(e) => setUsername(e.target.value)} /></p>
        <p><input type="password" placeholder="Password" value={password}
          onChange={(e) => setPassword(e.target.value)} /></p>
        <button type="button" onClick={() => submit("login")}>Log in</button>{" "}
        <button type="button" onClick={() => submit("register")}>Register</button>
        <p>{error}</p>
      </div>
    </main>
  );
}

export default Auth;