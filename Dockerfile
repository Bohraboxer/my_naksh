FROM python:3.11-slim

WORKDIR /app



# Install dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# Application code and data (no .env; pass at runtime or use env file)
COPY main.py .
COPY app/ app/
COPY data/ data/

EXPOSE 8000

# running the app on port 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
