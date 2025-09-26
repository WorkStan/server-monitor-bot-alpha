FROM python:3.13.7-alpine3.22

WORKDIR /app

RUN apk add --no-cache gcc musl-dev linux-headers python3-dev

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py config.yaml .

CMD ["python", "bot.py"]
