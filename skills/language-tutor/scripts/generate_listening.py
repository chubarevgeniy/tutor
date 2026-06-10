import os
import sys
import signal
import argparse
import subprocess
import json
import time

# Reconfigure stdout to utf-8 to avoid UnicodeEncodeErrors on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voicebox_api

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))

def get_lesson_path(lesson_folder):
    return os.path.join("lessons", lesson_folder)

def get_listening_md_path(lesson_folder):
    return os.path.join(get_lesson_path(lesson_folder), "listening.md")

def get_listening_wav_path(lesson_folder):
    return os.path.join(get_lesson_path(lesson_folder), "listening.wav")

def get_pid_file_path(lesson_folder):
    return os.path.join(get_lesson_path(lesson_folder), ".listening_pid")

def get_task_file_path(lesson_folder):
    return os.path.join(get_lesson_path(lesson_folder), ".listening_task.json")


def write_listening_md(lesson_folder, status, text="", questions=""):
    """Write listening.md with appropriate content based on status."""
    path = get_listening_md_path(lesson_folder)
    
    lines = ["# Упражнение на аудирование\n"]
    
    if status == "generating":
        pid_file = get_pid_file_path(lesson_folder)
        pid = ""
        if os.path.exists(pid_file):
            with open(pid_file, "r") as f:
                pid = f.read().strip()
        lines.append(f"> ⏳ Аудио генерируется...{f' (PID: {pid})' if pid else ''}")
        lines.append(f"> Для отмены: `python skills/language-tutor/scripts/generate_listening.py --cancel {lesson_folder}`\n")
    elif status == "ready":
        lines.append("🎧 [Прослушать аудио](listening.wav)\n")
    elif status == "unavailable":
        lines.append("> ⚠️ Voicebox API недоступен. Запустите Voicebox и выполните:")
        lines.append(f"> `python skills/language-tutor/scripts/generate_listening.py {lesson_folder}`\n")
    elif status == "failed":
        lines.append("> ❌ Ошибка при генерации аудио. Попробуйте снова:")
        lines.append(f"> `python skills/language-tutor/scripts/generate_listening.py {lesson_folder}`\n")
    elif status == "cancelled":
        lines.append("> 🛑 Генерация аудио отменена. Для повторной генерации:")
        lines.append(f"> `python skills/language-tutor/scripts/generate_listening.py {lesson_folder}`\n")
    
    if text:
        lines.append("---\n")
        lines.append("## Текст для аудирования\n")
        lines.append(f"<details>\n<summary>Показать текст (спойлер)</summary>\n\n{text}\n\n</details>\n")

    if questions:
        # Convert literal \n to actual newlines
        formatted_questions = questions.replace("\\n", "\n")
        lines.append("## Задание\n")
        lines.append("Прослушайте аудио и ответьте на вопросы.\n")
        lines.append(f"{formatted_questions}\n")
    
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def save_task_info(lesson_folder, text, questions):
    """Save task parameters so the background worker can access them."""
    task_file = get_task_file_path(lesson_folder)
    with open(task_file, "w", encoding="utf-8") as f:
        json.dump({"text": text, "questions": questions}, f, ensure_ascii=False)


