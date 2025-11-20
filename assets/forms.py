from django import forms
from .models import Asset

class AssetForm(forms.ModelForm):
    class Meta:
        model = Asset
        fields = ['name', 'ticker', 'asset_type', 'quantity', 'purchase_price']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Например: Сбербанк'}),
            'ticker': forms.TextInput(attrs={'placeholder': 'Например: SBER'}),
            'quantity': forms.NumberInput(attrs={'step': '0.000001'}),
            'purchase_price': forms.NumberInput(attrs={'step': '0.01'}),
        }
        labels = {
            'name': 'Название актива',
            'ticker': 'Тикер',
            'asset_type': 'Тип актива',
            'quantity': 'Количество',
            'purchase_price': 'Цена покупки (₽)',
        }
