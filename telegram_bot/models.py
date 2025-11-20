from django.db import models
from django.contrib.auth.models import User

class UserSession(models.Model):
    """Модель для хранения состояния пользователя в боте"""
    user_id = models.BigIntegerField(unique=True)
    current_state = models.CharField(max_length=50, blank=True)
    temp_data = models.JSONField(default=dict)  # Временные данные формы
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Сессия пользователя"
        verbose_name_plural = "Сессии пользователей"

    def __str__(self):
        return f"Сессия {self.user_id} ({self.current_state})"
