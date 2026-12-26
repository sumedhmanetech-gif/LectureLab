from gemini_client import get_client

client = get_client()

if client is None:
    print("API key missing.")
else:
    try:
        models = client.models.list(
            config={
                "http_options": {"timeout": 15000}
            }
        )

        for model in models:
            if "flash" in (model.name or "").lower():
                print(model.name)

    except Exception as error:
        print(type(error).__name__, str(error))