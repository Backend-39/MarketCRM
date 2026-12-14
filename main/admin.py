from django.contrib import admin, messages
from django.utils.html import format_html
from django.urls import path, reverse
from django.shortcuts import get_object_or_404, redirect
from .models import (
    Branch,
    Unit,
    Product,
    Client,
    ClientMsg,
    ClientOrder,
    Sale,
    SaleItem,
    PayDebt,
    ImportProduct,
)


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "brand",
        "price",
        "amount",
        "unit",
        "branch",
        "bar_code",
        "updated_at",
    )
    list_display_links = ("id", "name")
    search_fields = ("name", "brand", "bar_code")
    list_filter = ("branch", "unit", "updated_at")
    list_editable = ("price", "amount")
    list_per_page = 25
    readonly_fields = ("updated_at",)
    ordering = ("name",)



@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user_id",
        "name",
        "shop_name",
        "phone_number",
        "debt",
        "created_at",
    )
    list_display_links = ("id", "name")
    search_fields = (
        "name",
        "shop_name",
        "phone_number",
        "user_id",
        "address",
    )
    list_filter = ("created_at",)
    readonly_fields = ("created_at",)
    list_per_page = 25
    ordering = ("-created_at",)


@admin.register(ClientMsg)
class ClientMsgAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "type",
        "branch",
        "short_message",
        "created_at",
    )
    search_fields = ("msg",)
    list_filter = ("type", "branch", "created_at")
    readonly_fields = ("created_at",)
    list_per_page = 25
    ordering = ("-created_at",)

    @admin.display(description="Xabar")
    def short_message(self, obj):
        return obj.msg[:70]

@admin.register(ClientOrder)
class ClientOrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product_name",
        "product_brand",
        "client_number",
        "created_at",
    )

    search_fields = (
        "product_name",
        "product_brand",
        "client_number",
    )

    list_filter = ("created_at",)
    readonly_fields = ("created_at", "send_sms_button")
    list_per_page = 25
    ordering = ("-created_at",)

    def get_urls(self):
        urls = super().get_urls()

        custom_urls = [
            path(
                "<int:order_id>/send-sms/",
                self.admin_site.admin_view(self.send_sms_view),
                name="main_clientorder_send_sms",
            ),
        ]

        return custom_urls + urls

    @admin.display(description="SMS yuborish")
    def send_sms_button(self, obj):
        if not obj or not obj.pk:
            return "-"

        url = reverse(
            "admin:main_clientorder_send_sms",
            args=[obj.pk],
        )

        return format_html(
            '<a class="button" href="{}">'
            'Clientga xabar berish'
            '</a>',
            url,
        )

    def send_sms_view(self, request, order_id):
        order = get_object_or_404(ClientOrder, pk=order_id)

        if request.method == "GET":
            try:
                order.send_sms()
                self.message_user(
                    request,
                    "SMS yuborish funksiyasi bajarildi.",
                    level=messages.SUCCESS,
                )
            except Exception:
                self.message_user(
                    request,
                    "SMS yuborishda xatolik yuz berdi.",
                    level=messages.ERROR,
                )

        return redirect(
            reverse(
                "admin:main_clientorder_change",
                args=[order.pk],
            )
        )


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    autocomplete_fields = ("product",)


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "client",
        "total_price",
        "paid_price",
        "debt_price",
        "status",
        "user",
        "branch",
        "created_at",
    )
    list_display_links = ("id", "client")
    search_fields = (
        "client__name",
        "client__shop_name",
        "client__user_id",
        "user__username",
        "description",
    )
    list_filter = (
        "status",
        "branch",
        "created_at",
    )
    readonly_fields = ("created_at",)
    list_per_page = 25
    ordering = ("-created_at",)
    inlines = (SaleItemInline,)


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "sale",
        "product",
        "amount",
        "get_total_price",
    )
    search_fields = (
        "product__name",
        "product__brand",
        "product__bar_code",
        "sale__client__name",
    )
    list_filter = ("sale__status",)
    list_per_page = 25

    @admin.display(description="Jami narx")
    def get_total_price(self, obj):
        return obj.total_price


@admin.register(PayDebt)
class PayDebtAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "client",
        "amount",
        "description",
        "user",
        "branch",
        "created_at",
    )
    search_fields = (
        "client__name",
        "client__user_id",
        "client__phone_number",
        "user__username",
        "description",
    )
    list_filter = ("branch", "created_at")
    readonly_fields = ("created_at",)
    list_per_page = 25
    ordering = ("-created_at",)


@admin.register(ImportProduct)
class ImportProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product",
        "amount",
        "buy_price",
        "sell_price",
        "branch",
        "user",
        "created_at",
    )
    search_fields = (
        "product__name",
        "product__brand",
        "product__bar_code",
        "user__username",
    )
    list_filter = ("branch", "created_at")
    readonly_fields = ("created_at",)
    list_per_page = 25
    ordering = ("-created_at",)