"""Run with the app running. Only removes the ticket this test creates."""
import json
from urllib.request import Request, urlopen

def call(path, method="GET", text=None):
    data = json.dumps({"ticket_text": text}).encode() if text else None
    request = Request("http://127.0.0.1:8000" + path, data=data, method=method,
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=45) as response:
        return json.load(response)

if __name__ == "__main__":
    created = call("/triage", "POST", "I was charged twice")
    path = "/tickets/" + str(created["id"])
    try:
        assert call(path) == created
        updated = call(path, "PUT", "The app crashes")
        assert updated["ticket_text"] == "The app crashes"
        assert updated in call("/tickets")
        print("Create, read and update passed.")
    finally:
        removed = call(path, "DELETE")
        assert removed["deleted"] == created["id"]
        print("Test ticket deleted.")
