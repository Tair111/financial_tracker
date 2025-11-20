from django.shortcuts import render, get_object_or_404, redirect
from .models import Asset
from .forms import AssetForm

def asset_list(request):
    assets = Asset.objects.all()
    form = None

    # Если есть данные POST - обрабатываем форму
    if request.method == 'POST':
        form = AssetForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('asset_list')
    else:
        form = AssetForm()

    # Считаем общие суммы по типам активов
    total_by_type = {}
    for asset_type in Asset.ASSET_TYPES:
        type_assets = assets.filter(asset_type=asset_type[0])
        total = sum(asset.total_amount for asset in type_assets)
        total_by_type[asset_type[1]] = total

    context = {
        'assets': assets,
        'total_by_type': total_by_type,
        'grand_total': sum(asset.total_amount for asset in assets),
        'form': form,
        'editing': False
    }
    return render(request, 'assets/list.html', context)

def asset_create(request):
    if request.method == 'POST':
        form = AssetForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('asset_list')
    else:
        form = AssetForm()

    assets = Asset.objects.all()
    total_by_type = {}
    for asset_type in Asset.ASSET_TYPES:
        type_assets = assets.filter(asset_type=asset_type[0])
        total = sum(asset.total_amount for asset in type_assets)
        total_by_type[asset_type[1]] = total

    context = {
        'assets': assets,
        'total_by_type': total_by_type,
        'grand_total': sum(asset.total_amount for asset in assets),
        'form': form,
        'editing': False
    }
    return render(request, 'assets/list.html', context)

def asset_edit(request, asset_id):
    asset = get_object_or_404(Asset, id=asset_id)

    if request.method == 'POST':
        form = AssetForm(request.POST, instance=asset)
        if form.is_valid():
            form.save()
            return redirect('asset_list')
    else:
        form = AssetForm(instance=asset)

    assets = Asset.objects.all()
    total_by_type = {}
    for asset_type in Asset.ASSET_TYPES:
        type_assets = assets.filter(asset_type=asset_type[0])
        total = sum(asset.total_amount for asset in type_assets)
        total_by_type[asset_type[1]] = total

    context = {
        'assets': assets,
        'total_by_type': total_by_type,
        'grand_total': sum(asset.total_amount for asset in assets),
        'form': form,
        'editing': True
    }
    return render(request, 'assets/list.html', context)

def asset_delete(request, asset_id):
    asset = get_object_or_404(Asset, id=asset_id)
    asset.delete()
    return redirect('asset_list')
