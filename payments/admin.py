from django.contrib import admin
from .models import PaymentTransaction


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'member', 'loan', 'amount', 'method', 'status', 'created_at', 'paid_at')
    list_filter = ('status', 'method', 'created_at')
    search_fields = ('member__name', 'member__email', 'loan__book__title', 'receipt_number', 'transaction_reference')
    readonly_fields = ('receipt_number', 'created_at', 'paid_at', 'updated_at')
