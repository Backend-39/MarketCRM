from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "id",
        "username",
        "first_name",
        "last_name",
        "email",
        "phone_number",
        "branch",
        "is_staff",
        "is_active",
    )

    list_display_links = ("id", "username")

    search_fields = (
        "username",
        "first_name",
        "last_name",
        "email",
        "phone_number",
    )

    list_filter = (
        "branch",
        "is_staff",
        "is_superuser",
        "is_active",
        "groups",
    )

    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "Qo‘shimcha ma’lumotlar",
            {
                "fields": (
                    "phone_number",
                    "branch",
                    "photo",
                )
            },
        ),
    )

    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (
            "Qo‘shimcha ma’lumotlar",
            {
                "fields": (
                    "phone_number",
                    "branch",
                    "photo",
                )
            },
        ),
    )

    ordering = ("username",)
    list_per_page = 25