def load_task_info(lesson_folder):
    """Load task parameters saved by the parent process."""
    task_file = get_task_file_path(lesson_folder)
    if os.path.exists(task_file):
        with open(task_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def cleanup_task_files(lesson_folder):
    """Remove PID and task files after completion."""
    for path in [get_pid_file_path(lesson_folder), get_task_file_path(lesson_folder)]:
        if os.path.exists(path):
            os.remove(path)


def is_process_alive(pid):
    """Check if a process with given PID is still running."""
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def do_cancel(lesson_folder):
    """Cancel a running background audio generation."""
    pid_file = get_pid_file_path(lesson_folder)
    
    if not os.path.exists(pid_file):
        print(f"No active generation found for lesson '{lesson_folder}'.")
        return
    
    with open(pid_file, "r") as f:
        pid = int(f.read().strip())
    
    if is_process_alive(pid):
        print(f"Cancelling audio generation (PID: {pid})...")
        try:
            os.kill(pid, signal.SIGTERM)
            # Wait briefly for process to terminate
            for _ in range(10):
                if not is_process_alive(pid):
                    break
                time.sleep(0.2)
            else:
                # Force kill if still alive
                os.kill(pid, signal.SIGKILL)
            print("Generation cancelled.")
        except ProcessLookupError:
            print("Process already finished.")
    else:
        print("Process already finished.")
    
    # Load task info for the placeholder update
    task_info = load_task_info(lesson_folder)
    
    # Update listening.md with cancelled status
    write_listening_md(
        lesson_folder, "cancelled",
        text=task_info.get("text", ""),
        questions=task_info.get("questions", "")
    )
    
    # Remove wav if it was partially written
    wav_path = get_listening_wav_path(lesson_folder)
    if os.path.exists(wav_path):
        os.remove(wav_path)
    
    cleanup_task_files(lesson_folder)


def do_status(lesson_folder):
    """Check the status of audio generation."""
    pid_file = get_pid_file_path(lesson_folder)
    wav_path = get_listening_wav_path(lesson_folder)
    md_path = get_listening_md_path(lesson_folder)
    
    if os.path.exists(wav_path):
        print(f"✅ Аудио готово: {wav_path}")
        return
    
    if not os.path.exists(pid_file):
        if os.path.exists(md_path):
            print("⚠️ Аудио не сгенерировано (нет активной генерации).")
        else:
            print(f"Нет упражнения на аудирование для урока '{lesson_folder}'.")
        return
    
    with open(pid_file, "r") as f:
        pid = int(f.read().strip())
    
    if is_process_alive(pid):
        print(f"⏳ Аудио генерируется... (PID: {pid})")
    else:
        print("⚠️ Фоновый процесс завершился, но аудио не создано. Возможно произошла ошибка.")
        cleanup_task_files(lesson_folder)


def background_worker(lesson_folder):
    """
    This function runs in the background subprocess.
    It generates the audio file and updates listening.md when done.
    """
    task_info = load_task_info(lesson_folder)
    text = task_info.get("text", "")
    questions = task_info.get("questions", "")
    
    wav_path = get_listening_wav_path(lesson_folder)
    
    success = voicebox_api.generate_audio_file(text, wav_path)
    
    if success and os.path.exists(wav_path):
        write_listening_md(lesson_folder, "ready", text=text, questions=questions)
        print(f"✅ Audio generated: {wav_path}")
    else:
        write_listening_md(lesson_folder, "failed", text=text, questions=questions)
        print(f"❌ Audio generation failed for lesson '{lesson_folder}'")
    
    cleanup_task_files(lesson_folder)


def do_generate(lesson_folder, text, questions=""):
    """Start audio generation: create placeholder and spawn background process."""
    lesson_path = get_lesson_path(lesson_folder)
    
    if not os.path.exists(lesson_path):
        print(f"Error: Lesson directory '{lesson_path}' does not exist.")
        sys.exit(1)
    
    # Check if generation is already running
    pid_file = get_pid_file_path(lesson_folder)
    if os.path.exists(pid_file):
        with open(pid_file, "r") as f:
            pid = int(f.read().strip())
        if is_process_alive(pid):
            print(f"Audio generation already in progress (PID: {pid}).")
            print(f"Use --cancel {lesson_folder} to stop it, or --status {lesson_folder} to check.")
            return
        else:
            # Stale PID file, clean up
            cleanup_task_files(lesson_folder)
    
    # Check Voicebox availability
    if not voicebox_api.is_voicebox_available():
        print("⚠️ Voicebox API is not available.")
        voicebox_api.print_connection_error()
        write_listening_md(lesson_folder, "unavailable", text=text, questions=questions)
        print(f"\nCreated placeholder: {get_listening_md_path(lesson_folder)}")
        return
    
    # Save task info for the background worker
    save_task_info(lesson_folder, text, questions)
    
    # Spawn background process
    script_path = os.path.abspath(__file__)
    process = subprocess.Popen(
        [sys.executable, script_path, "--background-worker", lesson_folder],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True  # Detach from parent process
    )
    
    # Save PID
    with open(pid_file, "w") as f:
        f.write(str(process.pid))
    
    # Create placeholder with "generating" status
    write_listening_md(lesson_folder, "generating", text=text, questions=questions)
    
    print(f"🎙️ Audio generation started in background (PID: {process.pid})")
    print(f"   Placeholder created: {get_listening_md_path(lesson_folder)}")
    print(f"   Audio will be saved to: {get_listening_wav_path(lesson_folder)}")
    print(f"\n   Check status:  python skills/language-tutor/scripts/generate_listening.py --status {lesson_folder}")
    print(f"   Cancel:        python skills/language-tutor/scripts/generate_listening.py --cancel {lesson_folder}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate listening exercise with background audio generation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate listening exercise for a lesson
  python %(prog)s 06_wetter_und_jahreszeiten "Es war einmal..."

  # With questions
  python %(prog)s 06_wetter_und_jahreszeiten "Es war einmal..." "1. Wer ist...?\\n2. Was macht...?"

  # Check generation status
  python %(prog)s --status 06_wetter_und_jahreszeiten

  # Cancel generation
  python %(prog)s --cancel 06_wetter_und_jahreszeiten
"""
    )
    
    parser.add_argument(
        "lesson_folder",
        help="Name of the lesson folder (e.g., 06_wetter_und_jahreszeiten)"
    )
    parser.add_argument(
        "text",
        nargs="?",
        default="",
        help="German text to generate audio for"
    )
    parser.add_argument(
        "questions",
        nargs="?",
        default="",
        help="Questions for the listening exercise (optional)"
    )
    parser.add_argument(
        "--cancel",
        action="store_true",
        help="Cancel a running background audio generation"
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Check the status of audio generation"
    )
    parser.add_argument(
        "--background-worker",
        action="store_true",
        help=argparse.SUPPRESS  # Internal flag, not shown in help
    )
    
    args = parser.parse_args()
    
    if args.background_worker:
        background_worker(args.lesson_folder)
        return
    
    if args.cancel:
        do_cancel(args.lesson_folder)
        return
    
    if args.status:
        do_status(args.lesson_folder)
        return
    
    if not args.text:
        parser.error("Text is required for generating audio. Pass it as the second argument.")
    
    do_generate(args.lesson_folder, args.text, args.questions)


if __name__ == "__main__":
    main()
