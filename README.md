# AI Backend Toolkit

A FastAPI learning project with an asynchronous mock text generation endpoint.

## Run locally

From the project root in PowerShell, create a virtual environment if you need one,
then activate it, install the dependencies, and start the application.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs) to try the endpoints.

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/` | Returns a welcome message. |
| GET | `/health` | Returns `{"status":"healthy"}`. |
| GET | `/version` | Returns the application version. |
| GET | `/models` | Returns `{"models":["gpt","llama","opus"]}`. |
| GET | `/models/{model_id}` | Returns the requested `model_id` and an `available` flag. |
| GET | `/search?query=hello` | Echoes the required `query` and integer `limit`, which defaults to 5. |
| POST | `/generate` | Validates the request and returns the prompt, model, and simulated response. |

Send `{"prompt":"Hello"}` to `POST /generate` to get
`{"prompt":"Hello","model":"llama","response":"Simulated response from llama: Hello"}`
after about two seconds. The mock service uses the prompt and model. The API also
validates `temperature` and `max_tokens` for future model integration.
