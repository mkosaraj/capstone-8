from django.db.models import Q
from django.shortcuts import render

from .models import Device


def dashboard(request):
    devices = Device.objects.all()
    context = {
        "total_devices": devices.count(),
        "online_devices": devices.filter(status=Device.Status.ONLINE).count(),
        "offline_devices": devices.filter(status=Device.Status.OFFLINE).count(),
        "location_count": devices.values("location").distinct().count(),
    }
    return render(request, "devices/dashboard.html", context)


def device_list(request):
    q = request.GET.get("q", "").strip()
    device_type = request.GET.get("device_type", "")
    status = request.GET.get("status", "")

    # Ignore values outside the model choices so the query string can't inject arbitrary filters.
    if device_type not in Device.DeviceType.values:
        device_type = ""
    if status not in Device.Status.values:
        status = ""

    devices = Device.objects.all()
    if q:
        devices = devices.filter(
            Q(device_name__icontains=q)
            | Q(device_id__icontains=q)
            | Q(ip_address__icontains=q)
            | Q(location__icontains=q)
        )
    if device_type:
        devices = devices.filter(device_type=device_type)
    if status:
        devices = devices.filter(status=status)

    context = {
        "devices": devices,
        "q": q,
        "selected_type": device_type,
        "selected_status": status,
        "type_choices": Device.DeviceType.choices,
        "status_choices": Device.Status.choices,
        "is_filtered": bool(q or device_type or status),
    }
    return render(request, "devices/device_list.html", context)
