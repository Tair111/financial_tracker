from django.db import models

class Asset(models.Model):
    ASSET_TYPES = (
        ('STOCK', 'Акция'),
        ('BOND', 'Облигация'),
        ('CRYPTO', 'Криптовалюта'),
    )

    name = models.CharField(max_length=100, verbose_name="Название актива")
    ticker = models.CharField(max_length=20, verbose_name="Тикер")
    quantity = models.DecimalField(max_digits=15, decimal_places=6, verbose_name="Количество")
    purchase_price = models.DecimalField(max_digits=15, decimal_places=2, verbose_name="Цена покупки")
    asset_type = models.CharField(max_length=10, choices=ASSET_TYPES, verbose_name="Тип актива")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Актив"
        verbose_name_plural = "Активы"

    @property
    def total_amount(self):
        return self.quantity * self.purchase_price

    def __str__(self):
        return f"{self.name} ({self.ticker})"


class TelegramBot(models.Model):
    token = models.CharField(max_length=200, verbose_name="Токен бота")
    webhook_url = models.CharField(max_length=200, blank=True, verbose_name="Webhook URL")
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Telegram Бот"
        verbose_name_plural = "Telegram Боты"

    def __str__(self):
        return f"Бот ({self.id})"
