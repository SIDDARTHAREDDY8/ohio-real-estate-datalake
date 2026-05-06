FROM python:3.11-slim

WORKDIR /app

# System deps for psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir \
    streamlit \
    plotly \
    pandas \
    sqlalchemy==1.4.51 \
    psycopg2-binary \
    python-dotenv

COPY app.py .
COPY src/ ./src/

# Render sets PORT; Streamlit expects --server.port
ENV PORT=10000
EXPOSE 10000

CMD ["sh", "-c", "streamlit run app.py --server.port=$PORT --server.address=0.0.0.0"]
