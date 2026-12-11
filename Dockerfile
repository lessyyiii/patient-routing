FROM python:3.12-slim

WORKDIR /srv

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY t18_patient_routing ./t18_patient_routing
COPY kit ./kit
COPY app ./app
COPY db/init.sql ./db/init.sql
COPY tests ./tests

CMD ["python", "-m", "t18_patient_routing.demo"]
