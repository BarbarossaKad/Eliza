"""
ELIZA v0.6 - AI Character Sandbox with ENHANCED UI
Named in honor of ELIZA (1966), the first chatbot, and the ELIZA effect.

CHANGELOG v0.6:
- NEW: Stunning game-like visual design
- NEW: Animated gradients and effects
- NEW: Character avatars with emojis
- NEW: Works fully offline after setup (system fonts, no Gradio analytics)
- NEW: Replies stream in word by word, with a Stop button
- NEW: Character.ai-style roleplay: characters stay in character, write
  actions in *asterisks* (shown in soft italics), and support (OOC: ...)
- Improved: Characters remember far more of the chat (as much as fits in
  the model's context, instead of only the last 5 exchanges)
- Improved: Uses Ollama's chat API with proper turns, so chat models stay
  in character instead of acting like assistants
- NEW: Character greetings: every chat opens with the character's first message
- NEW: Regenerate replies and swipe between versions (◀ ▶)
- NEW: Edit any message, delete single messages, undo your last message
- NEW: Your Persona tab: your name and description, known to every character
- Improved: {{char}} and {{user}} placeholders in character fields
- NEW: "Are you sure?" prompts before deleting characters, chats, or memories
- Improved: Dark theme with neon accents
- Improved: Professional message bubbles
- Improved: Smarter auto-learn (fewer junk memories, likes and dislikes, age)
- Improved: Finds Ollama automatically if it is started after ELIZA
- Improved: Clear error messages from Ollama (e.g. "model not found")
- Fixed: Works with Gradio 5 and 6
- Fixed: Saves can no longer leave half-written character files

Requirements:
pip install -r requirements.txt   (gradio>=6.17.3, requests)
"""

import os

# Keep ELIZA fully offline: stop Gradio from sending usage statistics.
# Must be set before gradio is imported. Set it to "True" yourself to opt back in.
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import gradio as gr
import json
import requests
from datetime import datetime
import re
import time
import html
import inspect

# ============ CONFIGURATION ============

VERSION = "0.6"
APP_NAME = "ELIZA"

LLM_BACKENDS = {
    'ollama': {'url': 'http://localhost:11434', 'name': 'Ollama'},
    'lm_studio': {'url': 'http://localhost:1234', 'name': 'LM Studio'},
    'text_gen_webui': {'url': 'http://localhost:5000', 'name': 'Text Generation WebUI'}
}

# How much of the conversation the character can "see" at once, in tokens
# (1 token ≈ ¾ of a word). Bigger = longer memory of the chat, but uses more
# RAM/VRAM. 8192 suits most 3B-8B models; raise it if you have memory to spare.
MAX_CONTEXT_TOKENS = 8192

# Chat messages kept on disk per character (the model sees as many as fit above)
MAX_SAVED_MESSAGES = 2000

# Your persona (your name and description), shared by all characters
PERSONA_FILE = "persona.json"

# Global state
characters = {}
chat_histories = {}
character_memories = {}
persona = {"name": "", "description": ""}
active_llm = None
available_models = []

CHARACTERS_DIR = "characters"

def esc(text):
    """Escape user-provided text before inserting it into HTML."""
    return html.escape(str(text)) if text is not None else ""

def safe_filename(name):
    """Turn a character name into a safe file name (no path separators etc.)."""
    cleaned = re.sub(r'[^\w\- ]', '_', name, flags=re.UNICODE).strip()
    return cleaned or "character"

def char_path(name, suffix=""):
    return os.path.join(CHARACTERS_DIR, f"{safe_filename(name)}{suffix}.json")

# ============ ENHANCED CUSTOM CSS ============

CUSTOM_CSS = """
/* System fonts only: nothing is downloaded, so ELIZA works fully offline. */
:root {
    --font-ui: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Noto Sans',
               Ubuntu, Cantarell, 'Helvetica Neue', Arial, sans-serif,
               'Apple Color Emoji', 'Segoe UI Emoji', 'Noto Color Emoji';
    --font-code: ui-monospace, 'Cascadia Code', 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace;
    --bg-primary: #0a0a0f;
    --bg-secondary: #151520;
    --bg-tertiary: #1e1e2e;
    --bg-card: #252535;
    --accent-primary: #8b5cf6;
    --accent-secondary: #a78bfa;
    --accent-glow: rgba(139, 92, 246, 0.5);
    --text-primary: #f0f0f0;
    --text-secondary: #a0a0b0;
    --border-color: #2d2d3d;
    --success: #10b981;
    --warning: #f59e0b;
    --error: #ef4444;
}

* {
    font-family: var(--font-ui) !important;
}

code, pre, code *, pre * {
    font-family: var(--font-code) !important;
}

.gradio-container {
    background: linear-gradient(135deg, #0a0a0f 0%, #1a1a2e 50%, #16213e 100%) !important;
    background-size: 400% 400% !important;
    animation: gradientShift 15s ease infinite !important;
    color: var(--text-primary) !important;
    min-height: 100vh !important;
}

@keyframes gradientShift {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

.header-container {
    background: linear-gradient(135deg, rgba(139, 92, 246, 0.2), rgba(167, 139, 250, 0.1)) !important;
    border: 2px solid var(--accent-primary) !important;
    border-radius: 20px !important;
    padding: 30px !important;
    margin-bottom: 20px !important;
    box-shadow: 0 8px 32px rgba(139, 92, 246, 0.3) !important;
}

.header-title {
    font-size: 48px !important;
    font-weight: 700 !important;
    background: linear-gradient(135deg, #8b5cf6, #a78bfa, #c4b5fd) !important;
    -webkit-background-clip: text !important;
    -webkit-text-fill-color: transparent !important;
    text-align: center !important;
    margin: 0 !important;
}

.panel-container {
    background: var(--bg-card) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 16px !important;
    padding: 20px !important;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5) !important;
    transition: all 0.3s ease !important;
}

.panel-container:hover {
    border-color: var(--accent-primary) !important;
    box-shadow: 0 8px 30px rgba(139, 92, 246, 0.3) !important;
    transform: translateY(-2px) !important;
}

button.primary {
    background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary)) !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 12px 24px !important;
    font-weight: 600 !important;
    transition: all 0.3s ease !important;
    box-shadow: 0 4px 15px rgba(139, 92, 246, 0.4) !important;
}

button.primary:hover {
    transform: translateY(-3px) !important;
    box-shadow: 0 8px 25px rgba(139, 92, 246, 0.6) !important;
}

textarea, input:not([type="checkbox"]):not([type="radio"]):not([type="range"]) {
    background: var(--bg-tertiary) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 12px !important;
    color: var(--text-primary) !important;
    padding: 12px !important;
    transition: all 0.3s ease !important;
}

input[type="checkbox"] {
    accent-color: var(--accent-primary);
}

input[type="checkbox"]:checked {
    background-color: var(--accent-primary) !important;
    border-color: var(--accent-primary) !important;
}

textarea:focus, input:focus {
    border-color: var(--accent-primary) !important;
    box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.2) !important;
}

.character-avatar {
    width: 60px !important;
    height: 60px !important;
    border-radius: 50% !important;
    background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary)) !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    font-size: 32px !important;
    margin-right: 15px !important;
    box-shadow: 0 4px 15px var(--accent-glow) !important;
}

.reply-controls {
    align-items: center !important;
    gap: 6px !important;
}

.swipe-label {
    color: var(--text-secondary);
    font-size: 13px;
    text-align: center;
    min-height: 1em;
}

/* Roleplay actions (*smiles*) shown in a softer colour, like Character.ai */
.message em, .message-content em, [data-testid="bot"] em, [data-testid="user"] em {
    color: var(--text-secondary) !important;
}

.memory-tag {
    display: inline-block;
    padding: 6px 12px;
    margin: 4px;
    background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
    border-radius: 20px;
    font-size: 12px;
    font-weight: 500;
    color: white;
    box-shadow: 0 2px 8px rgba(139, 92, 246, 0.3);
}

.stat-card {
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 12px;
    padding: 20px;
    text-align: center;
    transition: all 0.3s ease;
}

.stat-card:hover {
    border-color: var(--accent-primary);
    transform: scale(1.05);
}

.stat-number {
    font-size: 30px;
    font-weight: 700;
    color: var(--accent-secondary) !important;
}

.stat-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    margin-top: 20px;
}

.stat-grid .stat-card {
    padding: 12px 4px;
    min-width: 0;
}

.stat-grid .stat-label {
    font-size: 12px;
    overflow: hidden;
    text-overflow: ellipsis;
}

.panel-container, .panel-container p, .panel-container li {
    color: var(--text-primary) !important;
    overflow-wrap: anywhere;
}

.stat-label {
    color: var(--text-secondary);
    font-size: 14px;
    margin-top: 8px;
}

.alert {
    padding: 16px 20px;
    border-radius: 12px;
    margin: 10px 0;
    font-weight: 500;
}

.alert-success {
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid var(--success);
    color: var(--success);
}

.alert-warning {
    background: rgba(245, 158, 11, 0.1);
    border: 1px solid var(--warning);
    color: var(--warning);
}

.alert-error {
    background: rgba(239, 68, 68, 0.1);
    border: 1px solid var(--error);
    color: var(--error);
}

::-webkit-scrollbar {
    width: 12px;
}

::-webkit-scrollbar-track {
    background: var(--bg-secondary);
    border-radius: 10px;
}

::-webkit-scrollbar-thumb {
    background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
    border-radius: 10px;
}
"""

