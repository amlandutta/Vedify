# Vedify

Vedify is a FastAPI web app for Vedic chart calculations using `jyotishganit`.

## Local Run

```powershell
C:\Users\catal\AppData\Local\Python\pythoncore-3.14-64\python.exe -m pip install -r requirements.txt
C:\Users\catal\AppData\Local\Python\pythoncore-3.14-64\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/`.

## Render Deployment

This repo includes `render.yaml`. Create a Render web service from the GitHub repo and Render will use:

```bash
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port $PORT
```
