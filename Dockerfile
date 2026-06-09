FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY fonts ./fonts
COPY python_meme_bot ./python_meme_bot

CMD ["python", "-m", "python_meme_bot"]