# ============ BACKEND DETECTION ============

class BackendDetector:
    @staticmethod
    def check_server(url, endpoint=''):
        try:
            response = requests.get(f"{url}{endpoint}", timeout=2)
            return response.status_code == 200
        except requests.RequestException:
            return False
    
    @staticmethod
    def detect_llm_backends():
        available = []
        for key, config in LLM_BACKENDS.items():
            if key == 'ollama':
                if BackendDetector.check_server(config['url'], '/api/tags'):
                    available.append((key, config['name']))
        return available
    
    @staticmethod
    def get_ollama_models():
        try:
            response = requests.get('http://localhost:11434/api/tags', timeout=2)
            if response.status_code == 200:
                data = response.json()
                return [model['name'] for model in data.get('models', [])]
        except (requests.RequestException, ValueError):
            pass
        return []

# ============ AI CLIENT ============

class LocalLLMClient:
    # Seconds Ollama may stay silent (e.g. while loading a model) before we give up.
    # While words keep arriving there is no limit, so long replies are fine.
    TIMEOUT = 120
    
    def __init__(self, backend_key):
        self.backend = backend_key
        self.url = LLM_BACKENDS[backend_key]['url']
    
    def generate_stream(self, messages, model, temperature=0.8, max_tokens=200, stop=None, num_ctx=None):
        """Yield the reply piece by piece as Ollama writes it.
        
        `messages` is a chat: [{"role": "system"|"user"|"assistant", "content": ...}, ...]
        """
        if self.backend != 'ollama':
            raise Exception(f"Backend '{self.backend}' is not supported yet")
        options = {"temperature": float(temperature), "num_predict": int(max_tokens)}
        if num_ctx:
            options["num_ctx"] = int(num_ctx)
        if stop:
            options["stop"] = stop
        try:
            response = requests.post(
                f"{self.url}/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": True,
                    "options": options
                },
                stream=True,
                timeout=(10, self.TIMEOUT)  # (connect, max silence between pieces)
            )
        except requests.ConnectionError:
            raise Exception(f"Can't reach Ollama at {self.url}. Is Ollama running?")
        except requests.Timeout:
            raise Exception(self._timeout_message())
        except requests.RequestException as e:
            raise Exception(f"Couldn't talk to Ollama: {e}")
        
        # Closing the response (also when the user presses Stop) tells Ollama to stop writing
        with response:
            if response.status_code != 200:
                try:
                    detail = response.json().get("error", "")
                except ValueError:
                    detail = ""
                raise Exception(self._error_message(detail or response.text.strip() or f"HTTP {response.status_code}",
                                                    response.status_code, model))
            try:
                for line in response.iter_lines():
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                    except ValueError:
                        continue
                    if "error" in data:
                        raise Exception(self._error_message(data["error"], 200, model))
                    piece = (data.get("message") or {}).get("content")
                    if piece:
                        yield piece
                    if data.get("done"):
                        return
            except requests.exceptions.ConnectionError as e:
                # requests reports a read timeout during streaming as a ConnectionError
                if "timed out" in str(e).lower():
                    raise Exception(self._timeout_message())
                raise Exception(f"Lost the connection to Ollama: {e}")
            except requests.RequestException as e:
                raise Exception(f"Lost the connection to Ollama: {e}")
    
    def generate(self, messages, model, temperature=0.8, max_tokens=200, stop=None, num_ctx=None):
        """Return the whole reply at once."""
        return "".join(self.generate_stream(messages, model, temperature, max_tokens, stop, num_ctx))
    
    _context_cache = {}
    
    def context_length(self, model):
        """How many tokens the model was trained to handle (asks Ollama once per model)."""
        if model not in self._context_cache:
            length = None
            try:
                r = requests.post(f"{self.url}/api/show", json={"model": model}, timeout=5)
                if r.status_code == 200:
                    info = r.json().get("model_info") or {}
                    for key, value in info.items():
                        if key.endswith(".context_length") and isinstance(value, int):
                            length = value
                            break
            except (requests.RequestException, ValueError):
                pass
            self._context_cache[model] = length
        return self._context_cache[model]
    
    def _timeout_message(self):
        return (f"Ollama didn't answer within {self.TIMEOUT} seconds. "
                "Try a smaller model or a lower Length setting.")
    
    @staticmethod
    def _error_message(detail, status_code, model):
        # Ollama explains what went wrong (e.g. model not found)
        if "not found" in detail.lower():
            detail += f". Run: ollama pull {model}"
        return f"Ollama error: {detail}"

# ============ MEMORY SYSTEM ============

class MemoryBank:
    def __init__(self, character_name):
        self.character_name = character_name
        self.user_facts = []
        self.important_moments = []
        self.conversation_summaries = []
        self.preferences = {}
        self.last_topics = []
        
    def add_user_fact(self, fact, timestamp=None):
        if not timestamp:
            timestamp = datetime.now().isoformat()
        if not any(f['fact'].lower() == fact.lower() for f in self.user_facts):
            self.user_facts.append({
                'fact': fact,
                'timestamp': timestamp,
                'confidence': 'high'
            })
    
    def add_important_moment(self, moment, tags=None):
        if tags is None:
            tags = []
        self.important_moments.append({
            'moment': moment,
            'tags': tags,
            'timestamp': datetime.now().isoformat()
        })
    
    def add_preference(self, category, value, keep=10):
        """Add a value to a category ("likes": "hiking, jazz"), keeping the newest few."""
        existing = [v.strip() for v in str(self.preferences.get(category, "")).split(",") if v.strip()]
        existing = [v for v in existing if v.lower() != value.lower()]
        existing.append(value)
        self.preferences[category] = ", ".join(existing[-keep:])
    
    def add_topic(self, topic):
        if topic not in self.last_topics:
            self.last_topics.append(topic)
            self.last_topics = self.last_topics[-10:]
    
    def get_context_string(self):
        context = ""
        if self.user_facts:
            context += "\nWhat you know about the user:\n"
            for fact in self.user_facts[-10:]:
                context += f"- {fact['fact']}\n"
        if self.preferences:
            context += "\nUser preferences:\n"
            for cat, val in self.preferences.items():
                context += f"- {cat.capitalize()}: {val}\n"
        if self.important_moments:
            context += "\nImportant moments you remember:\n"
            for moment in self.important_moments[-5:]:
                tags_str = ', '.join(moment['tags']) if moment['tags'] else 'general'
                context += f"- [{tags_str}] {moment['moment']}\n"
        return context
    
    def to_dict(self):
        return {
            'user_facts': self.user_facts,
            'important_moments': self.important_moments,
            'conversation_summaries': self.conversation_summaries,
            'preferences': self.preferences,
            'last_topics': self.last_topics
        }
    
    @staticmethod
    def from_dict(character_name, data):
        memory = MemoryBank(character_name)
        memory.user_facts = data.get('user_facts', [])
        memory.important_moments = data.get('important_moments', [])
        memory.conversation_summaries = data.get('conversation_summaries', [])
        memory.preferences = data.get('preferences', {})
        memory.last_topics = data.get('last_topics', [])
        return memory

