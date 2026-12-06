FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn
COPY . .
# database, uploads and the secret key live in the /data volume
ENV HELPDESK_DB=sqlite:////data/helpdesk.db \
    HELPDESK_UPLOADS=/data/uploads \
    PYTHONUNBUFFERED=1
VOLUME /data
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "app:app"]
