// TraceLink frontend.
// Security rules followed in this file (see guides/phase1/03-web-security):
//   1. Never build HTML from user data with innerHTML  -> use textContent / href properties
//   2. No secrets in frontend code                     -> the API needs none; nothing to leak
//   3. No tokens in localStorage                       -> we store nothing client-side
//   4. target=_blank links carry rel="noopener"        -> the opened page can't control ours

const input = document.getElementById("long-url");
const button = document.getElementById("shorten-btn");
const message = document.getElementById("message");
const result = document.getElementById("result");
const shortLink = document.getElementById("short-link");
const longLink = document.getElementById("long-link");
const previewLink = document.getElementById("preview-link");
const copyBtn = document.getElementById("copy-btn");

function setMessage(text, kind) {
  message.textContent = text;            // textContent, never innerHTML
  message.className = "message" + (kind ? " " + kind : "");
}

async function shorten() {
  const longUrl = input.value.trim();
  if (!longUrl) { setMessage("Enter a URL first.", "error"); return; }

  button.disabled = true;
  setMessage("Shortening…");
  result.hidden = true;

  try {
    const res = await fetch("/shorten", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ long_url: longUrl }),
    });
    const data = await res.json();

    if (!res.ok) {
      // FastAPI returns {"detail": "..."} for our HTTPExceptions,
      // and a list of errors for Pydantic validation failures (422).
      const detail = Array.isArray(data.detail) ? data.detail[0].msg : data.detail;
      setMessage(detail || "Could not shorten that URL.", "error");
      return;
    }

    // Safe rendering: properties, not HTML strings.
    shortLink.href = data.short_url;
    shortLink.textContent = data.short_url;
    longLink.textContent = data.long_url;
    previewLink.href = data.short_url + "+";
    previewLink.textContent = data.short_url + "+";

    result.hidden = false;
    setMessage("Short link created.", "ok");
  } catch (err) {
    setMessage("Network error. Is the server running?", "error");
  } finally {
    button.disabled = false;
  }
}

button.addEventListener("click", shorten);
input.addEventListener("keydown", (e) => { if (e.key === "Enter") shorten(); });
copyBtn.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(shortLink.href);
    setMessage("Copied.", "ok");
  } catch {
    setMessage("Copy failed — select the link and copy manually.", "error");
  }
});