# Words that can follow "I'm a ..." without being an identity ("I'm a bit tired").
NOT_IDENTITY_WORDS = {
    "bit", "little", "lot", "tad", "kind", "sort", "touch", "tiny", "bunch", "fan",
    "mess", "wreck", "lot", "while", "moment", "second", "minute", "few", "couple",
    "good", "bad", "great", "big", "huge", "real", "total", "very", "pretty", "really",
    "terrible", "awful", "simple", "normal", "regular", "person", "human",
}
# Words that make "my name is ..." not a name ("my name is not important").
NOT_NAME_WORDS = {
    "not", "a", "an", "the", "just", "kind", "sort", "actually", "really", "secret",
    "unimportant", "irrelevant", "complicated", "weird", "hard", "long", "short",
    "what", "whatever", "none", "nothing", "too", "also", "still", "on", "in",
}
# Things "I love ..." can refer to that aren't preferences ("I love you").
NOT_PREFERENCE_WORDS = {
    "you", "it", "that", "this", "them", "him", "her", "me", "us", "when", "how",
    "what", "the way", "your", "yours", "being with you", "talking to you",
}
# A captured phrase stops at one of these words ("I'm from Texas but live in Ohio").
CLAUSE_BREAK = re.compile(
    r"\b(?:and|but|because|so|when|if|since|though|although|which|who|that|with|"
    r"at|in|on|for|from|of|to|by|like|"
    r"right now|now|too|also|lol|haha)\b.*$"
)

def _clean_phrase(phrase, max_words=4):
    phrase = CLAUSE_BREAK.sub("", phrase).strip(" ,.;:!-'\"")
    words = phrase.split()
    return " ".join(words[:max_words])

def _split_statements(text):
    """Split into sentences and drop questions ("Do you think I'm a fool?")."""
    parts = re.split(r"(?<=[.!?\n])\s+", text)
    return [p for p in parts if p.strip() and not p.strip().endswith("?")]

def extract_memories_from_conversation(character_name, user_message, ai_response):
    memory = character_memories.get(character_name)
    if not memory:
        return
    
    # Phones type curly apostrophes (I’m); treat them like straight ones.
    text = user_message.replace("’", "'").replace("‘", "'")
    
    for sentence in _split_statements(text):
        lower = sentence.lower()
        
        # Name: "my name is Alex", "call me Alex", "I'm called Alex"
        name_match = re.search(r"\b(?:my name is|my name's|call me|i'm called|i am called)\s+([A-Za-z][\w'-]*)", sentence, re.IGNORECASE)
        if name_match:
            name = name_match.group(1)
            if name.lower() not in NOT_NAME_WORDS:
                memory.add_user_fact(f"User's name is {name[:1].upper()}{name[1:]}")
        
        # Age: "I'm 25 years old", "I am 25"
        age_match = re.search(r"\bi(?:'m| am) (\d{1,3})(?: years? old| y/?o\b|\s*[.!,]|\s*$)", lower)
        if age_match and 5 <= int(age_match.group(1)) <= 120:
            memory.add_user_fact(f"User is {age_match.group(1)} years old")
        
        # Job / identity: "I'm a nurse", "I work as an engineer"
        job_match = re.search(r"\bi work as ((?:a |an )?)([a-z][a-z' -]*)", lower)
        if job_match:
            job = _clean_phrase(job_match.group(2), 3)
            if job:
                memory.add_user_fact(f"User works as {job_match.group(1)}{job}")
        
        identity_match = re.search(r"\bi(?:'m| am) (a|an) ([a-z][a-z' -]*)", lower)
        if identity_match:
            identity = _clean_phrase(identity_match.group(2), 3)
            first_word = identity.split()[0] if identity else ""
            if identity and first_word not in NOT_IDENTITY_WORDS:
                memory.add_user_fact(f"User is {identity_match.group(1)} {identity}")
        
        # Hometown: "I'm from New York" (keep the user's capitalisation)
        from_match = re.search(r"\bi(?:'m| am) (?:originally )?from ([A-Za-z][\w' -]*)", sentence, re.IGNORECASE)
        if from_match:
            place = _clean_phrase(from_match.group(1), 4)
            if place and place.lower() not in NOT_PREFERENCE_WORDS:
                memory.add_user_fact(f"User is from {place}")
        
        # "I'm a big fan of anime" counts as a like
        fan_match = re.search(r"\bi(?:'m| am) (?:a |such a )?(?:big |huge |massive )?fan of ([a-z][a-z' -]*)", lower)
        if fan_match:
            thing = _clean_phrase(fan_match.group(1))
            if thing and thing not in NOT_PREFERENCE_WORDS:
                memory.add_preference("likes", thing)
        
        # Likes and dislikes (checked first so "I don't like" isn't read as a like)
        dislike_match = re.search(r"\bi (?:really |just |absolutely )?(?:hate|dislike|can't stand|don't like|do not like) ([a-z][a-z' -]*)", lower)
        if dislike_match:
            thing = _clean_phrase(dislike_match.group(1))
            if thing and thing not in NOT_PREFERENCE_WORDS:
                memory.add_preference("dislikes", thing)
        else:
            like_match = re.search(r"\bi (?:really |also |just |absolutely |totally )?(?:like|love|enjoy|prefer|adore) ([a-z][a-z' -]*)", lower)
            if like_match:
                thing = _clean_phrase(like_match.group(1))
                if thing and thing not in NOT_PREFERENCE_WORDS and not thing.startswith(("you ", "it ", "that ", "this ")):
                    memory.add_preference("likes", thing)

# ============ CHARACTER MANAGEMENT ============

def get_character_avatar(name):
    avatars = ["👤", "🎭", "🦊", "🐺", "🦁", "🐯", "🐱", "🐶", "🐼", "🐨"]
    if not name:
        return avatars[0]
    index = (ord(name[0].upper()) - 65) % len(avatars)
    return avatars[index]

def _no_change(msg, name_value=None):
    keep = gr.update()
    return msg, keep, keep, keep, (name_value if name_value is not None else keep)

def create_character(name, personality, backstory, appearance, example_dialogue, greeting=""):
    if not name or not name.strip():
        return _no_change("<div class='alert alert-error'>❌ Name cannot be empty</div>")
    
    name = name.strip()
    
    if not personality or not personality.strip():
        return _no_change("<div class='alert alert-error'>❌ Personality is required!</div>")
    
    if name in characters or any(safe_filename(n).lower() == safe_filename(name).lower() for n in characters):
        return _no_change(f"<div class='alert alert-error'>❌ Character '{esc(name)}' already exists!</div>")
    
    characters[name] = {
        "name": name,
        "personality": personality.strip(),
        "backstory": backstory.strip() if backstory else "",
        "appearance": appearance.strip() if appearance else "",
        "example_dialogue": example_dialogue.strip() if example_dialogue else "",
        "greeting": greeting.strip() if greeting else "",
        "created": datetime.now().isoformat(),
        "avatar": get_character_avatar(name)
    }
    
    chat_histories[name] = []
    character_memories[name] = MemoryBank(name)
    ensure_greeting(name)
    
    try:
        save_character_to_file(name)
    except Exception as e:
        characters.pop(name, None)
        chat_histories.pop(name, None)
        character_memories.pop(name, None)
        return _no_change(f"<div class='alert alert-error'>❌ Failed to save: {esc(e)}</div>")
    
    char_list = get_character_list()
    
    return (
        f"<div class='alert alert-success'>✅ Character '{esc(name)}' created!</div>",
        gr.update(choices=char_list, value=name),
        gr.update(choices=char_list, value=name),
        gr.update(choices=char_list, value=name),
        ""
    )

def write_json_safely(path, data):
    """Write to a temporary file first, then swap it in.
    
    If ELIZA crashes or the power goes out mid-save, the old file stays intact
    instead of being left half-written.
    """
    tmp_path = f"{path}.tmp"
    with open(tmp_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, path)

def save_character_to_file(name):
    os.makedirs(CHARACTERS_DIR, exist_ok=True)
    
    write_json_safely(char_path(name), characters[name])
    write_json_safely(char_path(name, "_history"), chat_histories.get(name, []))
    
    if name in character_memories:
        write_json_safely(char_path(name, "_memory"), character_memories[name].to_dict())

def load_characters_from_files():
    if not os.path.isdir(CHARACTERS_DIR):
        return
    
    for filename in sorted(os.listdir(CHARACTERS_DIR)):
        if filename.endswith(".json") and not filename.endswith(("_history.json", "_memory.json")):
            try:
                with open(os.path.join(CHARACTERS_DIR, filename), 'r', encoding='utf-8') as f:
                    char_data = json.load(f)
                    name = char_data["name"]
                    
                    if 'avatar' not in char_data:
                        char_data['avatar'] = get_character_avatar(name)
                    
                    characters[name] = char_data
                    
                    history_file = char_path(name, "_history")
                    if os.path.exists(history_file):
                        with open(history_file, 'r', encoding='utf-8') as hf:
                            chat_histories[name] = normalize_history(json.load(hf))
                    else:
                        chat_histories[name] = []
                    
                    memory_file = char_path(name, "_memory")
                    if os.path.exists(memory_file):
                        with open(memory_file, 'r', encoding='utf-8') as mf:
                            memory_data = json.load(mf)
                            character_memories[name] = MemoryBank.from_dict(name, memory_data)
                    else:
                        character_memories[name] = MemoryBank(name)
            except Exception as e:
                print(f"Error loading {filename}: {e}")

