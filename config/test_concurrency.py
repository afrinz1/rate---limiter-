
import requests
from concurrent.futures import ThreadPoolExecutor
from collections import Counter

URL = "http://127.0.0.1:8000/api/policy/test-rate-limit/"

API_KEY = "9XATJg4ve8MxgZfOIU2D8svgKhFtXZfbryI4ur8UszM"

HEADERS = {
    "X-API-KEY": API_KEY
}

TOTAL_REQUESTS = 20


def send_request(_):
    try:
        response = requests.get(
            URL,
            headers=HEADERS,
            timeout=15
        )

        return response.status_code

    except requests.RequestException as error:
        print("Request failed:", error)
        return "ERROR"


with ThreadPoolExecutor(max_workers=20) as executor:

    results = list(
        executor.map(send_request, range(TOTAL_REQUESTS))
    )


counts = Counter(results)

print("\n--- CONCURRENCY TEST RESULTS ---")
print("Total requests:", TOTAL_REQUESTS)
print("Successful:", counts[200])
print("Rate limited:", counts[429])
print("Errors:", counts["ERROR"])
print("All statuses:", counts)
