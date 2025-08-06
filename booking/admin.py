from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Practitioner, AvailabilitySlot, Appointment

# Register your models here.

# Optional: Customize the admin display for your custom User model
# class CustomUserAdmin(UserAdmin):
#     list_display = UserAdmin.list_display + ('role',)
#     fieldsets = UserAdmin.fieldsets + (
#         ('Roles', {'fields': ('role',)}),
#     )

# admin.site.register(User, CustomUserAdmin) # If you want to use the custom admin class
admin.site.register(User) # Simpler: Just register the User model directly
admin.site.register(Practitioner)
admin.site.register(AvailabilitySlot)
admin.site.register(Appointment)