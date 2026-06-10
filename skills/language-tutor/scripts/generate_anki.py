import os
import sys
import re

# Reconfigure stdout to utf-8 to avoid UnicodeEncodeErrors on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def get_base_word(word):
    # Remove articles der/die/das at the start
    w = re.sub(r'^(der|die|das)\s+', '', word, flags=re.IGNORECASE).strip()
    # Remove anything in parentheses
    w = w.split('(')[0].strip()
    # Remove anything after a slash
    w = w.split('/')[0].strip()
    # Lowercase
    return w.lower()

def parse_vocabulary_table(vocab_file):
    if not os.path.exists(vocab_file):
        print(f"Error: {vocab_file} does not exist.")
        return None

    cards = []
    with open(vocab_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    in_table = False
    for line in lines:
        line = line.strip()
        if not line.startswith("|"):
            continue
        
        cols = [c.strip() for c in line.split("|")[1:-1]]
        if not cols:
            continue
            
        first_col = cols[0].lower()
        if "немецкий" in first_col or "deutsch" in first_col or "german" in first_col:
            in_table = True
            continue
            
        if all(col == "" or set(col).issubset({"-", ":", " "}) for col in cols):
            continue
            
        if in_table and len(cols) >= 2:
            german = cols[0]
            russian = cols[1]
            
            if not german and not russian:
                continue
                
            example_de = cols[2] if len(cols) > 2 else ""
            example_ru = cols[3] if len(cols) > 3 else ""
            
            example = ""
            if example_de or example_ru:
                if example_de and example_ru:
                    example = f"{example_de} — {example_ru}"
                elif example_de:
                    example = example_de
                else:
                    example = example_ru
                
            cards.append((german, russian, example, example_de))
            
    return cards

import argparse

def get_current_lesson():
    tracker_path = "progress_tracker.md"
    if not os.path.exists(tracker_path):
        return None
    with open(tracker_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # 1. Look for first in-progress lesson: - [/] **Lesson X**: folder_name (Description)
    in_progress_match = re.search(r"- (?:`\[\/\]`|\[\/\]) \*\*Lesson \d+(?:\.\d+)?\*\*: ([a-zA-Z0-9_]+)", content)
    if in_progress_match:
        return in_progress_match.group(1)
        
    # 2. Look for first unstarted lesson: - [ ] **Lesson X**: folder_name (Description)
    unstarted_match = re.search(r"- (?:`\[ \]`|\[ \]) \*\*Lesson \d+(?:\.\d+)?\*\*: ([a-zA-Z0-9_]+)", content)
    if unstarted_match:
        return unstarted_match.group(1)
        
    return None

def generate_for_lesson(lesson_folder):
    lesson_path = os.path.join("lessons", lesson_folder)
    
    if not os.path.exists(lesson_path):
        print(f"Error: Lesson directory {lesson_path} does not exist.")
        return False
        
    vocab_file = os.path.join(lesson_path, "vocabulary.md")
    output_file = os.path.join(lesson_path, "anki_vocab.txt")

    
    if not os.path.exists(vocab_file):
        print(f"Error: {vocab_file} not found. Make sure you create it first!")
        return False
        
    cards = parse_vocabulary_table(vocab_file)
    if cards is None:
        return False
        
    if not cards:
        print(f"Warning: No vocabulary entries found in {vocab_file}.")
        return True
        
    print(f"\nProcessing lesson: {lesson_folder}")

    existing_words = {}
    lessons_dir = "lessons"
    for other_folder in os.listdir(lessons_dir):
        if other_folder >= lesson_folder:
            continue
        anki_txt_path = os.path.join(lessons_dir, other_folder, "anki_vocab.txt")
        if os.path.exists(anki_txt_path):
            with open(anki_txt_path, "r", encoding="utf-8") as f:
                for line in f:
                    parts = line.strip().split(";")
                    if parts:
                        word_de = parts[0].strip()
                        word_de_clean = re.sub(r'\s*\[sound:.*?\]\s*', '', word_de)
                        if word_de_clean:
                            base = get_base_word(word_de_clean)
                            if base:
                                existing_words[base] = other_folder

    duplicates_found = []
    
    with open(output_file, "w", encoding="utf-8") as f:
        for german, russian, example, example_de in cards:
            word_base_for_lookup = get_base_word(german)
            if word_base_for_lookup in existing_words:
                prev_lesson = existing_words[word_base_for_lookup]
                print(f"  - Skipping duplicate word: '{german}' (already exists in lesson '{prev_lesson}')")
                duplicates_found.append((german, prev_lesson))
                continue
            
            f.write(f"{german};{russian};{example}\n")
            
    if duplicates_found:
        print("\n" + "!" * 50)
        print("WARNING: DUPLICATE WORDS FOUND!")
        print("The following words were already present in previous lessons and were SKIPPED:")
        for word, prev_lesson in duplicates_found:
            print(f"  - '{word}' (found in {prev_lesson})")
        print("!" * 50 + "\n")
        
    print("=" * 50)
    print(f"Lesson '{lesson_folder}' successfully processed!")
    print(f"Text import: {output_file}")
    print(f"Total cards: {len(cards) - len(duplicates_found)}")
    print("=" * 50)
    print("How to import to Anki:")
    print("1. Open Anki on your computer/phone.")
    print("2. Click 'Import File' and select the anki_vocab.txt file.")
    print("3. Set field separator to 'Semicolon' and map columns to your card fields:")
    print("   - Column 1 -> German Word")
    print("   - Column 2 -> Russian Translation")
    print("   - Column 3 -> Example / Context")
    print("=" * 50)
    print("\nTTS Setup (one-time, in Anki card template):")
    print("  Edit card template -> Front Template, add:")
    print("    {{tts de_DE:Front}}")
    print("  This enables auto-pronunciation of the German word on AnkiDroid 2.17+")
    print("=" * 50)
    return True

def main():
    parser = argparse.ArgumentParser(
        description="German Tutor Vocabulary Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate files for the current active lesson (from progress_tracker.md)
  python %(prog)s
  python %(prog)s --current

  # Generate files for a specific lesson
  python %(prog)s 01_begruessung
  python %(prog)s --lesson 01_begruessung

  # Generate files for all lessons missing them (vocab.txt or anki_vocab.txt)
  python %(prog)s --all-missing

  # Regenerate files for all lessons
  python %(prog)s --all
"""
    )
    
    parser.add_argument(
        "positional_lesson",
        nargs="?",
        help="Name of the lesson folder (e.g., 01_begruessung)"
    )
    parser.add_argument(
        "-l", "--lesson",
        help="Name of the lesson folder (alternative to positional argument)"
    )
    parser.add_argument(
        "-c", "--current",
        action="store_true",
        help="Generate for the current active lesson (default if no other mode is selected)"
    )
    parser.add_argument(
        "-m", "--all-missing",
        action="store_true",
        help="Generate for all lessons that have vocabulary.md but are missing generated outputs"
    )
    parser.add_argument(
        "-a", "--all",
        action="store_true",
        help="Generate for all lessons that have vocabulary.md"
    )


    args = parser.parse_args()
    
    # Determine target mode
    lesson = args.positional_lesson or args.lesson
    
    if lesson:
        generate_for_lesson(lesson)
        return
        
    if args.all:
        lessons_dir = "lessons"
        if not os.path.exists(lessons_dir):
            print(f"Error: {lessons_dir} directory not found.")
            sys.exit(1)
        for folder in sorted(os.listdir(lessons_dir)):
            lesson_path = os.path.join(lessons_dir, folder)
            vocab_file = os.path.join(lesson_path, "vocabulary.md")
            if os.path.isdir(lesson_path) and os.path.exists(vocab_file):
                generate_for_lesson(folder)
        return

    if args.all_missing:
        lessons_dir = "lessons"
        if not os.path.exists(lessons_dir):
            print(f"Error: {lessons_dir} directory not found.")
            sys.exit(1)
        for folder in sorted(os.listdir(lessons_dir)):
            lesson_path = os.path.join(lessons_dir, folder)
            vocab_file = os.path.join(lesson_path, "vocabulary.md")
            if os.path.isdir(lesson_path) and os.path.exists(vocab_file):
                anki_txt = os.path.join(lesson_path, "anki_vocab.txt")
                if not os.path.exists(anki_txt):
                    generate_for_lesson(folder)
        return

    # Default to current lesson if --current is specified or if no other flags are set
    current_lesson = get_current_lesson()
    if not current_lesson:
        print("Error: Could not detect the current active lesson from progress_tracker.md.")
        sys.exit(1)
    print(f"Auto-detected current active lesson: {current_lesson}")
    generate_for_lesson(current_lesson)

if __name__ == "__main__":
    main()