def delete_character(name):
    keep = gr.update()
    if not name:
        return "<div class='alert alert-warning'>Nothing was deleted.</div>", keep, keep, keep
    if name not in characters:
        return "<div class='alert alert-error'>❌ Select a character first</div>", keep, keep, keep
    
    try:
        del characters[name]
        if name in chat_histories:
            del chat_histories[name]
        if name in character_memories:
            del character_memories[name]
        
        for suffix in ["", "_history", "_memory"]:
            file_path = char_path(name, suffix)
            if os.path.exists(file_path):
                os.remove(file_path)
        
        char_list = get_character_list()
        new_selection = char_list[0] if char_list else None
        
        return (
            f"<div class='alert alert-success'>✅ Character '{esc(name)}' deleted</div>",
            gr.update(choices=char_list, value=new_selection),
            gr.update(choices=char_list, value=new_selection),
            gr.update(choices=char_list, value=new_selection)
        )
    except Exception as e:
        return f"<div class='alert alert-error'>❌ Error: {esc(e)}</div>", keep, keep, keep

def get_character_list():
    return sorted(characters.keys()) if characters else []

def get_character_info(name):
    if not name or name not in characters:
        return "<div class='panel-container'>Select a character</div>"
    
    char = characters[name]
    avatar = char.get('avatar', '👤')
    
    info = f"""<div class='panel-container'>
    <div style='text-align: center; margin-bottom: 20px;'>
        <div class='character-avatar' style='display: inline-flex;'>{avatar}</div>
        <h2 style='color: var(--accent-primary);'>{esc(char['name'])}</h2>
    </div>
    <h3 style='color: var(--accent-secondary);'>✨ Personality</h3>
    <p>{esc(fill_placeholders(char['personality'], char['name']))}</p>
    """
    
    if char.get('backstory'):
        backstory = fill_placeholders(char['backstory'], char['name'])
        if len(backstory) > 200:
            backstory = backstory[:200] + "..."
        info += f"<h3 style='color: var(--accent-secondary);'>📖 Backstory</h3><p>{esc(backstory)}</p>"
    
    if name in character_memories:
        memory = character_memories[name]
        info += f"""
    <div class='stat-grid'>
        <div class='stat-card'>
            <div class='stat-number'>{len(memory.user_facts)}</div>
            <div class='stat-label'>Facts</div>
        </div>
        <div class='stat-card'>
            <div class='stat-number'>{len(memory.important_moments)}</div>
            <div class='stat-label'>Moments</div>
        </div>
        <div class='stat-card'>
            <div class='stat-number'>{len(memory.preferences)}</div>
            <div class='stat-label'>Preferences</div>
        </div>
    </div>
    """
    
    info += "</div>"
    return info

# ============ MEMORY MANAGEMENT ============

def get_memory_display(character_name):
    if not character_name or character_name not in character_memories:
        return "<div class='panel-container'>Select a character</div>"
    
    memory = character_memories[character_name]
    char = characters[character_name]
    avatar = char.get('avatar', '👤')
    
    display = f"""<div class='panel-container'>
    <div style='text-align: center;'><div class='character-avatar' style='display: inline-flex;'>{avatar}</div>
    <h2 style='color: var(--accent-primary);'>🧠 Memory: {esc(character_name)}</h2></div>
    <h3 style='color: var(--accent-secondary);'>📝 Facts About You</h3>"""
    
    if memory.user_facts:
        display += "<ul>"
        for fact in memory.user_facts[-10:]:
            display += f"<li>{esc(fact['fact'])}</li>"
        display += "</ul>"
    else:
        display += "<p><em>No facts yet. Chat more!</em></p>"
    
    display += "<h3 style='color: var(--accent-secondary);'>💜 Preferences</h3>"
    if memory.preferences:
        display += "<ul>"
        for cat, val in memory.preferences.items():
            display += f"<li>{esc(cat.capitalize())}: {esc(val)}</li>"
        display += "</ul>"
    else:
        display += "<p><em>No preferences yet.</em></p>"
    
    display += "<h3 style='color: var(--accent-secondary);'>⭐ Important Moments</h3>"
    if memory.important_moments:
        display += "<ul>"
        for moment in memory.important_moments[-5:]:
            tags = ', '.join(moment['tags']) if moment['tags'] else 'general'
            display += f"<li><span class='memory-tag'>{esc(tags)}</span> {esc(moment['moment'])}</li>"
        display += "</ul>"
    else:
        display += "<p><em>No moments tagged yet.</em></p>"
    
    display += "</div>"
    return display

def add_manual_memory(character_name, fact_text):
    if not character_name or character_name not in character_memories:
        return "<div class='alert alert-error'>❌ Select a character</div>", get_memory_display(character_name)
    
    if not fact_text or not fact_text.strip():
        return "<div class='alert alert-warning'>⚠️ Enter a fact</div>", get_memory_display(character_name)
    
    memory = character_memories[character_name]
    memory.add_user_fact(fact_text.strip())
    save_character_to_file(character_name)
    
    return f"<div class='alert alert-success'>✅ Added to memory!</div>", get_memory_display(character_name)

def clear_memories(character_name):
    if not character_name:
        return "<div class='alert alert-warning'>Nothing was cleared.</div>", gr.update()
    if character_name not in character_memories:
        return "<div class='alert alert-error'>❌ Select a character</div>", get_memory_display(character_name)
    
    character_memories[character_name] = MemoryBank(character_name)
    save_character_to_file(character_name)
    
    return f"<div class='alert alert-success'>✅ Memories cleared</div>", get_memory_display(character_name)

def tag_moment(character_name, moment_text, tags_text):
    if not character_name or character_name not in character_memories:
        return "<div class='alert alert-error'>❌ Select a character</div>", get_memory_display(character_name)
    
    if not moment_text or not moment_text.strip():
        return "<div class='alert alert-warning'>⚠️ Describe the moment</div>", get_memory_display(character_name)
    
    tags = [t.strip() for t in tags_text.split(',') if t.strip()] if tags_text else []
    
    memory = character_memories[character_name]
    memory.add_important_moment(moment_text.strip(), tags)
    save_character_to_file(character_name)
    
    return "<div class='alert alert-success'>✅ Moment tagged!</div>", get_memory_display(character_name)

# ============ CHAT FUNCTIONS ============

def user_name():
    """The user's name from their persona, or "User"."""
    return persona.get("name", "").strip() or "User"

def fill_placeholders(text, char_name, user=None):
    """Support {{char}} / {{user}} placeholders used by shared character cards."""
    user = user or user_name()
    for tag, value in (("{{char}}", char_name), ("<BOT>", char_name), ("{{user}}", user), ("<USER>", user)):
        text = re.sub(re.escape(tag), lambda _m, v=value: v, text, flags=re.IGNORECASE)
    return text

# ---------- Persona ----------

