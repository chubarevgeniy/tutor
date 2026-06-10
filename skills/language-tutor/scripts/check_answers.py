import os
import sys
import json
import re

# Reconfigure stdout to utf-8 to avoid UnicodeEncodeErrors on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def normalize(s):
    return re.sub(r'[^\w\säöüßÄÖÜ]', '', str(s).lower().strip())

def check_answers(lesson_folder):
    lesson_path = os.path.join("lessons", lesson_folder)
    solutions_file = os.path.join(lesson_path, "solutions.json")
    answers_file = os.path.join(lesson_path, "my_answers.md")

    if not os.path.exists(solutions_file):
        print(f"Error: {solutions_file} not found.")
        return
    
    if not os.path.exists(answers_file):
        print(f"Error: {answers_file} not found. Did you create it and write your answers?")
        return

    with open(solutions_file, "r", encoding="utf-8") as f:
        solutions = json.load(f)

    with open(answers_file, "r", encoding="utf-8") as f:
        answers_content = f.read()

    print(f"=== Checking Answers for {lesson_folder} ===")
    
    score = 0
    total = 0

    # Extremely simple parsing: look for lines like "1. answer", "1) answer", etc.
    # In my_answers.md, we expect the user to write under headings like "## Exercise 1"
    
    for ex_key, ex_data in solutions.items():
        print(f"\n--- {ex_key} ---")
        
        if isinstance(ex_data, list):
            questions = {str(i+1): ans for i, ans in enumerate(ex_data)}
            type_str = "structured"
        elif isinstance(ex_data, dict):
            if "answers" in ex_data and isinstance(ex_data["answers"], list):
                questions = {str(i+1): ans for i, ans in enumerate(ex_data["answers"])}
                type_str = "structured"
            else:
                type_str = ex_data.get("type", "structured")
                questions = ex_data.get("questions", {})
        else:
            continue

        if type_str == "open":
            print("📝 This is an open-ended exercise.")
            print("Please ask your AI teacher in the chat to review this exercise!")
            continue
            
        num_match = re.search(r'\d+', ex_key)
        if num_match:
            ex_num = num_match.group(0)
            ex_pattern = re.compile(rf"(?i)##[^\n]*?\b{ex_num}\b[^\n]*\n(.*?)(?=\n##|$)", re.DOTALL)
        else:
            ex_pattern = re.compile(rf"(?i)##[^\n]*?{re.escape(ex_key)}[^\n]*\n(.*?)(?=\n##|$)", re.DOTALL)
            
        match = ex_pattern.search(answers_content)
        
        if not match:
            print(f"⚠️ Could not find section for '{ex_key}' in your my_answers.md")
            continue
            
        ex_text = match.group(1)
        
        for q_num_str, correct_answer in questions.items():
            total += 1
            
            q_pattern = re.compile(rf"(?m)^{q_num_str}[\.\)]\s*(.*)")
            ans_match = q_pattern.search(ex_text)
            
            if not ans_match:
                print(f"❌ Q{q_num_str}: Not answered.")
                continue
                
            start_idx = ans_match.start()
            
            next_q_num = int(q_num_str) + 1
            next_pattern = re.compile(rf"(?m)^{next_q_num}[\.\)]\s*")
            next_match = next_pattern.search(ex_text, start_idx + len(str(q_num_str)))
            
            if next_match:
                user_ans_block = ex_text[start_idx:next_match.start()].strip()
            else:
                user_ans_block = ex_text[start_idx:].strip()
                
            user_normalized = normalize(user_ans_block)
            
            options = [str(opt).strip() for opt in str(correct_answer).split('/')]
            
            is_correct = False
            for opt in options:
                opt_norm = normalize(opt)
                if re.search(rf'\b{re.escape(opt_norm)}\b', user_normalized):
                    is_correct = True
                    break
            
            if is_correct:
                print(f"✅ Q{q_num_str}: Correct!")
                score += 1
            else:
                print(f"❌ Q{q_num_str}: Incorrect.")
                display_ans = user_ans_block.replace('\n', ' | ')
                if len(display_ans) > 60:
                    display_ans = display_ans[:57] + "..."
                print(f"   Your answer block: {display_ans}")
                print(f"   Correct answer: {correct_answer}")
 
    print("\n" + "=" * 40)
    if total > 0:
        percentage = (score / total) * 100
        print(f"🎯 Final Score: {score}/{total} ({percentage:.0f}%)")
        if percentage == 100:
            print("🎉 Ausgezeichnet! (Excellent!)")
        elif percentage >= 80:
            print("👍 Sehr gut! (Very good!)")
        else:
            print("💪 Weiter üben! (Keep practicing!)")
    else:
        print("No structured questions found to grade.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        cmd = os.path.basename(sys.executable)
        print(f"Usage: {cmd} skills/language-tutor/scripts/check_answers.py <lesson_folder_name>")
        print(f"Example: {cmd} skills/language-tutor/scripts/check_answers.py 01_begruessung")
        sys.exit(1)
        
    check_answers(sys.argv[1])
