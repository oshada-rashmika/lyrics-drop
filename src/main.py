"""
Terminal Lyrics Player - Main CLI Application Entry Point.
"""
import sys
import time
from pathlib import Path
from typing import List, Optional

# Enforce UTF-8 encoding on Windows console streams
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from rich.console import Console  # type: ignore
from rich.panel import Panel  # type: ignore
from rich.prompt import Prompt  # type: ignore
from rich.table import Table  # type: ignore
from rich.live import Live  # type: ignore

from src.config import SONGS_DIR, BASE_DIR
from src.lyrics import load_song, SongData, LyricsValidationError
from src.player import AudioPlayer
from src.terminal import LyricsTerminalRenderer
from src.keyboard import NonBlockingKeyboard

console = Console()


def discover_available_songs() -> List[Path]:
    """Scans songs/ directory for valid JSON files."""
    if not SONGS_DIR.exists():
        return []
    return sorted(list(SONGS_DIR.glob("*.json")))


def display_song_menu(song_paths: List[Path]) -> Optional[Path]:
    """Displays an aesthetic terminal menu for selecting available songs."""
    console.clear()

    table = Table(
        title="♪ Terminal Lyrics Player - Song Library ♪",
        title_style="bold cyan",
        header_style="bold magenta",
        border_style="dim cyan",
    )
    table.add_column("#", justify="center", style="bold yellow", width=4)
    table.add_column("Song Title", style="bold white")
    table.add_column("File Name", style="dim cyan")
    table.add_column("Status", justify="center")

    loaded_songs = []
    for idx, path in enumerate(song_paths, 1):
        try:
            song = load_song(path)
            audio_ok = song.audio_path.exists()
            status = "[bold green]Ready[/bold green]" if audio_ok else "[bold red]Audio Missing[/bold red]"
            table.add_row(str(idx), song.title, path.name, status)
            loaded_songs.append((path, song, audio_ok))
        except Exception:
            table.add_row(str(idx), f"[dim red]Invalid JSON: {path.name}[/dim red]", path.name, "[red]Error[/red]")
            loaded_songs.append((path, None, False))

    console.print(table)
    console.print()

    choice = Prompt.ask(
        "[bold cyan]Select a song number to play[/bold cyan] (or [bold yellow]'q'[/bold yellow] to quit)",
        default="1",
    )

    if choice.lower() == "q":
        return None

    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(song_paths):
            return song_paths[idx]

    console.print("[red]Invalid selection.[/red]")
    time.sleep(1)
    return None


def run_player(song_path: Path) -> None:
    """Executes the playback and lyrics display loop for a selected song."""
    try:
        song = load_song(song_path)
    except (LyricsValidationError, FileNotFoundError) as e:
        console.print(f"[bold red]Failed to load song data:[/bold red] {e}")
        sys.exit(1)

    # Validate audio file presence
    if not song.audio_path.exists():
        console.print()
        panel_content = (
            f"[bold red]Audio file not found:[/bold red] [yellow]{song.audio_path}[/yellow]\n\n"
            f"[bold white]How to fix:[/bold white]\n"
            f"1. Place your legally obtained audio file at: [cyan]{song.audio_path.relative_to(BASE_DIR)}[/cyan]\n"
            f"2. Or test out-of-the-box right now by running:\n"
            f"   [bold green]python -m src.generate_demo[/bold green]\n"
            f"   [bold green]python -m src.main demo[/bold green]"
        )
        console.print(Panel(panel_content, title="[bold red]Missing Audio File[/bold red]", border_style="red"))
        sys.exit(1)

    # Initialize Audio Player
    try:
        player = AudioPlayer(song.audio_path, offset_seconds=song.offset)
    except Exception as e:
        console.print(f"[bold red]Audio Error:[/bold red] {e}")
        sys.exit(1)

    renderer = LyricsTerminalRenderer(song)

    console.clear()
    console.print("[dim cyan]Starting playback... Press 'q' anytime to exit.[/dim cyan]")
    time.sleep(0.5)

    player.load_and_start()

    status_msg: Optional[str] = None
    status_msg_time = 0.0

    # Live UI rendering loop
    try:
        with NonBlockingKeyboard() as kb_listener:
            with Live(
                renderer.build_frame(0.0),
                console=console,
                refresh_per_second=30,
                transient=False,
                screen=True,
            ) as live:
                while True:
                    # Poll user keyboard input
                    key = kb_listener.poll_key()
                    if key == "q":
                        status_msg = "Quitting..."
                        break
                    elif key == "p":
                        is_now_paused = player.toggle_pause()
                        status_msg = "Paused" if is_now_paused else "Resumed"
                        status_msg_time = time.time()
                    elif key == "r":
                        player.restart_section()
                        status_msg = "Restarted section"
                        status_msg_time = time.time()
                    elif key == "left":
                        new_t = player.seek(-5.0)
                        status_msg = f"Seek -5s ({new_t:.1f}s)"
                        status_msg_time = time.time()
                    elif key == "right":
                        new_t = player.seek(5.0)
                        status_msg = f"Seek +5s ({new_t:.1f}s)"
                        status_msg_time = time.time()

                    # Clear transient status message after 2 seconds
                    if status_msg and (time.time() - status_msg_time > 2.0):
                        status_msg = None

                    # Master Monotonic Elapsed Time
                    elapsed = player.get_elapsed_section_time()

                    # Update frame
                    live.update(
                        renderer.build_frame(
                            elapsed_time=elapsed,
                            is_paused=player._is_paused,
                            status_message=status_msg,
                        )
                    )

                    # Check if audio finished or reached end of lyrics (+2s grace period)
                    if player.is_finished() or (elapsed > song.total_duration + 2.0):
                        time.sleep(0.5)
                        break

                    # Precise 30 FPS tick
                    time.sleep(0.02)
    except KeyboardInterrupt:
        pass
    finally:
        player.stop()
        console.clear()
        console.print("♪ [bold cyan]Playback finished. Thank you for using Terminal Lyrics Player![/bold cyan]")


def main() -> None:
    """CLI Entry Point."""
    available_song_files = discover_available_songs()

    if len(sys.argv) > 1:
        target_name = sys.argv[1].strip()

        # Resolve direct target match (e.g., 'song1', 'demo', 'song1.json')
        matched_path: Optional[Path] = None
        for p in available_song_files:
            if p.stem.lower() == target_name.lower() or p.name.lower() == target_name.lower():
                matched_path = p
                break

        if not matched_path:
            # Direct path check
            custom_path = Path(target_name)
            if custom_path.exists():
                matched_path = custom_path

        if matched_path:
            run_player(matched_path)
            return
        else:
            console.print(f"[bold red]Song target '{target_name}' not found.[/bold red]")
            console.print("Available songs:")
            for p in available_song_files:
                console.print(f" - {p.stem}")
            sys.exit(1)

    # Interactive Menu Selection
    if not available_song_files:
        console.print("[yellow]No song timing files found in songs/ directory.[/yellow]")
        console.print("Run [bold green]python -m src.generate_demo[/bold green] to create a demo song!")
        sys.exit(0)

    selected_song_path = display_song_menu(available_song_files)
    if selected_song_path:
        run_player(selected_song_path)


if __name__ == "__main__":
    main()
