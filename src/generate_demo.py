"""
Utility script to generate synthetic test audio (audio/demo.wav) for out-of-the-box demonstration.
"""
import math
import struct
import wave
from pathlib import Path
from src.config import AUDIO_DIR, SONGS_DIR

DEMO_AUDIO_PATH = AUDIO_DIR / "demo.wav"
DEMO_SONG_PATH = SONGS_DIR / "demo.json"


def generate_synthetic_audio(output_path: Path, duration_seconds: float = 30.0) -> None:
    """
    Generates a melodic 440Hz/880Hz synthetic wave file for testing lyric alignment.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    sample_rate = 44100
    num_samples = int(sample_rate * duration_seconds)

    print(f"Generating synthetic demo audio ({duration_seconds}s) -> {output_path}...")

    with wave.open(str(output_path), "w") as wav_file:
        wav_file.setnchannels(2)  # Stereo
        wav_file.setsampwidth(2)  # 16-bit PCM
        wav_file.setframerate(sample_rate)

        frames = bytearray()
        for i in range(num_samples):
            t = i / sample_rate
            # Synthesize a pleasant dual-tone arpeggio chord pattern
            chord_freq = 440.0 * (1.25 ** (int(t * 2) % 4))
            l_sample = int(12000.0 * math.sin(2 * math.pi * chord_freq * t))
            r_sample = int(12000.0 * math.sin(2 * math.pi * (chord_freq * 1.5) * t))

            # Apply smooth fade out at end
            if t > duration_seconds - 2.0:
                fade = max(0.0, (duration_seconds - t) / 2.0)
                l_sample = int(l_sample * fade)
                r_sample = int(r_sample * fade)

            frames.extend(struct.pack("<hh", l_sample, r_sample))

        wav_file.writeframes(frames)

    print("Synthetic audio generated successfully.")


def generate_demo_song_json() -> None:
    """Creates a sample demo song JSON config matching demo.wav."""
    DEMO_SONG_PATH.parent.mkdir(parents=True, exist_ok=True)
    json_content = """{
  "title": "Terminal Lyrics Player - Demo Beat",
  "audio": "audio/demo.wav",
  "offset": 0.0,
  "lyrics": [
    {
      "start": 0.5,
      "end": 4.5,
      "text": "Welcome to the Terminal Lyrics Player!"
    },
    {
      "start": 5.0,
      "end": 9.0,
      "text": "TikTok-style smooth typewriter text animation."
    },
    {
      "start": 9.5,
      "end": 14.0,
      "text": "Intelligently synced to your local audio playback."
    },
    {
      "start": 14.5,
      "end": 19.0,
      "text": "Press [P] to pause, [R] to restart, [Q] to quit!"
    },
    {
      "start": 19.5,
      "end": 24.0,
      "text": "Ay-ay-ay, let it rain over me (woo!)"
    },
    {
      "start": 24.5,
      "end": 28.5,
      "text": "Add your own audio and JSON timing files to songs/"
    }
  ]
}"""
    with open(DEMO_SONG_PATH, "w", encoding="utf-8") as f:
        f.write(json_content)
    print(f"Created demo song config -> {DEMO_SONG_PATH}")


if __name__ == "__main__":
    generate_synthetic_audio(DEMO_AUDIO_PATH)
    generate_demo_song_json()
