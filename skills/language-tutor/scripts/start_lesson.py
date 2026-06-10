import os
import re
import sys

# Reconfigure stdout to utf-8 to avoid UnicodeEncodeErrors on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TRACKER_FILE = "progress_tracker.md"

def start_lesson():
    if not os.path.exists(TRACKER_FILE):
        print(f"Error: {TRACKER_FILE} not found.")
        return

    with open(TRACKER_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # Find the first unstarted lesson
    # Pattern looks for: - [ ] **Lesson X.Y**: folder_name (Description) or - `[ ]` **Lesson X**:
    pattern = r"- (?:`\[ \]`|\[ \]) \*\*Lesson \d+(?:\.\d+)?\*\*: ([a-zA-Z0-9_]+) \((.*?)\)"
    match = re.search(pattern, content)


    if not match:
        print("No unstarted lessons found! You are either done or all lessons are in progress/skipped.")
        return

    folder_name = match.group(1)
    description = match.group(2)
    
    # Replace the first [ ] or `[ ]` with [/] or `[/]` for this specific line
    line_to_replace = match.group(0)
    new_line = line_to_replace.replace("- [ ]", "- [/]", 1).replace("- `[ ]`", "- `[/]`", 1)
    new_content = content.replace(line_to_replace, new_line, 1)

    with open(TRACKER_FILE, "w", encoding="utf-8") as f:
        f.write(new_content)

    print("=" * 50)
    print(f"🚀 Starting New Lesson: {folder_name}")
    print(f"Topic: {description}")
    print("=" * 50)
    print(f"I have marked this lesson as 'In Progress' in your {TRACKER_FILE}.")
    print("\nNext steps:")
    print(f"1. Read the theory: lessons/{folder_name}/theory.md")
    print(f"2. Study the vocabulary: lessons/{folder_name}/vocabulary.md")
    print(f"3. Do the exercises: lessons/{folder_name}/exercises.md")
    print(f"4. Write answers in: lessons/{folder_name}/my_answers.md")
    cmd = os.path.basename(sys.executable)
    print(f"5. Export vocabulary to Anki: {cmd} skills/language-tutor/scripts/generate_anki.py {folder_name}")
    print("\nViel Erfolg! (Good luck!)")

if __name__ == "__main__":
    start_lesson()
