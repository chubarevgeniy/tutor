import os
import sys
import re

# Reconfigure stdout to utf-8 to avoid UnicodeEncodeErrors on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TRACKER_FILE = "progress_tracker.md"

def skip_lesson(target):
    if not os.path.exists(TRACKER_FILE):
        print(f"Error: {TRACKER_FILE} not found.")
        return

    with open(TRACKER_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # Match lines like: - [ ] **Lesson 1**: 01_begruessung ... or - [/] ...
    # We want to find the line that contains the target (either number or folder name)
    lines = content.split('\n')
    found = False
    
    for i, line in enumerate(lines):
        if "- [ ]" in line or "- [/]" in line or "- `[ ]`" in line or "- `[/]`" in line:
            if target.lower() in line.lower():
                lines[i] = (line.replace("- [ ]", "- [s]")
                            .replace("- [/]", "- [s]")
                            .replace("- `[ ]`", "- `[s]`")
                            .replace("- `[/]`", "- `[s]`"))
                found = True
                print(f"✅ Marked as skipped: {lines[i].strip()}")
                break
                
    if not found:
        print(f"❌ Could not find an active or unstarted lesson matching '{target}'.")
        return

    with open(TRACKER_FILE, "w", encoding="utf-8") as f:
        f.write('\n'.join(lines))

    cmd = os.path.basename(sys.executable)
    print(f"\nYou can now run '{cmd} skills/language-tutor/scripts/start_lesson.py' to move to the next topic.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        cmd = os.path.basename(sys.executable)
        print(f"Usage: {cmd} skills/language-tutor/scripts/skip_lesson.py <lesson_number_or_name>")
        print(f"Example: {cmd} skills/language-tutor/scripts/skip_lesson.py 1")
        print(f"Example: {cmd} skills/language-tutor/scripts/skip_lesson.py 01_begruessung")
        sys.exit(1)
        
    skip_lesson(sys.argv[1])
