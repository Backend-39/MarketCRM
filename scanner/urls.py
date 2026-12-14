from django.urls import path
from .views import ScanView, StartScanView

urlpatterns = [
    path("scan/", StartScanView.as_view(), name="start-scan"),
    path("scan/sale/<int:sale_id>/", ScanView.as_view(), name='scan'),
]