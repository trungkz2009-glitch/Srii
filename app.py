
from flask import Flask, jsonify, render_template
from collections import deque
from threading import Lock
import time

app = Flask(__name__)
lock = Lock()

total = 0
success = 0
errors = 0
history = deque(maxlen=30)
last_time = time.monotonic()
last_total = 0
rps = 0

@app.before_request
def count_request():
    global total
    with lock:
        total += 1

@app.after_request
def count_response(response):
    global success, errors
    with lock:
        if response.status_code < 400:
            success += 1
        else:
            errors += 1
    return response

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/test")
def test():
    return jsonify(status="ok")

@app.route("/api/stats")
def stats():
    global last_time, last_total, rps

    now = time.monotonic()

    with lock:
        elapsed = now - last_time

        if elapsed >= 1:
            rps = round((total - last_total) / elapsed)
            history.append(rps)
            last_time = now
            last_total = total

        return jsonify({
            "total": total,
            "success": success,
            "errors": errors,
            "rps": rps,
            "history": list(history)
        })

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=8000,
        threaded=True
    )
