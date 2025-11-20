# FROM python:3.11

# WORKDIR /app

# # Обновляем pip перед установкой зависимостей
# RUN pip install --upgrade pip

# # Устанавливаем зависимости
# COPY requirements.txt .
# RUN pip install --no-cache-dir -r requirements.txt

# # Копируем весь проект
# COPY . .

# # Создаем необходимые папки
# RUN mkdir -p static media

# EXPOSE 8000

# CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

FROM python:3.11

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["gunicorn", "--workers", "4", "--timeout", "120", "--log-level", "info", "--access-logfile", "-", "-b", "0.0.0.0:8000"]