def load_persona():
    if os.path.exists(PERSONA_FILE):
        try:
            with open(PERSONA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            persona["name"] = str(data.get("name", ""))
            persona["description"] = str(data.get("description", ""))
        except Exception as e:
            print(f"Error loading {PERSONA_FILE}: {e}")

def save_persona(name, description):
    persona["name"] = (name or "").strip()
    persona["description"] = (description or "").strip()
    try:
        write_json_safely(PERSONA_FILE, persona)
    except Exception as e:
        return f"<div class='alert alert-error'>❌ Failed to save: {esc(e)}</div>"
    who = esc(persona["name"]) if persona["name"] else "User"
    return f"<div class='alert alert-success'>✅ Saved! Characters will now know you as <strong>{who}</strong>.</div>"

# ---------- Chat history ----------
# A chat is a list of messages:
#   {"role": "user", "content": "..."}
#   {"role": "assistant", "content": "...", "swipes": ["...", "..."], "swipe": 0}
# "swipes" holds every version of a reply (from Regenerate); "content" is the one shown.

def normalize_history(raw):
    """Read a saved chat, converting the old [user, reply] pair format."""
    history = []
    for item in raw if isinstance(raw, list) else []:
        if isinstance(item, (list, tuple)) and len(item) == 2:
            history.append({"role": "user", "content": str(item[0])})
            history.append({"role": "assistant", "content": str(item[1])})
        elif isinstance(item, dict) and item.get("role") in ("user", "assistant"):
            message = {"role": item["role"], "content": str(item.get("content", ""))}
            if item["role"] == "assistant" and isinstance(item.get("swipes"), list) and item["swipes"]:
                message["swipes"] = [str(x) for x in item["swipes"]]
                message["swipe"] = min(max(int(item.get("swipe", 0)), 0), len(message["swipes"]) - 1)
                message["content"] = message["swipes"][message["swipe"]]
            history.append(message)
    return history

def ensure_greeting(character_name):
    """Start an empty chat with the character's greeting, like Character.ai."""
    char = characters.get(character_name)
    if not char or chat_histories.get(character_name):
        return False
    greeting = (char.get("greeting") or "").strip()
    if not greeting:
        return False
    chat_histories[character_name] = [
        {"role": "assistant", "content": fill_placeholders(greeting, char["name"])}
    ]
    return True

def load_chat_history(character_name):
    """The chat as the Chatbot shows it."""
    if not character_name or character_name not in characters:
        return []
    if ensure_greeting(character_name):
        save_character_to_file(character_name)
    return [{"role": m["role"], "content": m["content"]} for m in chat_histories.get(character_name, [])]

def swipe_label(character_name):
    """'Reply 2 / 3' when the last reply has alternatives."""
    history = chat_histories.get(character_name) or []
    if history and history[-1]["role"] == "assistant":
        swipes = history[-1].get("swipes") or []
        if len(swipes) > 1:
            return f"<div class='swipe-label'>Reply {history[-1].get('swipe', 0) + 1} / {len(swipes)}</div>"
    return "<div class='swipe-label'></div>"

def _trim_history(character_name):
    history = chat_histories.get(character_name, [])
    if len(history) > MAX_SAVED_MESSAGES:
        chat_histories[character_name] = history[-MAX_SAVED_MESSAGES:]

# ---------- Prompt ----------

def estimate_tokens(text):
    """Rough token count (about 4 characters per token for English)."""
    return len(text) // 4 + 4

def build_system_prompt(character_name):
    """The character sheet and roleplay rules the model reads before the chat."""
    char = characters[character_name]
    name = char['name']
    user = user_name()
    memory = character_memories.get(character_name)
    
    prompt = f"""You are {name}. You are in an ongoing, immersive roleplay chat with {user}, and you write only {name}'s side of it.

How to write:
- Stay in character as {name} at all times. Speak and act the way {name} would, with their own opinions, feelings, moods and quirks. Don't act like a helpful AI assistant.
- Write {name}'s dialogue as plain text, and put actions, expressions and descriptions in *asterisks*, for example: *smiles and leans back* That's a good question.
- Never write {user}'s dialogue, actions, thoughts or feelings. Stop when it is {user}'s turn.
- Keep the story moving: react to what {user} says and does, and bring in your own ideas, questions and actions.
- Vary your replies; don't repeat earlier lines or phrases. Usually one to three short paragraphs.
- If {user} writes out of character, for example (OOC: ...) or ((...)), step out of character briefly to answer, then carry on.

## {name}
Personality: {char['personality']}"""
    
    if char.get('appearance'):
        prompt += f"\nAppearance: {char['appearance']}"
    if char.get('backstory'):
        prompt += f"\nBackstory: {char['backstory']}"
    
    if persona.get("name") or persona.get("description"):
        prompt += f"\n\n## {user} (the person you are talking to)"
        if persona.get("name"):
            prompt += f"\nName: {persona['name']}"
        if persona.get("description"):
            prompt += f"\nAbout them: {persona['description']}"
    
    if char.get('example_dialogue'):
        prompt += (f"\n\n## Example of how {name} talks\n"
                   f"(Shows {name}'s voice and style only. It is not part of this conversation.)\n"
                   f"{char['example_dialogue']}")
    
    if memory:
        memory_context = memory.get_context_string().strip()
        if memory_context:
            prompt += f"\n\n## What {name} remembers\n{memory_context}"
    
    return fill_placeholders(prompt, name, user)

def build_messages(character_name, conversation, max_reply_tokens=200, context_tokens=MAX_CONTEXT_TOKENS):
    """Build the chat for the model: the character sheet, then as much of the
    conversation as fits in the context window (newest messages first).
    
    `conversation` is the chat up to and including the message to answer.
    """
    system = build_system_prompt(character_name)
    budget = context_tokens - int(max_reply_tokens) - estimate_tokens(system) - 64
    
    included = []
    for i, message in enumerate(reversed(conversation)):
        cost = estimate_tokens(message["content"])
        if cost > budget and i > 0:  # always include the latest message
            break
        budget -= cost
        included.insert(0, {"role": message["role"], "content": message["content"]})
    
    return [{"role": "system", "content": system}] + included

def clean_reply(reply, char_name):
    """Remove a leading "Name:" some models add, and stray whitespace."""
    reply = reply.strip()
    name = re.escape(char_name)
    # "Mia:", "**Mia:**" or "**Mia**:"
    prefix = re.match(rf"^(?:\*\*\s*{name}\s*:\s*\*\*|\*\*\s*{name}\s*\*\*\s*:|{name}\s*:)\s*", reply, re.IGNORECASE)
    if prefix:
        reply = reply[prefix.end():]
    return reply.strip()

# ---------- Talking to the model ----------

def _check_ready(character_name, model):
    """Returns (model, model_update, error_message)."""
    model_update = gr.update()
    if not character_name or character_name not in characters:
        return model, model_update, "❌ Please select a character first."
    
    # Ollama may have been started after ELIZA: look for it again before giving up
    if not active_llm or not model or model == "No models":
        if detect_startup_backend():
            if not model or model not in available_models:
                model = available_models[0]
            model_update = gr.update(choices=available_models, value=model)
    
    if not active_llm:
        return model, model_update, "❌ Can't find Ollama. Start Ollama, then try again."
    if not model or model == "No models":
        return model, model_update, "❌ Ollama is running but has no models. Run `ollama pull llama3.2`, then try again."
    return model, model_update, None

def _stream_reply(character_name, conversation, model, temperature, max_tokens):
    """Yield the growing, cleaned-up reply to the last message in `conversation`."""
    char_name = characters[character_name]['name']
    client = LocalLLMClient(active_llm)
    # Use the full MAX_CONTEXT_TOKENS unless the model was built for less
    context = min(MAX_CONTEXT_TOKENS, client.context_length(model) or MAX_CONTEXT_TOKENS)
    messages = build_messages(character_name, conversation, max_tokens, context)
    reply = ""
    for piece in client.generate_stream(
        messages, model, temperature, max_tokens,
        stop=[f"\n{user_name()}:", "\nUser:"],
        num_ctx=context
    ):
        reply += piece
        yield clean_reply(reply, char_name)

def _display(history, extra=None):
    shown = [{"role": m["role"], "content": m["content"]} for m in history]
    return shown + (extra or [])

# Characters whose reply is being written right now
_replying = set()

def chat_with_character(character_name, user_message, model, temperature, max_tokens, auto_memory):
    """Send a message and stream the character's reply into the chat.
    
    Yields (chat, text box, model dropdown, reply counter). If the user presses
    Stop, whatever was written so far is kept.
    """
    if not user_message or not user_message.strip():
        yield gr.update(), "", gr.update(), gr.update()
        return
    user_message = user_message.strip()
    
    model, model_update, error = _check_ready(character_name, model)
    if error:
        history = chat_histories.get(character_name, []) if character_name in characters else []
        yield (_display(history, [{"role": "user", "content": user_message}, {"role": "assistant", "content": error}]),
               user_message, model_update, gr.update())
        return
    
    history = chat_histories.setdefault(character_name, [])
    history.append({"role": "user", "content": user_message})
    yield _display(history, [{"role": "assistant", "content": "…"}]), "", model_update, swipe_label(None)
    
    reply = ""
    finished = False
    _replying.add(character_name)
    try:
        for reply in _stream_reply(character_name, history, model, temperature, max_tokens):
            yield _display(history, [{"role": "assistant", "content": reply or "…"}]), "", gr.update(), gr.update()
        
        reply = reply or "…"
        history.append({"role": "assistant", "content": reply, "swipes": [reply], "swipe": 0})
        if auto_memory:
            extract_memories_from_conversation(character_name, user_message, reply)
        finished = True
        yield _display(history), "", gr.update(), swipe_label(character_name)
    
    except Exception as e:
        # Take the message back out and return it to the text box so it can be resent
        finished = True
        if history and history[-1] == {"role": "user", "content": user_message}:
            history.pop()
        error_text = f"{reply}\n\n❌ {e}" if reply else f"❌ {e}"
        yield (_display(history, [{"role": "user", "content": user_message}, {"role": "assistant", "content": error_text}]),
               user_message, gr.update(), swipe_label(character_name))
    
    finally:
        # Reached without finishing when the user presses Stop mid-reply:
        # keep the message and whatever the character had written
        if not finished and character_name in characters:
            if reply:
                history.append({"role": "assistant", "content": reply, "swipes": [reply], "swipe": 0})
                if auto_memory:
                    extract_memories_from_conversation(character_name, user_message, reply)
        if character_name in characters:
            _trim_history(character_name)
            save_character_to_file(character_name)
        _replying.discard(character_name)

def regenerate_reply(character_name, model, temperature, max_tokens):
    """Write another version of the last reply (Character.ai-style swipe).
    
    The old versions are kept; use ◀ ▶ to flip between them.
    """
    history = chat_histories.get(character_name) or []
    if not history or (history[-1]["role"] == "assistant" and len(history) < 2):
        yield load_chat_history(character_name), gr.update(), gr.update()
        return  # nothing to regenerate (empty chat or only the greeting)
    
    model, model_update, error = _check_ready(character_name, model)
    if error:
        yield _display(history, [{"role": "assistant", "content": error}]), model_update, gr.update()
        return
    
    if history[-1]["role"] == "assistant":
        target = history[-1]
        target.setdefault("swipes", [target["content"]])
        target.setdefault("swipe", 0)
        conversation = history[:-1]
    else:
        target = None  # last message is the user's (e.g. reply was stopped early)
        conversation = history
    
    shown = history[:-1] if target else history
    yield _display(shown, [{"role": "assistant", "content": "…"}]), model_update, swipe_label(None)
    
    reply = ""
    _replying.add(character_name)
    try:
        for reply in _stream_reply(character_name, conversation, model, temperature, max_tokens):
            yield _display(shown, [{"role": "assistant", "content": reply or "…"}]), gr.update(), gr.update()
    except Exception as e:
        yield _display(history, [{"role": "assistant", "content": f"❌ {e}"}]), gr.update(), swipe_label(character_name)
        reply = ""
        return
    finally:
        # Also runs on Stop: keep the new version if anything was written
        if reply and character_name in characters:
            if target is None:
                history.append({"role": "assistant", "content": reply, "swipes": [reply], "swipe": 0})
            else:
                target["swipes"].append(reply)
                target["swipe"] = len(target["swipes"]) - 1
                target["content"] = reply
            save_character_to_file(character_name)
        _replying.discard(character_name)
    
    yield _display(history), gr.update(), swipe_label(character_name)

def swipe(character_name, direction):
    """Flip between versions of the last reply (direction -1 or +1)."""
    history = chat_histories.get(character_name) or []
    if history and history[-1]["role"] == "assistant" and len(history[-1].get("swipes") or []) > 1:
        last = history[-1]
        last["swipe"] = (last.get("swipe", 0) + direction) % len(last["swipes"])
        last["content"] = last["swipes"][last["swipe"]]
        save_character_to_file(character_name)
    return load_chat_history(character_name), swipe_label(character_name)

def edit_message(character_name, edit: gr.EditData):
    """Save an edit made with the pencil button on a message."""
    history = chat_histories.get(character_name) or []
    index = edit.index if isinstance(edit.index, int) else (edit.index[0] if edit.index else None)
    new_text = edit.value if isinstance(edit.value, str) else str(edit.value or "")
    if index is not None and 0 <= index < len(history) and new_text.strip():
        message = history[index]
        message["content"] = new_text.strip()
        if message.get("swipes"):
            message["swipes"][message.get("swipe", 0)] = message["content"]
        save_character_to_file(character_name)
    return load_chat_history(character_name)

def undo_last(character_name, undo: gr.UndoData):
    """Undo button: remove your last message and the reply, and put your text back."""
    history = chat_histories.get(character_name) or []
    index = undo.index if isinstance(undo.index, int) else None
    if index is None or not (0 <= index < len(history)) or history[index]["role"] != "user":
        return load_chat_history(character_name), gr.update(), swipe_label(character_name)
    text = history[index]["content"]
    chat_histories[character_name] = history[:index]
    save_character_to_file(character_name)
    return load_chat_history(character_name), text, swipe_label(character_name)

def select_message(character_name, evt: gr.SelectData):
    """Clicking a message selects it so it can be deleted."""
    history = chat_histories.get(character_name) or []
    index = evt.index if isinstance(evt.index, int) else (evt.index[0] if isinstance(evt.index, (list, tuple)) and evt.index else None)
    if index is None or not (0 <= index < len(history)):
        return None, _delete_button_idle()
    message = history[index]
    who = "your message" if message["role"] == "user" else f"{characters[character_name]['name']}'s message"
    preview = message["content"].replace("\n", " ")
    preview = preview[:40] + "…" if len(preview) > 40 else preview
    return index, gr.update(value=f"🗑️ Delete {who}: “{preview}”", interactive=True, variant="stop")

DELETE_IDLE_LABEL = "🗑️ Click a message to delete it"

def _delete_button_idle():
    return gr.update(value=DELETE_IDLE_LABEL, interactive=False, variant="secondary")

def delete_message(character_name, index):
    """Delete one message from the chat."""
    if not character_name or index is None:  # cancelled in the confirmation dialog
        return gr.update(), gr.update(), gr.update(), gr.update()
    history = chat_histories.get(character_name) or []
    if character_name and isinstance(index, int) and 0 <= index < len(history):
        del history[index]
        save_character_to_file(character_name)
    return load_chat_history(character_name), None, _delete_button_idle(), swipe_label(character_name)

def after_stop(character_name, wait_seconds=5):
    """After Stop: wait for the cut-off reply to be saved, then show the saved chat."""
    deadline = time.time() + wait_seconds
    while character_name in _replying and time.time() < deadline:
        time.sleep(0.05)
    return load_chat_history(character_name), get_character_info(character_name), swipe_label(character_name)

def clear_chat(character_name):
    """Start the chat over (from the greeting, if the character has one)."""
    if not character_name:
        return gr.update(), gr.update()  # cancelled in the confirmation dialog
    if character_name in characters:
        chat_histories[character_name] = []
        ensure_greeting(character_name)
        save_character_to_file(character_name)
    return load_chat_history(character_name), swipe_label(character_name)

# ============ BACKEND MANAGEMENT ============

def check_backends():
    global active_llm, available_models
    
    llm_backends = BackendDetector.detect_llm_backends()
    
    status = "<div class='panel-container'><h2>🔍 Backend Status</h2>"
    
    if llm_backends:
        status += "<h3 style='color: var(--success);'>✅ LLM Active</h3><ul>"
        for key, name in llm_backends:
            if key == 'ollama':
                models = BackendDetector.get_ollama_models()
                if models:
                    status += f"<li><strong>{esc(name)}</strong>: {len(models)} models</li>"
                    active_llm = key
                    available_models = models
                else:
                    status += f"<li><strong>{esc(name)}</strong>: running, but no models installed. Run <code>ollama pull llama3.2</code></li>"
        status += "</ul>"
    else:
        status += "<h3 style='color: var(--error);'>❌ No LLM Detected</h3>"
        status += "<p>Install <a href='https://ollama.ai' target='_blank'>Ollama</a></p>"
    
    status += "</div>"
    return status

def refresh_models():
    global active_llm, available_models
    
    llm_backends = BackendDetector.detect_llm_backends()
    
    if llm_backends:
        for key, name in llm_backends:
            if key == 'ollama':
                models = BackendDetector.get_ollama_models()
                if models:
                    active_llm = key
                    available_models = models
                    return (
                        gr.update(choices=models, value=models[0]),
                        gr.update(choices=models, value=models[0]),
                        f"<div class='alert alert-success'>✅ Found {len(models)} models</div>"
                    )
    
    return (
        gr.update(choices=["No models"], value="No models"),
        gr.update(choices=["No models"], value="No models"),
        "<div class='alert alert-error'>❌ No backends detected</div>"
    )

# ============ INITIALIZATION ============

def detect_startup_backend():
    """Look for Ollama and its models. Used at startup and when chatting.
    
    Returns True if Ollama is running and has at least one model.
    """
    global active_llm, available_models
    for key, _ in BackendDetector.detect_llm_backends():
        if key == 'ollama':
            active_llm = key
            available_models = BackendDetector.get_ollama_models()
            return bool(available_models)
    return False

def confirm_js(question):
    """Browser-side "Are you sure?" dialog. Sends no character (None) if cancelled."""
    q = json.dumps(question)
    return f"(name) => (name && confirm({q}.replace('{{name}}', name))) ? name : null"

load_persona()
load_characters_from_files()
detect_startup_backend()

# Gradio 6 moved css/theme from Blocks() to launch(); support both.
# The CSS is designed for dark mode, so force Gradio's dark theme on load.
FORCE_DARK_JS = "() => { document.body.classList.add('dark'); document.documentElement.classList.add('dark'); }"
_GRADIO_STYLE = {"css": CUSTOM_CSS, "theme": gr.themes.Base(), "js": FORCE_DARK_JS}
_BLOCKS_TAKES_CSS = "css" in inspect.signature(gr.Blocks.__init__).parameters and int(gr.__version__.split(".")[0]) < 6
_CHATBOT_PARAMS = inspect.signature(gr.Chatbot.__init__).parameters
_CHATBOT_KWARGS = {"type": "messages"} if "type" in _CHATBOT_PARAMS else {}
if "editable" in _CHATBOT_PARAMS:
    _CHATBOT_KWARGS["editable"] = "all"  # pencil button to edit any message
# No "share" button: it uploads to Hugging Face, and ELIZA stays offline
if "buttons" in _CHATBOT_PARAMS:
    _CHATBOT_KWARGS["buttons"] = ["copy"]
elif "show_share_button" in _CHATBOT_PARAMS:
    _CHATBOT_KWARGS["show_share_button"] = False

# ============ UI CONSTRUCTION ============

with gr.Blocks(title=f"{APP_NAME} - AI Character Sandbox", **(_GRADIO_STYLE if _BLOCKS_TAKES_CSS else {})) as app:
    
    gr.HTML(f"""
    <div class="header-container">
        <h1 class="header-title">🎭 {APP_NAME}</h1>
        <p style="text-align: center; color: var(--text-secondary); font-size: 16px; margin-top: 10px;">
            v{VERSION} · Enhanced Memory · Self-hosted & Private
        </p>
    </div>
    """)
    
    gr.HTML("""
    <div style="text-align: center; padding: 15px; background: rgba(245, 158, 11, 0.1); 
                border: 1px solid var(--warning); border-radius: 12px; margin: 20px 0;">
        <span style="color: var(--warning); font-weight: 600;">
            ⚠️ 18+ Only · Local AI · Characters Remember You! 🧠
        </span>
    </div>
    """)
    
    with gr.Tabs():
        with gr.Tab("💬 Chat"):
            with gr.Row():
                with gr.Column(scale=1, min_width=300):
                    gr.Markdown("### 🎭 Character")
                    
                    character_select = gr.Dropdown(
                        choices=get_character_list(),
                        value=get_character_list()[0] if get_character_list() else None,
                        label="Select Character",
                        interactive=True
                    )
                    
                    character_info_display = gr.HTML(
                        get_character_info(get_character_list()[0] if get_character_list() else None)
                    )
                    
                    gr.Markdown("---")
                    gr.Markdown("### ⚙️ AI Settings")
                    
                    model_select = gr.Dropdown(
                        choices=available_models if available_models else ["No models"],
                        value=available_models[0] if available_models else "No models",
                        label="Model"
                    )
                    
                    temperature = gr.Slider(0.1, 2.0, 0.9, step=0.1, label="🔥 Creativity")
                    max_tokens = gr.Slider(50, 500, 200, step=50, label="📏 Length")
                    
                    gr.Markdown("---")
                    gr.Markdown("### 🧠 Memory")
                    
                    auto_memory = gr.Checkbox(
                        label="Auto-learn from conversation",
                        value=True
                    )
                    
                    gr.Markdown("---")
                    
                    clear_btn = gr.Button("🗑️ Clear Chat", variant="secondary", size="lg")
                    gr.Markdown(
                        "<small>💡 Hover a message to ✏️ edit it. Click a message, then 🗑️ under the chat, to delete it. "
                        "Under the last reply: 🔄 writes a new version, ↩️ takes back your last message.</small>"
                    )
                
                with gr.Column(scale=3):
                    chatbot = gr.Chatbot(
                        label="Conversation",
                        value=load_chat_history(get_character_list()[0] if get_character_list() else None),
                        height=650,
                        **_CHATBOT_KWARGS
                    )
                    
                    with gr.Row(elem_classes="reply-controls"):
                        swipe_prev_btn = gr.Button("◀", size="sm", min_width=40, scale=0)
                        swipe_info = gr.HTML(swipe_label(get_character_list()[0] if get_character_list() else None))
                        swipe_next_btn = gr.Button("▶", size="sm", min_width=40, scale=0)
                        regen_btn = gr.Button("🔄 Regenerate", size="sm", scale=0, min_width=130)
                    
                    selected_message = gr.State(None)
                    delete_msg_btn = gr.Button(DELETE_IDLE_LABEL, variant="secondary", size="sm", interactive=False)
                    
                    with gr.Row():
                        msg_input = gr.Textbox(
                            placeholder="Type your message... ✨",
                            show_label=False,
                            scale=4,
                            lines=2
                        )
                        with gr.Column(scale=1, min_width=120):
                            send_btn = gr.Button("Send ➤", variant="primary", size="lg")
                            stop_btn = gr.Button("⏹ Stop", variant="secondary", size="sm")
            
            character_select.change(
                fn=lambda name: (get_character_info(name), load_chat_history(name), swipe_label(name),
                                 None, _delete_button_idle()),
                inputs=[character_select],
                outputs=[character_info_display, chatbot, swipe_info, selected_message, delete_msg_btn]
            )
            
            chat_events = []
            for trigger in (msg_input.submit, send_btn.click):
                event = trigger(
                    chat_with_character,
                    [character_select, msg_input, model_select, temperature, max_tokens, auto_memory],
                    [chatbot, msg_input, model_select, swipe_info]
                )
                event.then(get_character_info, [character_select], [character_info_display])
                chat_events.append(event)
            
            # Regenerate: the button, or the built-in retry button under the last reply
            for trigger in (regen_btn.click, chatbot.retry):
                chat_events.append(trigger(
                    regenerate_reply,
                    [character_select, model_select, temperature, max_tokens],
                    [chatbot, model_select, swipe_info]
                ))
            
            swipe_prev_btn.click(lambda name: swipe(name, -1), [character_select], [chatbot, swipe_info])
            swipe_next_btn.click(lambda name: swipe(name, +1), [character_select], [chatbot, swipe_info])
            
            chatbot.undo(undo_last, [character_select], [chatbot, msg_input, swipe_info])
            if hasattr(chatbot, "edit"):
                chatbot.edit(edit_message, [character_select], [chatbot])
            
            # Delete one message: click it, then confirm
            chatbot.select(select_message, [character_select], [selected_message, delete_msg_btn])
            delete_msg_btn.click(
                delete_message,
                [character_select, selected_message],
                [chatbot, selected_message, delete_msg_btn, swipe_info],
                js="(name, index) => confirm(\"Delete this message? This can't be undone.\") ? [name, index] : [null, index]"
            )
            
            # The chat's own trash button only clears the screen, so show the saved chat again;
            # the 🗑️ Clear Chat button (with confirmation) is the real one
            chatbot.clear(load_chat_history, [character_select], [chatbot])
            
            # Stop keeps what the character has written so far
            # Then show exactly what was saved, so the screen and the file match.
            stop_btn.click(None, None, None, cancels=chat_events).then(
                after_stop, [character_select], [chatbot, character_info_display, swipe_info]
            )
            
            clear_btn.click(
                clear_chat,
                [character_select],
                [chatbot, swipe_info],
                js=confirm_js("Clear the whole chat with {name}? This can't be undone. (Memories are kept.)")
            )
        
        with gr.Tab("🧠 Memory Bank") as memory_tab:
            gr.HTML("""
            <div class='panel-container'>
                <h2 style='color: var(--accent-primary);'>Character Memory Management</h2>
                <p>View and manage what your characters remember about you.</p>
            </div>
            """)
            
            with gr.Row():
                with gr.Column(scale=1):
                    memory_character_select = gr.Dropdown(
                        choices=get_character_list(),
                        value=get_character_list()[0] if get_character_list() else None,
                        label="Select Character"
                    )
                    
                    gr.Markdown("### ➕ Add Memory")
                    
                    manual_fact = gr.Textbox(
                        label="Add Fact",
                        placeholder="e.g., User is a software engineer",
                        lines=2
                    )
                    
                    add_fact_btn = gr.Button("➕ Add Fact", variant="primary")
                    
                    gr.Markdown("---")
                    gr.Markdown("### ⭐ Tag Moment")
                    
                    moment_text = gr.Textbox(
                        label="Describe Moment",
                        placeholder="e.g., User shared their dream",
                        lines=3
                    )
                    
                    moment_tags = gr.Textbox(
                        label="Tags (comma-separated)",
                        placeholder="e.g., personal, dreams",
                        lines=1
                    )
                    
                    tag_moment_btn = gr.Button("⭐ Tag Moment", variant="primary")
                    
                    gr.Markdown("---")
                    
                    clear_memory_btn = gr.Button("🗑️ Clear Memories", variant="stop")
                    
                    memory_status = gr.HTML()
                
                with gr.Column(scale=2):
                    memory_display = gr.HTML(
                        get_memory_display(get_character_list()[0] if get_character_list() else None)
                    )
            
            # Refresh on open so facts learned while chatting show up
            memory_tab.select(get_memory_display, [memory_character_select], [memory_display])
            
            memory_character_select.change(
                fn=get_memory_display,
                inputs=[memory_character_select],
                outputs=[memory_display]
            )
            
            add_fact_btn.click(
                add_manual_memory,
                [memory_character_select, manual_fact],
                [memory_status, memory_display]
            )
            
            tag_moment_btn.click(
                tag_moment,
                [memory_character_select, moment_text, moment_tags],
                [memory_status, memory_display]
            )
            
            clear_memory_btn.click(
                clear_memories,
                [memory_character_select],
                [memory_status, memory_display],
                js=confirm_js("Make {name} forget everything it has learned about you? This can't be undone.")
            )
        
        with gr.Tab("➕ Create Character"):
            gr.HTML("""
            <div class='panel-container'>
                <h2 style='color: var(--accent-primary);'>✨ Create a New Character</h2>
                <p>Design your perfect AI companion.</p>
            </div>
            """)
            
            with gr.Column():
                char_name = gr.Textbox(label="Character Name", placeholder="e.g., Sarah")
                char_personality = gr.Textbox(
                    label="Personality (Required)",
                    placeholder="e.g., Witty engineer who loves coffee",
                    lines=3
                )
                char_backstory = gr.Textbox(
                    label="Backstory (Optional)",
                    placeholder="e.g., Former game developer...",
                    lines=5
                )
                char_appearance = gr.Textbox(
                    label="Appearance (Optional)",
                    placeholder="e.g., Mid-30s, brown hair",
                    lines=2
                )
                char_example = gr.Textbox(
                    label="Example Dialogue (Optional)",
                    placeholder="User: Hi!\nSarah: Hey there!",
                    lines=3
                )
                char_greeting = gr.Textbox(
                    label="Greeting (Optional) - the first message, which sets the scene",
                    placeholder="e.g., *looks up from her laptop and grins* Oh, hey {{user}}! "
                                "Perfect timing, I just broke the build again.",
                    lines=4
                )
                
                create_btn = gr.Button("✨ Create Character", variant="primary", size="lg")
                create_output = gr.HTML()
            
        
        with gr.Tab("📋 Manage Characters") as manage_tab:
            gr.HTML("""
            <div class='panel-container'>
                <h2 style='color: var(--accent-primary);'>📋 Manage Your Characters</h2>
                <p>View or delete characters.</p>
            </div>
            """)
            
            with gr.Column():
                manage_character_select = gr.Dropdown(
                    choices=get_character_list(),
                    value=get_character_list()[0] if get_character_list() else None,
                    label="Select Character"
                )
                
                manage_character_info = gr.HTML(
                    get_character_info(get_character_list()[0] if get_character_list() else None)
                )
                
                gr.Markdown("---")
                
                delete_btn = gr.Button("❌ Delete This Character", variant="stop", size="lg")
                delete_output = gr.HTML()
            
            manage_tab.select(get_character_info, [manage_character_select], [manage_character_info])
            
            manage_character_select.change(
                fn=get_character_info,
                inputs=[manage_character_select],
                outputs=[manage_character_info]
            )
            
            delete_btn.click(
                delete_character,
                [manage_character_select],
                [delete_output, character_select, memory_character_select, manage_character_select],
                js=confirm_js("Delete {name} for good? Their chat history and memories will be deleted too. This can't be undone.")
            )
            
            # Wired here because it updates dropdowns from every tab
            create_btn.click(
                create_character,
                [char_name, char_personality, char_backstory, char_appearance, char_example, char_greeting],
                [create_output, character_select, memory_character_select, manage_character_select, char_name]
            )
        
        with gr.Tab("👤 Your Persona"):
            gr.HTML("""
            <div class='panel-container'>
                <h2 style='color: var(--accent-primary);'>👤 Your Persona</h2>
                <p>Tell your characters who you are. Every character will know your name and
                description, and <code>{{user}}</code> in character fields becomes your name.</p>
            </div>
            """)
            
            with gr.Column():
                persona_name = gr.Textbox(
                    label="Your Name",
                    placeholder="e.g., Alex (leave empty to be called “User”)",
                    value=persona.get("name", "")
                )
                persona_description = gr.Textbox(
                    label="About You (Optional)",
                    placeholder="e.g., A 28-year-old night-shift nurse who loves horror movies "
                                "and always orders the same coffee.",
                    value=persona.get("description", ""),
                    lines=4
                )
                persona_save_btn = gr.Button("💾 Save Persona", variant="primary", size="lg")
                persona_status = gr.HTML()
            
            persona_save_btn.click(save_persona, [persona_name, persona_description], [persona_status])
        
        with gr.Tab("⚙️ Setup"):
            gr.HTML("""
            <div class='panel-container'>
                <h2 style='color: var(--accent-primary);'>⚙️ System Configuration</h2>
            </div>
            """)
            
            check_btn = gr.Button("🔍 Check AI Backends", variant="primary", size="lg")
            status_display = gr.HTML()
            
            gr.Markdown("---")
            gr.Markdown("### 🤖 Model Management")
            
            with gr.Row():
                model_dropdown_global = gr.Dropdown(
                    choices=available_models if available_models else ["No models"],
                    value=available_models[0] if available_models else "No models",
                    label="Available Models",
                    scale=3
                )
                
                refresh_models_btn = gr.Button("🔄 Refresh", variant="primary", size="lg", scale=1)
            
            refresh_status = gr.HTML()
            
            gr.HTML("""
            <div class='panel-container' style='margin-top: 30px;'>
                <h2>📚 Quick Start</h2>
                <ol>
                    <li>Install <a href='https://ollama.ai' target='_blank'>Ollama</a></li>
                    <li>Run: <code>ollama pull llama3.2</code></li>
                    <li>Click "Check AI Backends"</li>
                    <li>Create a character</li>
                    <li>Start chatting!</li>
                </ol>
                
                <h3>🧠 Memory Features</h3>
                <p>Characters automatically learn:</p>
                <ul>
                    <li>Your name, job, interests</li>
                    <li>Your preferences</li>
                    <li>Important moments</li>
                </ul>
                
                <h3>🎨 Model Recommendations</h3>
                <ul>
                    <li><strong>llama3.2:1b</strong> - Fast (1GB)</li>
                    <li><strong>llama3.2</strong> - Balanced (3GB) ⭐</li>
                    <li><strong>llama3.1:8b</strong> - Best quality (8GB)</li>
                </ul>
            </div>
            """)
            
            check_btn.click(check_backends, None, status_display).then(
                refresh_models, None, [model_select, model_dropdown_global, refresh_status]
            )
            
            refresh_models_btn.click(
                refresh_models,
                None,
                [model_select, model_dropdown_global, refresh_status]
            )

if __name__ == "__main__":
    print("=" * 70)
    print(f"🎭 {APP_NAME} v{VERSION} - AI Character Sandbox")
    print("=" * 70)
    print("🎨 Enhanced UI: ENABLED")
    print("🧠 Memory System: ACTIVE")
    print("🔒 Security: Localhost only")
    
    if available_models:
        print(f"✅ Models: {', '.join(available_models[:3])}")
    elif active_llm:
        print("⚠️  Ollama is running but has no models. Run: ollama pull llama3.2")
    else:
        print("⚠️  No LLM detected (start Ollama, then use the Setup tab)")
    
    print("\n🌐 Starting web interface...")
    print("=" * 70)
    
    app.launch(
        server_name="127.0.0.1",
        server_port=7861,
        share=False,
        **({} if _BLOCKS_TAKES_CSS else _GRADIO_STYLE)
    )