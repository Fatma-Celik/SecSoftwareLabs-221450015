from flask import Flask, jsonify

app = Flask(__name__)

Olayy = [
    {"id": 1, "severity": "low", "type": "port-scan"},
    {"id": 2, "severity": "high", "type": "bruteforce"},
    {"id": 3, "severity": "medium", "type": "sql-injection"},
    {"id": 4, "severity": "low", "type": "ping-sweep"},
    {"id": 5, "severity": "high", "type": "malware"},
    {"id": 6, "severity": "medium", "type": "xss-attempt"},
    {"id": 7, "severity": "low", "type": "failed-login"},
    {"id": 8, "severity": "high", "type": "suspicious-login"}
]

@app.route('/api/events', methods=['GET'])
def get_events():
    return jsonify(Olayy), 200

@app.route('/api/events/high', methods=['GET'])
def get_high_events():
    high_events = [event for event in Olayy if event["severity"] == "high"]
    return jsonify(high_events), 200

@app.route('/api/summary', methods=['GET'])
def get_summary():
    summary = {
        "total": len(Olayy),
        "low": sum(1 for e in Olayy if e["severity"] == "low"),
        "medium": sum(1 for e in Olayy if e["severity"] == "medium"),
        "high": sum(1 for e in Olayy if e["severity"] == "high")
    }
    return jsonify(summary), 200

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

if __name__ == '__main__':
    app.run(port=5000, debug=True)