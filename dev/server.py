"""Local-only fixture API. No real accounts or credentials are used."""

import json
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.parse import parse_qs, urlsplit

TOKEN = "01234567890123456789"
SCENARIOS = {"free", "premium", "expired", "empty", "error", "unauthorized", "malformed"}
LOCK = Lock()
STATE = {"scenario": "free", "timestamp": datetime.now(UTC).isoformat()}
SAMPLE = {
    "soc": 72,
    "socDisplay": 72,
    "socBMS": 70,
    "charging": False,
    "soh": 98,
    "slowChargePort": False,
    "normalChargePort": False,
    "rapidChargePort": False,
    "speed": 0,
    "odo": 12345,
    "auxBatteryVoltage": 12.6,
    "dcBatteryVoltage": 360,
    "dcBatteryCurrent": -20,
    "dcBatteryPower": -7.2,
    "cec": 2000,
    "ced": 1800,
    "batteryMinTemperature": 20,
    "batteryMaxTemperature": 22,
    "batteryInletTemperature": 19,
    "outsideTemperature": 15,
    "latitude": 52.52,
    "longitude": 13.405,
    "altitude": 34,
    "accuracy": 8,
}
LOCATION = {"latitude", "longitude", "altitude", "accuracy"}


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parts = urlsplit(self.path)
        if parts.path != "/integrations/homeassistant/123456":
            self.respond(404, {"message": "Not found"})
            return
        with LOCK:
            scenario = STATE["scenario"]
            timestamp = STATE["timestamp"]
        if self.headers.get("Authorization") != f"123456 {TOKEN}" or scenario == "unauthorized":
            self.respond(401, {"message": "Invalid credentials"})
            return
        if scenario == "error":
            self.respond(503, {"message": "Fixture service unavailable"})
            return
        if scenario == "malformed":
            self.respond(200, {"unexpected": True})
            return
        premium = scenario == "premium"
        data = dict(SAMPLE) if premium else {"soc": SAMPLE["soc"]}
        if parse_qs(parts.query).get("includeLocation") != ["true"]:
            data = {key: value for key, value in data.items() if key not in LOCATION}
        data.update(timestamp=timestamp, updatedAt=timestamp)
        if scenario == "empty":
            data = {"soc": None}
        self.respond(
            200,
            {
                "premium": premium,
                "premiumUntil": (datetime.now(UTC) + timedelta(days=1)).isoformat()
                if premium
                else None,
                "data": data,
            },
        )

    def do_POST(self):
        scenario = urlsplit(self.path).path.removeprefix("/scenario/")
        if scenario not in SCENARIOS:
            self.respond(400, {"scenarios": sorted(SCENARIOS)})
            return
        with LOCK:
            STATE.update(scenario=scenario, timestamp=datetime.now(UTC).isoformat())
        self.respond(200, {"scenario": scenario})

    def log_message(self, format, *args):
        """Keep even fixture account identifiers out of default HTTP logs."""


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
