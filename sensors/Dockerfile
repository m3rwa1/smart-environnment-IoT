FROM python:3.11-slim

# Empêche Python de mettre en mémoire tampon les prints (logs visibles en temps réel)
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY sensors_sim.py .

CMD ["python", "sensors_sim.py"]