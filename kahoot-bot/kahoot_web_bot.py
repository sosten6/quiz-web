import os
import re
import sys
import time
from playwright.sync_api import sync_playwright
from groq import Groq

# Initialize Groq client
groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def get_ai_answer(question, options=None, open_ended=False):
    if open_ended:
        prompt = f"Question: {question}\nProvide a short, direct answer."
        completion = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama-3.1-8b-instant",
            temperature=0.1,
            max_tokens=20,
        )
        return completion.choices[0].message.content.strip()
    else:
        option_letters = ['A', 'B', 'C', 'D']
        options_str = "\n".join(f"{letter}: {opt}" for letter, opt in zip(option_letters, options))
        prompt = f"Question: {question}\nOptions:\n{options_str}\nSelect the correct option and respond with ONLY the letter."
        completion = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama-3.1-8b-instant",
            temperature=0.1,
            max_tokens=5,
        )
        ai_response = completion.choices[0].message.content.strip()
        match = re.search(r'[A-D]', ai_response.upper())
        return match.group() if match else 'A'

def run_bot(pin_or_url, username='', auto_next=False):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        if pin_or_url.startswith("http"):
            page.goto(pin_or_url, timeout=120000)
            print("Joined challenge mode directly!")
        else:
            page.goto("https://kahoot.it/", timeout=120000)
            page.wait_for_selector("#game-input")
            page.fill("#game-input", pin_or_url)
            page.click("button[type='submit']")

            try:
                if username:
                    page.wait_for_selector("#nickname", timeout=10000)
                    page.fill("#nickname", username)
                    page.click("button[type='submit']")
                    print(f"Joined live game mode with nickname {username}")
                else:
                    # Spin button flow (namerator selector)
                    page.wait_for_selector("button[data-functional-selector='namerator-spin-button']", timeout=15000)
                    spin_button = page.query_selector("button[data-functional-selector='namerator-spin-button']")
                    if spin_button:
                        spin_button.click()
                        print("Clicked Spin button for nickname.")

                        # Capture generated name
                        page.wait_for_selector("li[data-functional-selector='name-spinner-selected-name']", timeout=5000)
                        spun_name_elem = page.query_selector("li[data-functional-selector='name-spinner-selected-name']")
                        if spun_name_elem:
                            spun_name = spun_name_elem.inner_text().strip()
                            print(f"Spun nickname: {spun_name}")

                    # Confirm with OK Go (namerator selector)
                    page.wait_for_selector("button[data-functional-selector='namerator-continue-button']", timeout=15000)
                    ok_button = page.query_selector("button[data-functional-selector='namerator-continue-button']")
                    if ok_button:
                        ok_button.click()
                        print("Clicked OK Go to start game.")
            except Exception as e:
                print(f"Nickname flow error: {e}")

        # Game loop
        while True:
            try:
                # Manual commands from Flask
                if os.path.exists("bot_command.txt"):
                    with open("bot_command.txt") as f:
                        cmd = f.read().strip()
                    os.remove("bot_command.txt")

                    if cmd == "spin":
                        spin_button = page.query_selector("button[data-functional-selector='namerator-spin-button']")
                        if spin_button:
                            spin_button.click()
                            print("Spin nickname manually triggered.")
                            spun_name_elem = page.query_selector("li[data-functional-selector='name-spinner-selected-name']")
                            if spun_name_elem:
                                spun_name = spun_name_elem.inner_text().strip()
                                print(f"Spin nickname: {spun_name}")
                    elif cmd == "ok":
                        ok_button = page.query_selector("button[data-functional-selector='namerator-continue-button']")
                        if ok_button:
                            ok_button.click()
                            print("OK Go manually triggered.")

                # Question handling
                page.wait_for_selector("span[data-functional-selector='block-title']", timeout=60000)
                question_elem = page.query_selector("span[data-functional-selector='block-title']")
                question = question_elem.inner_text().strip() if question_elem else ""

                text_input = page.query_selector("input[data-functional-selector='answer-input']")
                if text_input:
                    print(f"Open-ended Question: {question}")
                    ai_response = get_ai_answer(question, open_ended=True)
                    text_input.fill(ai_response)
                    page.keyboard.press("Enter")
                    print(f"Answered open-ended with: {ai_response}")
                else:
                    option_buttons = page.query_selector_all("button[data-functional-selector^='answer-']")
                    options = []
                    for btn in option_buttons:
                        text_elem = btn.query_selector("p.break-long-words__WordBreak-sc-12amgy7-0")
                        if text_elem:
                            options.append(text_elem.inner_text().strip())

                    if question and options:
                        print(f"Question: {question}")
                        print(f"Options: {options}")
                        answer_letter = get_ai_answer(question, options)
                        answer_index = ord(answer_letter) - ord('A')
                        if 0 <= answer_index < len(option_buttons):
                            option_buttons[answer_index].click()
                            print(f"Answered with {answer_letter}")

                # Handle Next button after answering
                next_button = page.query_selector("button[data-functional-selector='next-button']")
                if next_button:
                    next_button.click()
                    print("Clicked Next to proceed to the next question.")

                # Handle Next button at scoreboard with 5s delay
                score_next_button = page.query_selector("button[data-functional-selector='score-next-button']")
                if score_next_button:
                    print("Scoreboard displayed. Waiting 5 seconds before clicking Next...")
                    time.sleep(5)
                    score_next_button.click()
                    print("Clicked Scoreboard Next to proceed.")

                time.sleep(1)

            except Exception as e:
                print(f"Error: {e}")
                if page.query_selector("[data-functional-selector='leaderboard']"):
                    print("Game ended!")
                    break

        browser.close()

if __name__ == "__main__":
    pin_or_url = sys.argv[1]
    nickname = sys.argv[2] if len(sys.argv) > 2 else ""
    auto_next = True if len(sys.argv) > 3 and sys.argv[3] == "yes" else False
    run_bot(pin_or_url=pin_or_url, username=nickname, auto_next=auto_next)
