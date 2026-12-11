
from flask import Flask, jsonify, render_template_string
from collections import deque
from threading import Lock
import time
import os

app = Flask(__name__)

lock = Lock()

stats = {
    "total": 0,
    "success": 0,
    "errors": 0,
    "rps": 0,
    "history": deque(maxlen=30),
    "last_second": int(time.time()),
    "last_count": 0
}

HTML = """
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Local Server Monitor</title>
<style>
body {
    background:#101522;
    color:#fff;
    font-family:Arial;
    padding:15px;
}
h2 {color:#55c8ff}
.grid {
    display:grid;
    grid-template-columns:repeat(2,1fr);
    gap:12px;
}
.card {
    background:#1d293b;
    padding:18px;
    border-radius:13px;
}
.value {
    font-size:27px;
    font-weight:bold;
    color:#55d6a2;
    margin-top:12px;
}
.label {color:#aab8cc;font-size:13px}
canvas {
    width:100%;
    background:#1d293b;
    border-radius:12px;
    margin-top:15px;
}
.status {color:#55d6a2}
</style>
</head>
<body>

<h2>SERVER MONITOR</h2>
<p class="status">● LOCAL SERVER ONLINE</p>

<div class="grid">
<div class="card">
<div class="label">TOTAL REQUESTS</div>
<div class="value" id="total">0</div>
</div>

<div class="card">
<div class="label">CURRENT RPS</div>
<div class="value" id="rps">0</div>
</div>

<div class="card">
<div class="label">SUCCESS</div>
<div class="value" id="success">0</div>
</div>

<div class="card">
<div class="label">ERRORS</div>
<div class="value" id="errors">0</div>
</div>

<div class="card">
<div class="label">RAM USAGE</div>
<div class="value" id="ram">0 MB</div>
</div>

<div class="card">
<div class="label">CPU USAGE</div>
<div class="value" id="cpu">0%</div>
</div>
</div>

<h3>RPS HISTORY</h3>
<canvas id="chart" height="180"></canvas>

<script>
async function update() {
    try {
        const response = await fetch('/api/stats');
        const d = await response.json();

        document.getElementById('total').textContent =
            d.total.toLocaleString();

        document.getElementById('rps').textContent =
            d.rps.toLocaleString();

        document.getElementById('success').textContent =
            d.success.toLocaleString();

        document.getElementById('errors').textContent =
            d.errors.toLocaleString();

        document.getElementById('ram').textContent =
            d.ram + ' MB';

        document.getElementById('cpu').textContent =
            d.cpu + '%';

        draw(d.history);
    } catch(e) {
        console.log(e);
    }
}

function draw(data) {
    const c = document.getElementById('chart');
    const ctx = c.getContext('2d');

    const w = c.width = c.clientWidth * devicePixelRatio;
    const h = c.height = 180 * devicePixelRatio;

    ctx.clearRect(0,0,w,h);

    const max = Math.max(1,...data);
    const step = w / Math.max(1,data.length - 1);

    ctx.beginPath();
    ctx.strokeStyle = '#55d6a2';
    ctx.lineWidth = 3 * devicePixelRatio;

    data.forEach((v,i) => {
        const x = i * step;
        const y = h - (v / max) * (h - 20 * devicePixelRatio);

        if(i === 0) ctx.moveTo(x,y);
        else ctx.lineTo(x,y);
    });

    ctx.stroke();
}

setInterval(update,1000);
update();
</script>
</body>
</html>
"""

@app.before_request
def count_request():
    with lock:
        stats["total"] += 1

@app.after_request
def count_response(response):
    with lock:
        if response.status_code < 400:
            stats["success"] += 1
        else:
            stats["errors"] += 1
    return response

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/test")
def test():
    return jsonify({
        "status": "ok",
        "message": "Local test server is running"
    })

@app.route("/api/stats")
def api_stats():
    now = int(time.time())

    with lock:
        if now != stats["last_second"]:
            elapsed = max(1, now - stats["last_second"])
            count = stats["total"] - stats["last_count"]

            stats["rps"] = round(count / elapsed)
            stats["history"].append(stats["rps"])

            stats["last_second"] = now
            stats["last_count"] = stats["total"]

        data = {
            "total": stats["total"],
            "success": stats["success"],
            "errors": stats["errors"],
            "rps": stats["rps"],
            "history": list(stats["history"])
        }

    process = psutil.Process(os.getpid())
    data["ram"] = round(process.memory_info().rss / 1024 / 1024, 1)
    data["cpu"] = round(process.cpu_percent(), 1)

    return jsonify(data)

if __name__ == "__main__":
    print("SERVER: http://127.0.0.1:8000")
    app.run(host="127.0.0.1", port=8000, threaded=True)
