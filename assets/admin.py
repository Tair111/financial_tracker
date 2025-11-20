from django.contrib import admin
from .models import Asset

@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ['name', 'ticker', 'quantity', 'purchase_price', 'asset_type', 'total_amount']
    list_filter = ['asset_type']
    search_fields = ['name', 'ticker']
