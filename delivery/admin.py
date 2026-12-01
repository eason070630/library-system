from django.contrib import admin
from .models import DeliveryAddress, DeliveryRequest


@admin.register(DeliveryAddress)
class DeliveryAddressAdmin(admin.ModelAdmin):
    list_display = ('id', 'member', 'recipient_name', 'phone', 'city', 'state', 'is_default')
    search_fields = ('member__name', 'recipient_name', 'phone', 'address_line')


@admin.register(DeliveryRequest)
class DeliveryRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'tracking_number', 'member', 'loan', 'status', 'requested_at', 'updated_at')
    list_filter = ('status', 'requested_at')
    search_fields = ('tracking_number', 'member__name', 'member__email', 'loan__book__title')
    readonly_fields = ('tracking_number', 'requested_at', 'dispatched_at', 'delivered_at')
