"""Offline speech only. Fixed command arguments, lesson text supplied as data."""
from pathlib import Path
from shutil import which
import subprocess
import sys
from tempfile import TemporaryDirectory


def backend():
    if sys.platform == "win32" and which("powershell.exe"):
        return "windows"
    if sys.platform == "darwin" and which("say"):
        return "say"
    for binary in ("espeak-ng", "espeak"):
        if which(binary):
            return binary
    if which("ffmpeg") and which("ffplay"):
        return "flite"
    return None


def run(args, text=None, cwd=None):
    subprocess.run(args, input=text, encoding="utf-8", cwd=cwd, stdout=subprocess.DEVNULL,
                   stderr=subprocess.PIPE, check=True, timeout=35,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def render_flite(directory, text, slow=False):
    directory = Path(directory)
    (directory / "line.txt").write_text(text, encoding="utf-8")
    run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi", "-i",
         "flite=textfile=line.txt:voice=slt", "-af", "atempo=0.8" if slow else "anull",
         "voice.wav"], cwd=directory)
    return directory / "voice.wav"


def speak(text, slow=False):
    engine = backend()
    if not engine:
        return "英語音声が見つかりません。台本でも練習できます。"
    try:
        if engine == "windows":
            script = """$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$s=New-Object System.Speech.Synthesis.SpeechSynthesizer
$v=$s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like 'en-*' } | Select-Object -First 1
if (!$v) { throw 'English voice required' }
$s.SelectVoice($v.VoiceInfo.Name)
$s.Rate=RATE
$s.Speak([Console]::In.ReadToEnd())
$s.Dispose()""".replace("RATE", "-3" if slow else "0")
            run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script], text)
        elif engine == "say":
            run(["say", "-v", "Samantha", "-r", "125" if slow else "165"], text)
        elif engine == "flite":
            with TemporaryDirectory() as folder:
                path = render_flite(folder, text, slow)
                run(["ffplay", "-nodisp", "-autoexit", "-loglevel", "error", str(path)])
        else:
            run([engine, "-v", "en", "-s", "125" if slow else "165", "--stdin"], text)
    except (OSError, subprocess.SubprocessError):
        return "再生できませんでした。端末の英語音声と出力先を確認するか、台本を表示してください。"
    return ""
