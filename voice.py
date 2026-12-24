"""Spoken replies for ELIZA. Everything here runs on your own PC.

Windows voices  -> built into Windows, nothing to install
GPT-SoVITS      -> clones a voice from a short clip (start its api_v2.py server first)

Clips for GPT-SoVITS go in voices/:
    voices/Sarah.wav      3-10 seconds of the voice to copy
    voices/Sarah.txt      exactly what the clip says
Characters without their own clip use voices/default.wav and voices/default.txt.
"""
import base64
import re
import subprocess
import sys
from pathlib import Path

import requests

OFF = "Off"
SOVITS = "GPT-SoVITS (voice clone)"
SOVITS_URL = "http://127.0.0.1:9880/tts"
SOVITS_LANG = "en"
VOICES_DIR = Path(__file__).resolve().parent / "voices"

EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]")


class VoiceError(Exception):
    """A problem worth showing to the user."""


def clean_for_speech(text):
    """Keep only what the character says: no *actions*, markdown or emoji."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text, flags=re.S)   # **bold** is still speech
    text = re.sub(r"\*(?!\s)[^*]+\*", " ", text)               # *smiles* is not
    text = re.sub(r"\*(?=\S)[^*]*$", " ", text)                # an action cut off by the length limit
    text = EMOJI.sub("", text)
    text = re.sub(r"[*_`#~]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if re.search(r"\w", text) else ""


def _powershell(script, stdin=""):
    result = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        input=stdin, capture_output=True, text=True, timeout=60,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if result.returncode != 0:
        raise VoiceError(f"Windows speech failed: {result.stderr.strip()[:200]}")
    return result.stdout.strip()


def windows_voices():
    if sys.platform != "win32":
        return []
    try:
        names = _powershell(
            "$ErrorActionPreference = 'Stop'; Add-Type -AssemblyName System.Speech; "
            "(New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices() | "
            "Where-Object Enabled | ForEach-Object { $_.VoiceInfo.Name }"
        )
    except (VoiceError, OSError, subprocess.SubprocessError) as e:
        print(f"Windows voices unavailable: {e}")
        return []
    return [n.strip() for n in names.splitlines() if n.strip()]


def list_voices():
    return [OFF] + windows_voices() + [SOVITS]


def speak(text, voice, character_name):
    """Return WAV bytes of the reply, or None if there is nothing to say."""
    text = clean_for_speech(text)
    if voice == OFF or not text:
        return None
    if voice == SOVITS:
        return _speak_sovits(text, character_name)
    return _speak_windows(text, voice)


def _speak_windows(text, voice):
    # Text and voice name go in as base64 on stdin, so nothing in a reply can be run as a command.
    lines = "\n".join(base64.b64encode(s.encode("utf-8")).decode() for s in (voice, text))
    try:
        audio = _powershell(
            "$ErrorActionPreference = 'Stop'; Add-Type -AssemblyName System.Speech; "
            "function Read-B64 { [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadLine())) }; "
            "$voice = Read-B64; $text = Read-B64; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SelectVoice($voice); "
            "$m = New-Object IO.MemoryStream; $s.SetOutputToWaveStream($m); $s.Speak($text); $s.Dispose(); "
            "[Convert]::ToBase64String($m.ToArray())",
            stdin=lines + "\n",
        )
    except subprocess.TimeoutExpired:
        raise VoiceError("Windows speech took too long.")
    return base64.b64decode(audio)


def _find_clip(character_name):
    for name in (character_name, "default"):
        clip, words = VOICES_DIR / f"{name}.wav", VOICES_DIR / f"{name}.txt"
        if clip.exists() and words.exists():
            return clip, words.read_text(encoding="utf-8-sig").strip()
    raise VoiceError(f"No voice clip. Add {character_name}.wav and {character_name}.txt "
                     f"(or default.wav and default.txt) to {VOICES_DIR}")


def _speak_sovits(text, character_name):
    clip, words = _find_clip(character_name)
    try:
        response = requests.post(SOVITS_URL, json={
            "text": text,
            "text_lang": SOVITS_LANG,
            "ref_audio_path": str(clip),
            "prompt_text": words,
            "prompt_lang": SOVITS_LANG,
        }, timeout=120)
    except requests.ConnectionError:
        raise VoiceError(f"GPT-SoVITS is not running at {SOVITS_URL}. Start its api_v2.py server first.")
    except requests.Timeout:
        raise VoiceError("GPT-SoVITS took too long.")
    if not response.ok:
        raise VoiceError(f"GPT-SoVITS error {response.status_code}: {response.text[:200]}")
    return response.content
