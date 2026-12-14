from django.urls import path
from .views import *

urlpatterns = [
    path('main/', CoverView.as_view(), name='cover'),
    path('for_clients/', ForClientsView.as_view(), name='for-clients'),

    path('', SectionsView.as_view(), name='sections'),
    path('products/', ProductsView.as_view(), name='products'),
    path('products/<int:id>/edit/', EditProductView.as_view(), name='edit-product'),
    path('products/<int:id>/delete/confirm/', DeleteProductConfirmView.as_view(), name='delete-product-confirm'),
    path('products/<int:id>/delete/', DeleteProductView.as_view(), name='delete-product'),
    path('products/import/', ImportProductView.as_view(), name='import-product'),
    path('products/import/history/', ImportProductHistoryView.as_view(), name='import-product-history'),
    path('products/import/history/<int:id>/delete/confirm/', DeleteImportProductConfirmView.as_view(), name='delete-import-product-history-confirm'),
    path('products/import/history/<int:id>/delete/', DeleteImportProductView.as_view(), name='delete-import-product-history'),
    path('products/import/history/<int:id>/cancel/', CancelImportProductView.as_view(), name='cancel-import-product'),
    path('products/<int:id>/open-bar-code/', OpenProductBarCodeView.as_view(), name='open-product-bar-code'),
    path('products/<int:id>/save-bar-code/', SaveProductBarCodeView.as_view(), name='save-product-bar-code'),

    path('clients/', ClientsView.as_view(), name='clients'),
    path('clients/<int:id>/delete/confirm/', DeleteClientConfirmView.as_view(), name='delete-client-confirm'),
    path('clients/<int:id>/delete/', DeleteClientView.as_view(), name='delete-client'),
    path('clients/<int:id>/edite/', EditClientView.as_view(), name='edit-client'),
    path('clients/<int:id>/info/', ClientInfoView.as_view(), name='client-info'),
    

    path('sales/history/', SalesView.as_view(), name='sales'),
    path('sales/history/<int:id>/', SaleInfoView.as_view(), name='sale-history-info'),
    path('sales/start/', StartSaleView.as_view(), name='start-sale'),
    path('sales/sale/<int:id>/', SaleView.as_view(), name='sale'),
    path('sales/sale/<int:id>/cancel/', CancelSaleView.as_view(), name='cancel-sale'),
    path('sales/sale/<int:id>/remove-item/', RemoveSaleItem.as_view(), name='remove-sale-item'),

    path('debt-repayment/<int:client_id>/', DebtRepaymentView.as_view(), name='debt-repayment'),
    path('debt-repayment/search-client/', DebtRepaymentSearchClientView.as_view(), name='search-client'),

    path('deb-remind/<int:client_id>/', DebtReminderSmsView.as_view(), name='debt-remind-sms'),
]