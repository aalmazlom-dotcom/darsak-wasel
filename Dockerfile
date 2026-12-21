FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

WORKDIR /srv

# Installed before the source code, so a code change does not reinstall the libraries.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# The application never needs root rights.
RUN useradd --system --no-create-home darsak
USER darsak

EXPOSE 10000

# Creates the tables and demo data on the first start, then runs gunicorn on $PORT.
CMD ["python", "manage.py", "serve"]
