import time

from config import MODEL
from gemini_client import get_client, call_gemini

client = get_client()

if client is None:
    print("API key missing. Check .env.")
else:
    print("Testing:", MODEL, flush=True)
    start = time.perf_counter()

    try:
        reply = call_gemini(
            client,
            "Reply with only READY.",
            [],
            "connection_test"
        )
        print("Response:", reply)
    except Exception as error:
        print("Error type:", type(error).__name__)
        print("Error:", str(error))

    print("Seconds:", round(time.perf_counter() - start, 1))