# 🎭 ELIZA - AI Character Sandbox

**Version 0.6** - A self-hosted AI character creation and roleplay chat system

Named in honor of [ELIZA (1966)](https://en.wikipedia.org/wiki/ELIZA), the first chatbot, and the psychological phenomenon known as the “ELIZA effect” - where people attribute human-like feelings to computer programs.

**Repository:** https://github.com/BarbarossaKad/Eliza

-----

## 🚨 Why ELIZA? Privacy Matters.

Recent data breaches at major AI platforms highlight why self-hosting matters. With ELIZA, your conversations never leave your computer. No cloud. No leaks. Just you and your AI.

-----

## 🆚 Why Choose ELIZA?

|Feature     |ELIZA             |Character.AI      |Replika           |
|------------|------------------|------------------|------------------|
|Privacy     |✅ 100% local      |❌ Cloud-based     |❌ Cloud-based     |
|Data leaks  |✅ Impossible      |⚠️ Risk            |⚠️ Risk            |
|Cost        |✅ Free forever    |⚠️ Freemium        |❌ $70/year        |
|Censorship  |✅ None            |❌ Filtered        |❌ Filtered        |
|Offline mode|✅ Fully offline   |❌ No              |❌ No              |
|Open source |✅ Yes             |❌ No              |❌ No              |
|Your data   |✅ Stays on YOUR PC|❌ On their servers|❌ On their servers|

-----

## ✨ Features

- **Character Creation** - Design unique AI characters with a personality, backstory, appearance, example dialogue, and a greeting that opens the chat
- **Natural Conversations** - Chat with your characters using local LLM models through [Ollama](https://ollama.ai), with replies that appear word by word
- **Character.ai-style Roleplay** 🎭 - Characters stay in character, write actions in *asterisks*, and keep the story moving
- **Long Conversations** - Characters see as much of the chat as your model can hold, not just the last few messages
- **Regenerate & Swipe** 🔄 - Don't like a reply? Get a new one, and flip back and forth between versions with ◀ ▶
- **Edit & Delete Messages** ✏️ - Fix any message, delete single messages, or take back your last one
- **Your Persona** 👤 - Tell characters your name and a bit about yourself, once, for every character
- **Memory System** 🧠 - Characters learn your name, job, where you're from, and what you like as you chat
- **Memory Bank** - See what each character remembers, add facts by hand, tag important moments, or wipe their memory
- **Multiple Characters** - Switch between characters from a dropdown; each keeps its own chat history and memories
- **Character Management** - Delete characters you no longer want
- **Self-Hosted** - 100% private, runs entirely on your local machine (localhost only by default)
- **Persistent Storage** - Characters, conversations, and memories are saved locally and reloaded on restart

-----

## 📸 Screenshots

*(Add your screenshots here when ready)*

-----

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+** ([Download](https://www.python.org/downloads/))
- **[Ollama](https://ollama.ai)** - runs the AI models locally
  - LM Studio and Text Generation WebUI support is planned but not working yet

ELIZA needs **Gradio 6.17.3 or newer** for fully offline use (installed by `requirements.txt`). Gradio 5.50 also works, but its page loads one small script from the internet.

### Installation

1. **Clone the repository:**
   
   ```bash
   git clone https://github.com/BarbarossaKad/Eliza.git
   cd Eliza
   ```
1. **Install dependencies:**
   
   ```bash
   pip install -r requirements.txt
   ```
1. **Install and configure Ollama** (recommended):
   
   ```bash
   # Install from https://ollama.ai
   # Then pull a model:
   ollama pull mistral  # Recommended for roleplay
   # or
   ollama pull llama3.2  # Good alternative
   ```
1. **Run ELIZA:**
   
   ```bash
   python eliza_v0.6.py
   ```
1. **Open in browser:** http://localhost:7861
   
   To use ELIZA from your phone or another device, see [Accessing from Other Devices](#accessing-from-other-devices).

-----

## 📖 Usage Guide

### Creating Your First Character

1. **Go to the “➕ Create Character” tab**
1. **Fill in character details:**
- **Name:** Character’s name (e.g., “Sarah Chen”)
- **Personality:** Detailed traits and behaviors (required)
- **Backstory:** Background and history (optional)
- **Appearance:** Physical description (optional)
- **Example Dialogue:** Sample conversation showing their style (optional)
- **Greeting:** The character's first message, which sets the scene (optional). Every new chat starts with it, like on Character.ai
1. **Click “✨ Create Character”** - the character is selected and ready to chat right away, no refresh needed

**Good greeting:**

```
*looks up from her laptop, three empty coffee cups beside her* Oh, hey {{user}}!
Perfect timing. I just broke the build again and I need someone to tell me it's
not my fault. *slides a chair over with her foot*
```

### Chatting with Characters

1. **Go to the “💬 Chat” tab**
1. **Pick a character** from the “Select Character” dropdown
1. **Select an AI model** from the Model dropdown
1. **Adjust settings:**
- **🔥 Creativity:** Higher = more creative responses
- **📏 Length:** Max response length
- **Auto-learn from conversation:** Lets the character remember facts about you
1. **Type a message and hit Enter** or click “Send ➤”. The reply appears word by word as the character “types” it
1. **⏹ Stop** cuts a reply short. Whatever the character has written so far is kept
1. **🗑️ Clear Chat** starts the conversation over from the greeting, after you confirm (memories are kept)

### Regenerating, Editing, and Deleting Messages

- **🔄 Regenerate** (under the chat, or the 🔄 icon under the last reply) writes a new version of the last reply. Earlier versions are kept, so you can flip between them with **◀ ▶** (“Reply 2 / 3”). The version showing when you send your next message is the one that stays
- **✏️ Edit:** hover over any message, yours or the character's, and click the pencil to change it. Handy for fixing typos or steering the story
- **↩️ Undo** (the icon under the last reply) takes back your last message and the reply, and puts your text back in the box so you can reword it
- **🗑️ Delete one message:** click the message, then click the 🗑️ button under the chat and confirm

### Your Persona

On the “👤 Your Persona” tab, enter your name and a short description of yourself (e.g. “A night-shift nurse who loves horror movies”) and click **💾 Save Persona**. Every character will know who you are, and `{{user}}` in character fields and greetings becomes your name. Leave it empty to be called “User”.

### Memory Bank

The “🧠 Memory Bank” tab shows what a character remembers about you: facts, preferences, and important moments. These are included in the prompt every time you chat.

- **➕ Add Fact** - Teach the character something directly (e.g., “User is a software engineer”)
- **⭐ Tag Moment** - Save an important moment with tags (e.g., “personal, dreams”)
- **🗑️ Clear Memories** - Make the character forget everything it learned about you (asks first)

With auto-learn on, characters pick up things like:

- Your name: “my name is…”, “call me…”
- Your age: “I’m 29 years old”
- Your job: “I’m a nurse”, “I work as an engineer”
- Where you're from: “I’m from Texas”
- Likes and dislikes: “I love jazz”, “I’m a big fan of anime”, “I hate spiders”

It skips questions (“Do you think I’m a fool?”) and everyday phrases that aren't facts about you (“I’m a bit tired”, “I love you”). If it gets something wrong, clear the memories and add the right facts by hand.

### Deleting Characters

1. **Go to the “📋 Manage Characters” tab**
1. **Select a character** from the dropdown
1. **Click “❌ Delete This Character”** and confirm - this also deletes its chat history and memories

Editing existing characters (including adding a greeting) isn't supported yet. For now you can edit the character's `.json` file in the `characters/` folder and restart ELIZA.

### Tips for Better Characters

**Good Personality Description:**

```
Witty software engineer in her late 20s. Sarcastic but warm. 
Loves coffee and terrible coding puns. Gets excited about new tech. 
Sometimes overthinks everything. Dry sense of humor.
```

**Good Example Dialogue:**

```
User: How's your day going?
Sarah: Pretty good! Just had my third coffee and I'm only slightly 
vibrating. Fixed a bug that's been haunting me for two days - turns 
out I just needed to actually read the error message. Revolutionary 
concept, I know.

User: Hah! I do that all the time.
Sarah: Right?! Sometimes I think half of programming is just 
remembering to read what the computer is literally telling you.
```

**Roleplay tips:**

- Write your own actions in *asterisks*, like the character does: `*sits down at the bar* Long day.`
- Step out of the story with `(OOC: ...)`, for example `(OOC: can you make the scene more tense?)`. The character answers briefly, then carries on
- You can write `{{char}}` and `{{user}}` in any character field; they're replaced with the character's name and “User”. Character cards from other apps often use these

-----

## ⚙️ Configuration

### Accessing from Other Devices

**Default:** ELIZA only accepts connections from your own computer (`127.0.0.1`).

**To use it from your phone or other devices on your network:**
Edit `eliza_v0.6.py`, near the bottom find:

```python
server_name="127.0.0.1",
```

Change to:

```python
server_name="0.0.0.0",
```

Then open `http://your-pc-ip:7861` on the other device. ⚠️ There is no password, so anyone on your network can open it and read your chats. Only do this on a network you trust.

**To change the port:** edit `server_port=7861` in the same place.

### Recommended AI Models

|Model      |Size|Speed    |Quality  |Best For          |
|-----------|----|---------|---------|------------------|
|mistral    |7B  |Medium   |Excellent|Roleplay ⭐        |
|llama3.1:8b|8B  |Slower   |Best     |Deep conversations|
|llama3.2   |3B  |Fast     |Good     |Quick responses   |
|llama3.2:1b|1B  |Very Fast|Basic    |Testing only      |

**Install via Ollama:**

```bash
ollama pull mistral
```

### Conversation Length (Context)

Characters see as much of the conversation as fits in the model's *context window*. ELIZA uses up to **8192 tokens** (roughly 6,000 words, often 50+ back-and-forth messages), or less if the model was built for less. Older messages that don't fit are left out, but are still saved and shown in the chat.

If you have RAM/VRAM to spare, raise `MAX_CONTEXT_TOKENS` near the top of `eliza_v0.6.py` (e.g. `16384`) for longer memory. Lower it (e.g. `4096`) if replies are slow or Ollama runs out of memory.

### Performance Tips

- **Use larger models** (7B+) for better roleplay
- **Increase creativity slider** (0.9-1.2) for more natural responses
- **Write detailed example dialogue** - the AI learns from it
- **GPU highly recommended** - CPU mode is slow

-----

## 🗂️ File Structure

```
Eliza/
├── eliza_v0.6.py                # Main application
├── eliza-ollama-chat.tsx        # Experimental React chat interface (separate prototype)
├── characters/                  # Character data (auto-created next to where you run ELIZA)
│   ├── CharacterName.json         # Character definition
│   ├── CharacterName_history.json # Chat history
│   └── CharacterName_memory.json  # What the character remembers about you
├── persona.json                 # Your persona (auto-created when you save it)
├── requirements.txt             # Python packages ELIZA needs
├── LICENSE
└── README.md
```

Characters with special symbols in their name (like `/` or `?`) are saved with those symbols replaced by `_` in the file name.

-----

## 🔒 Privacy & Security

### What ELIZA Does:

✅ Runs 100% locally on your computer  
✅ No data sent to external servers  
✅ No telemetry or tracking  
✅ Works fully offline after setup  
✅ All conversations stay on your PC  
✅ Open source - inspect the code yourself

### What ELIZA Does NOT Do:

❌ No cloud storage  
❌ Your chats are never sent anywhere except your local LLM  
❌ No data collection by ELIZA

**Works fully offline:** once you've installed Python, the packages, Ollama, and a model, ELIZA needs no internet at all. It uses your computer's built-in fonts (nothing is downloaded from Google Fonts), and Gradio's anonymous usage statistics are turned off by default. If you ever want to send Gradio those statistics, start ELIZA with `GRADIO_ANALYTICS_ENABLED=True`.

### Network Security:

- By default, only reachable from your own computer (`127.0.0.1`)
- Not exposed to the internet unless you change `server_name` and port-forward
- Close the app when not in use

-----

## ⚠️ Important Notes

### Age Restriction

**18+ Only** - This tool is designed for adult users. You are responsible for all content created.

### Content Responsibility

- **You control all AI models** - ELIZA does not include any AI models
- **You are responsible** for all generated content
- **Use appropriate models** for your use case
- **Configure content filters** as needed for your situation

### Legal Disclaimer

This software is a tool/platform. All AI models and generated content are provided and controlled by the user. The developers are not responsible for how this tool is used or what content is generated.

-----

## 🛠️ Troubleshooting

### “Can't find Ollama” / “Can't reach Ollama”

**Solution:** Install and start Ollama, then send your message again. ELIZA finds Ollama automatically, even if you start it after ELIZA. No restart needed.

### “Ollama is running but has no models”

**Solution:** Run `ollama pull llama3.2`, then send your message again.

### “Ollama error: model '…' not found”

**Solution:** The model in the Model dropdown isn't installed. Run the `ollama pull` command shown in the message, or pick another model.

### “Ollama didn't answer within 120 seconds”

**Solution:** Ollama went silent for 2 minutes, usually while loading a big model on a slow computer. Long replies are fine as long as words keep coming. Try a smaller model, or send again (the model is often loaded by then). See [Slow responses](#slow-responses-30-seconds).

### Crash on startup: `unexpected keyword argument 'type'`

**Solution:** You're running an older copy of ELIZA with a newer Gradio. Download the latest `eliza_v0.6.py` and run `pip install -r requirements.txt`.

### Slow responses (30+ seconds)

**Solutions:**

- Use a smaller model (`llama3.2` instead of `llama3.1:8b`)
- Ensure you have a GPU (CPU mode is very slow)
- Lower the 📏 Length slider, or press ⏹ Stop once you've read enough
- Check Task Manager - make sure Ollama is using GPU
- The first message after starting Ollama is slowest, because the model has to load

### Character keeps saying “How can I help?” or acts like an assistant

ELIZA 0.6 tells the model to stay in character and sends the chat as proper back-and-forth turns, which fixes this for most models. If it still happens:

- Use a larger model (mistral 7B or llama3.1:8b)
- Add detailed example dialogue showing natural conversation
- Increase creativity slider to 1.0+
- Avoid assistant-like personality descriptions

### Model dropdown empty

**Solution:**

1. Make sure Ollama is running (`ollama list` in terminal)
1. Go to the “⚙️ Setup” tab
1. Click “🔄 Refresh”

-----

## 🚧 Roadmap

### Done

- [x] Character memory system (facts, preferences, tagged moments)
- [x] Memory Bank tab
- [x] Dark game-style UI
- [x] Works with current Gradio (6.x)
- [x] Works fully offline after setup
- [x] Confirmation before deleting characters, chats, or memories
- [x] Smarter auto-learn (likes, dislikes, age; fewer junk memories)
- [x] Streaming replies (word by word) with a Stop button
- [x] Character.ai-style roleplay prompt, with actions in *asterisks*
- [x] Long conversation memory (fills the model's context window)
- [x] Character greetings (first message)
- [x] Regenerate and swipe between reply versions
- [x] Edit, delete, and undo messages
- [x] Your persona

### Next (Planned)

- [ ] Scenario field
- [ ] Edit existing characters in the app
- [ ] LM Studio and Text Generation WebUI support
- [ ] Image generation integration (ComfyUI/A1111)
- [ ] Character portrait auto-generation
- [ ] Voice input/output (TTS/STT)
- [ ] Smarter memory (AI-summarized conversations)

### v0.5 (Future)

- [ ] Multi-character conversations
- [ ] Character sharing/import system
- [ ] Advanced prompt engineering tools
- [ ] Mobile app version

### v1.0 (Long-term)

- [ ] Steam Workshop integration
- [ ] Native desktop app (Godot)
- [ ] Cloud sync (optional)
- [ ] Plugin system

-----

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
1. Create a feature branch
1. Make your changes
1. Submit a pull request

**Areas needing help:**

- Better UI/UX design
- Additional LLM backend support
- Documentation improvements
- Bug fixes

-----

## 📜 License

MIT License - see [LICENSE](LICENSE).

This project is provided as-is with no warranties. Use at your own risk.

-----

## 🙏 Credits

**Inspired by:**

- ELIZA (1966) by Joseph Weizenbaum
- Character.AI
- Tavern AI / SillyTavern

**Built with:**

- [Gradio](https://gradio.app) - Web UI framework
- [Ollama](https://ollama.ai) - Local LLM runtime
- Python 3.10+

**Special thanks to:**

- The open-source AI community
- Everyone building and sharing local AI tools

-----

## 📞 Support

- **Issues:** [GitHub Issues](https://github.com/BarbarossaKad/Eliza/issues)
- **Discussions:** [GitHub Discussions](https://github.com/BarbarossaKad/Eliza/discussions)
- **Reddit:** r/LocalLLaMA (for general AI help)

-----

## ⚖️ Disclaimer

**ELIZA is a tool for creative writing and entertainment purposes.**

- Not intended for therapy, counseling, or medical advice
- AI-generated content may be inaccurate or inappropriate
- Users must be 18+ or legal age in their jurisdiction
- You are responsible for compliance with local laws
- No warranty or guarantee of any kind is provided

**The ELIZA effect is real** - remember you’re chatting with an AI, not a person.

-----

**Version:** 0.6  
**Last Updated:** December 2026  
**Requires:** Python 3.10+, Gradio 6.17.3+, Ollama

-----

Made with ❤️ for the local AI community

**[⭐ Star on GitHub](https://github.com/BarbarossaKad/Eliza)** if you find this useful!
