from flask import Flask, render_template_string, request
import threading
import subprocess

app = Flask(__name__)

bot_process = None

TEMPLATE = """
<!doctype html>
<title>Kahoot Bot Control</title>
<h1>Kahoot Bot Dashboard</h1>
<form method="post" action="/start">
  <label>PIN or Challenge URL:</label>
  <input type="text" name="pin_or_url" required><br><br>
  <label>Nickname (optional):</label>
  <input type="text" name="nickname" value=""><br><br>
  <label>Auto-click Next:</label>
  <input type="checkbox" name="auto_next" value="yes"><br><br>
  <button type="submit">Start Bot</button>
</form>
<form method="post" action="/stop">
  <button type="submit">Stop Bot</button>
</form>
<form method="post" action="/spin">
  <button type="submit">Spin Nickname</button>
</form>
<form method="post" action="/ok">
  <button type="submit">OK Go</button>
</form>
<h2>Logs</h2>
<pre id="logs"></pre>

<script>
  // Auto-refresh logs every 2 seconds
  setInterval(() => {
    fetch('/logs')
      .then(response => response.text())
      .then(data => {
        document.getElementById('logs').textContent = data;
      });
  }, 2000);
</script>
"""

@app.route("/", methods=["GET"])
def index():
    return render_template_string(TEMPLATE)

@app.route("/start", methods=["POST"])
def start_bot():
    global bot_process
    pin_or_url = request.form["pin_or_url"]
    nickname = request.form.get("nickname", "")
    auto_next = "yes" if request.form.get("auto_next") else "no"

    if bot_process is None:
        with open("bot_output.log", "w") as f:
            f.write(f"Starting bot with {pin_or_url}, nickname={nickname or 'spinner'}, auto_next={auto_next}\n")
        bot_process = subprocess.Popen(
            ["python", "kahoot_web_bot.py", pin_or_url, nickname, auto_next],
            stdout=open("bot_output.log", "a"),
            stderr=subprocess.STDOUT,
            text=True
        )
    return index()

@app.route("/stop", methods=["POST"])
def stop_bot():
    global bot_process
    if bot_process:
        bot_process.terminate()
        with open("bot_output.log", "a") as f:
            f.write("Bot stopped.\n")
        bot_process = None
    return index()

@app.route("/spin", methods=["POST"])
def spin():
    with open("bot_output.log", "a") as f:
        f.write("Spin command sent.\n")
    with open("bot_command.txt", "w") as f:
        f.write("spin")
    return index()

@app.route("/ok", methods=["POST"])
def ok():
    with open("bot_output.log", "a") as f:
        f.write("OK command sent.\n")
    with open("bot_command.txt", "w") as f:
        f.write("ok")
    return index()

@app.route("/logs", methods=["GET"])
def get_logs():
    try:
        with open("bot_output.log") as f:
            return f.read()
    except FileNotFoundError:
        return "No logs yet."

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
