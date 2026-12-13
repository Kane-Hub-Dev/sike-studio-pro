FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SIKE_DATA_DIR=/data
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home studio && mkdir /data && chown studio:studio /data
COPY --chown=studio:studio . .
USER studio
EXPOSE 8010
CMD ["uvicorn","server:app","--host","0.0.0.0","--port","8010","--proxy-headers"]
