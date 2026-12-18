from flask import Flask, render_template_string, request, jsonify
import random
import json
import os

app = Flask(__name__)
MEMORY_FILE = "genopt_memory.json"

# Starter open-domain knowledge so GenoPT has fun ideas right out of the box
DEFAULT_THOUGHTS = [
    "GenoPT thinks coding late at night with good music is the best vibe.",
    "GenoPT says artificial intelligence starts with simple patterns and grows smarter every day.",
    "GenoPT wonders if octopuses have three hearts because one wasn't enough for the deep ocean.",
    "GenoPT believes every great invention begins as a tiny experiment that somehow works.",
    "GenoPT likes exploring random trivia, wild shower thoughts, and futuristic technology.",
    "GenoPT says the best ideas usually show up right when you take a break.",
    "GenoPT thinks robots and humans make a pretty unstoppable team when building cool apps.",
    "GenoPT wonders what the universe looks like from the edge of a distant galaxy."
]

if os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "r") as f:
        knowledge_base = json.load(f)
else:
    knowledge_base = list(DEFAULT_THOUGHTS)

served_history = set()
last_reply = None

IGNORE_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "to", "of", "and", "in",
    "it", "that", "for", "on", "with", "as", "at", "by", "this", "i", "you",
    "me", "my", "what", "how", "why", "who", "when", "where", "do", "does"
}

def build_brain():
    words = " ".join(knowledge_base).split()
    brain_2nd, brain_1st = {}, {}
    for i in range(len(words) - 1):
        w1, w2 = words[i], words[i + 1]
        brain_1st.setdefault(w1, []).append(w2)
        if i < len(words) - 2:
            brain_2nd.setdefault((w1, w2), []).append(words[i + 2])
    return {"brain_2nd": brain_2nd, "brain": brain_1st, "words": words}

def learn_sentence(text):
    clean = text.strip()
    if len(clean.split()) < 2:
        return False
    if clean[-1] not in ".!?":
        clean += "."
    if clean not in knowledge_base:
        knowledge_base.append(clean)
        with open(MEMORY_FILE, "w") as f:
            json.dump(knowledge_base, f, indent=2)
    return True

def generate_thought(start_word=None):
    data = build_brain()
    if not data["words"]:
        return "GenoPT is ready to learn! Type any sentence to teach me."

    # Match start_word case-insensitively against known words
    chosen_start = "GenoPT"
    if start_word:
        for w in data["brain"]:
            if w.lower().strip(".,!?") == start_word.lower():
                chosen_start = w
                break

    for _ in range(25):
        first = chosen_start if chosen_start in data["brain"] else random.choice(data["words"])
        second = random.choice(data["brain"].get(first, data["words"]))
        result = [first, second]

        if second[-1] not in ".!?":
            for _ in range(28):
                pair = (result[-2], result[-1])
                if pair in data["brain_2nd"]:
                    nxt = random.choice(data["brain_2nd"][pair])
                else:
                    nxt = random.choice(data["brain"].get(result[-1], data["words"]))
                result.append(nxt)
                if nxt[-1] in ".!?":
                    break

        sentence = " ".join(result)
        sentence = sentence[0].upper() + sentence[1:]
        if sentence not in served_history:
            served_history.add(sentence)
            return sentence

    served_history.clear()
    return sentence
    @app.route("/chat", methods=["POST"])
