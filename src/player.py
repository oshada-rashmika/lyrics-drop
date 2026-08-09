"""
Audio player wrapper powered by Pygame with monotonic clock synchronization.
"""
from pathlib import Path
import time
try:
    import pygame  # type: ignore
except ImportError:
    import pygame_ce as pygame  # type: ignore


class AudioPlayer:
    """
    Handles audio loading, playback, pause/resume, seeking, and high-resolution timing.
    """

    def __init__(self, audio_file: Path, offset_seconds: float = 0.0):
        """
        Initialize the audio player.

        Args:
            audio_file: Path to local audio file (MP3/WAV/OGG).
            offset_seconds: Start position in the original audio file (e.g. 60.0s).
        """
        self.audio_file = audio_file
        self.offset_seconds = offset_seconds

        self._is_initialized = False
        self._is_playing = False
        self._is_paused = False

        self._start_perf_time: float = 0.0
        self._accumulated_time: float = 0.0
        self._pause_start_time: float = 0.0

        self._init_mixer()

    def _init_mixer(self) -> None:
        """Initializes pygame mixer safely without GUI display requirements."""
        if not pygame.mixer.get_init():
            try:
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
            except pygame.error as e:
                raise RuntimeError(f"Failed to initialize audio subsystem: {e}")
        self._is_initialized = True

    def load_and_start(self) -> None:
        """Loads the audio file and begins playback from `offset_seconds`."""
        if not self.audio_file.exists():
            raise FileNotFoundError(f"Audio file does not exist: {self.audio_file}")

        try:
            pygame.mixer.music.load(str(self.audio_file))
            # Start playing at offset_seconds timestamp in audio
            pygame.mixer.music.play(start=self.offset_seconds)
            self._start_perf_time = time.perf_counter()
            self._accumulated_time = 0.0
            self._is_playing = True
            self._is_paused = False
        except pygame.error as e:
            raise RuntimeError(f"Failed to play audio file '{self.audio_file.name}': {e}")

    def get_elapsed_section_time(self) -> float:
        """
        Returns high-resolution elapsed time in seconds for the current lyric section (starts at 0.0).
        Uses monotonic perf_counter for maximum precision.
        """
        if not self._is_playing:
            return self._accumulated_time

        if self._is_paused:
            return self._accumulated_time

        current_perf = time.perf_counter()
        elapsed_delta = current_perf - self._start_perf_time
        return self._accumulated_time + elapsed_delta

    def pause(self) -> None:
        """Pauses audio playback and freezes the lyric clock."""
        if self._is_playing and not self._is_paused:
            pygame.mixer.music.pause()
            self._accumulated_time += time.perf_counter() - self._start_perf_time
            self._is_paused = True

    def unpause(self) -> None:
        """Resumes audio playback and unfreezes the lyric clock."""
        if self._is_playing and self._is_paused:
            pygame.mixer.music.unpause()
            self._start_perf_time = time.perf_counter()
            self._is_paused = False

    def toggle_pause(self) -> bool:
        """Toggles pause/resume state. Returns True if now paused, False if playing."""
        if self._is_paused:
            self.unpause()
            return False
        else:
            self.pause()
            return True

    def restart_section(self) -> None:
        """Restarts playback from section start (0.0s local timing / offset_seconds audio timing)."""
        self.load_and_start()

    def seek(self, delta_seconds: float) -> float:
        """
        Seeks backward or forward relative to current section time.
        Returns the new section elapsed time.
        """
        current_time = self.get_elapsed_section_time()
        target_section_time = max(0.0, current_time + delta_seconds)
        target_audio_offset = self.offset_seconds + target_section_time

        try:
            pygame.mixer.music.play(start=target_audio_offset)
            self._start_perf_time = time.perf_counter()
            self._accumulated_time = target_section_time
            if self._is_paused:
                pygame.mixer.music.pause()
        except pygame.error:
            # Fall back gracefully if seeking beyond audio bounds
            pass

        return target_section_time

    def is_finished(self) -> bool:
        """Returns True if audio playback has finished."""
        if not self._is_playing:
            return True
        return not pygame.mixer.music.get_busy() and not self._is_paused

    def stop(self) -> None:
        """Stops playback and cleans up audio resources."""
        if self._is_initialized:
            try:
                pygame.mixer.music.stop()
            except pygame.error:
                pass
        self._is_playing = False
        self._is_paused = False
