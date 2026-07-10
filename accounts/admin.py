"""
Registers User with Django's built-in admin site.

WHAT IS admin.py? Django auto-generates a full CRUD web UI (list, add, edit,
delete pages, with filtering/search) for any model you register here, with
zero HTML written by hand. `@admin.register(User)` + a ModelAdmin subclass is
the standard pattern — the class controls how the admin displays/edits that
particular model. See /admin/ once the server's running, log in with a
superuser account (`manage.py createsuperuser`).
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    # DjangoUserAdmin already knows how to edit username/password/email/
    # is_staff/groups/etc. — its `fieldsets` is the list of (section title,
    # {field options}) tuples that make up that edit form. We're not
    # replacing it, just appending one more section for our two extra fields,
    # so the admin's existing username/password/permissions UI stays intact.
    fieldsets = DjangoUserAdmin.fieldsets + (
        ('Smart Grid Ops role', {'fields': ('role', 'zone')}),
    )
    # Columns shown on the /admin/accounts/user/ list page.
    list_display = ('username', 'role', 'zone', 'is_staff')