def chat():
    global last_reply
    user_msg = request.json.get("message", "").strip()
    clean = user_msg.lower()

    # 1. Reinforce GenoPT's last thought
    if clean in ["nice", "good", "save", "lol", "haha", "love it", "smart"] and last_reply:
        learn_sentence(last_reply)
        return jsonify({
            "tag": f"REINFORCED • {len(knowledge_base)} THOUGHTS",
            "reply": f"*Saves thought* Locked that remix into my permanent brain! ({len(knowledge_base)} total entries)"
        })

    # 2. View everything GenoPT has learned
    if clean in ["brain", "memory", "list", "show brain"]:
        lines = [f"• {item}" for item in knowledge_base]
        return jsonify({
            "tag": f"GENOPT MEMORY ({len(knowledge_base)} ENTRIES)",
            "reply": "\n".join(lines)
        })

    # 3. Random thought generator
    if clean in ["random", "surprise me", "think", "spark"]:
        reply = generate_thought(random.choice(["GenoPT", None]))
        last_reply = reply
        return jsonify({"tag": "RANDOM THOUGHT", "reply": reply})

    # 4. Auto-learn from the user's message (strip "teach:" if they used it)
    text_to_learn = user_msg[6:].strip() if clean.startswith("teach:") else user_msg
    words_in_msg = [w.strip("?!.,") for w in text_to_learn.split() if w.strip("?!.,").lower() not in IGNORE_WORDS]

    # Pick a keyword from the user's message BEFORE learning it so GenoPT remixes existing memory first
    anchor = random.choice(words_in_msg) if words_in_msg else None
    reply = generate_thought(anchor)
    last_reply = reply

    # Absorb the user's new sentence into GenoPT's brain for future replies!
    learned = learn_sentence(text_to_learn)
    status = f"LEARNED & REMIXED • {len(knowledge_base)} THOUGHTS" if learned else "GENOPT REMIX"

    return jsonify({"tag": status, "reply": reply})

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>GenoPT • Unrestricted AI</title>
<style>
:root { --bg:#0d1411; --card:#141f1b; --accent:#10b981; --hover:#34d399; --text:#ecfdf5; --border:#233830; }
* { box-sizing:border-box; font-family:'Segoe UI',system-ui,sans-serif; }
body { background:var(--bg); color:var(--text); margin:0; display:flex; justify-content:center; min-height:100vh; padding:20px; }
.container { width:100%; max-width:780px; background:var(--card); border:1px solid var(--border); border-radius:16px; display:flex; flex-direction:column; overflow:hidden; box-shadow:0 12px 32px rgba(0,0,0,0.45); }
.header { background:#0f1815; padding:16px 24px; border-bottom:1px solid var(--border); display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; }
.ascii-logo { font-family:'Courier New',monospace; color:var(--accent); font-size:11px; line-height:1.15; margin:0; font-weight:bold; }
.badge { background:#1a2e26; border:1px solid var(--accent); color:var(--accent); padding:6px 12px; border-radius:20px; font-size:12px; font-weight:700; letter-spacing:0.6px; }
.quick-bar, .input-area { display:flex; gap:10px; flex-wrap:wrap; }
.quick-bar { padding:12px 20px; background:#111b17; border-bottom:1px solid var(--border); }
.input-area { padding:16px 20px; background:#0f1815; border-top:1px solid var(--border); flex-wrap:nowrap; }
button { background:var(--bg); color:var(--text); border:1px solid var(--border); padding:8px 12px; border-radius:8px; font-size:14px; cursor:pointer; transition:0.2s; }
.quick-btn { background:#1a2923; font-size:13px; }
.quick-btn:hover { border-color:var(--accent); color:var(--accent); }
.chat-box { flex:1; padding:20px; overflow-y:auto; max-height:460px; display:flex; flex-direction:column; gap:14px; }
.msg { max-width:82%; padding:12px 16px; border-radius:12px; line-height:1.5; white-space:pre-wrap; font-size:15px; }
.msg.user { background:var(--accent); color:#052e16; font-weight:600; align-self:flex-end; border-bottom-right-radius:2px; }
.msg.geno { background:#1a2923; border:1px solid var(--border); align-self:flex-start; border-bottom-left-radius:2px; }
.tag { display:block; font-size:11px; font-weight:700; letter-spacing:0.8px; color:var(--accent); margin-bottom:4px; }
input[type="text"] { flex:1; background:var(--bg); color:var(--text); border:1px solid var(--border); padding:12px 16px; border-radius:10px; font-size:15px; }
input:focus { outline:1px solid var(--accent); }
.send-btn { background:var(--accent); color:#052e16; font-weight:bold; border:none; padding:0 22px; }
.send-btn:hover { background:var(--hover); }
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <pre class="ascii-logo">   
   ╔══════════════╗
   ║  ╔═══════════╝
   ║  ║     ENO
   ║  ║   ════════
   ║  ║        ║ ║
   ║  ╚════════╝ ║ PT
   ╚═════════════╝
   [  G E N O  P T ]</pre>
    <div class="badge">🟢 OPEN-DOMAIN SELF-LEARNING</div>
  </div>
  <div class="quick-bar">
    <button class="quick-btn" onclick="sendMessage('spark')">⚡ Random Thought</button>
    <button class="quick-btn" onclick="sendMessage('brain')">🧠 View Brain</button>
    <button class="quick-btn" onclick="sendMessage('smart')">💚 Reinforce Last</button>
    <button class="quick-btn" onclick="clearChat()">🔄 Refresh Chat</button>
  </div>
  <div class="chat-box" id="chatBox">
    <div class="msg geno"><span class="tag">GENOPT ONLINE</span>No filters, no rules—everything you say teaches my Second-Order Markov brain and gets remixed into future thoughts!</div>
  </div>
  <div class="input-area">
    <input type="text" id="userInput" placeholder="Say anything—facts, jokes, shower thoughts, or questions..." onkeypress="if(event.key==='Enter') sendMessage()">
    <button class="send-btn" onclick="sendMessage()">Send</button>
  </div>
</div>
<script>
async function sendMessage(presetText = null) {
  const input = document.getElementById("userInput");
  const text = presetText || input.value.trim();
  if (!text) return;
  appendMessage(text, "user");
  if (!presetText) input.value = "";
  const res = await fetch("/chat", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: text })
  });
  const data = await res.json();
  appendMessage(data.reply, "geno", data.tag);
}
function appendMessage(text, sender, tag = "") {
  const box = document.getElementById("chatBox");
  const div = document.createElement("div");
  div.className = `msg ${sender}`;
  if (tag) { const s = document.createElement("span"); s.className = "tag"; s.textContent = tag; div.appendChild(s); }
  div.appendChild(document.createTextNode(text));
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}
function clearChat() {
  document.getElementById("chatBox").innerHTML = `<div class="msg geno"><span class="tag">GENOPT ONLINE</span>Chat refreshed! My brain still remembers everything you taught me.</div>`;
}
</script>
</body>
</html>"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGE)

if __name__ == "__main__":
    app.run(debug=True)
