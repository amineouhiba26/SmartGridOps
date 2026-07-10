from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    fieldsets = DjangoUserAdmin.fieldsets + (
        ('Smart Grid Ops role', {'fields': ('role', 'zone')}),
    )
    list_display = ('username', 'role', 'zone', 'is_staff')
