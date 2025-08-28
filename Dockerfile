FROM python:3.12-slim

# Create the app directory
RUN mkdir "/app"

# Set the working directory inside the container
WORKDIR /app

# Prevents Python from writing pyc files to disk
ENV PYTHONDONTWRITEBYTECODE=1

#Prevents Python from buffering stdout and stderr
ENV PYTHONUNBUFFERED=1

# Upgrade pip
RUN pip install --upgrade pip

COPY requirements.txt /app/

RUN pip install --no-cache-dir -r requirements.txt

# Copie du code source
COPY . /app/

EXPOSE 8000

# Utilisateur non root
RUN useradd -m django && chown -R django:django /app
USER django

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
