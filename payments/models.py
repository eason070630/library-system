from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


class PaymentTransaction(models.Model):
    CASH = 'cash'
    ONLINE = 'online'
    EWALLET = 'ewallet'
    CARD = 'card'
    METHOD_CHOICES = [
        (CASH, 'Cash'),
        (ONLINE, 'Online Banking'),
        (EWALLET, 'E-wallet'),
        (CARD, 'Debit / Credit Card'),
    ]

    PENDING = 'pending'
    PAID = 'paid'
    CANCELLED = 'cancelled'
    FAILED = 'failed'
    STATUS_CHOICES = [
        (PENDING, 'Pending Verification'),
        (PAID, 'Paid'),
        (CANCELLED, 'Cancelled'),
        (FAILED, 'Failed'),
    ]

    loan = models.ForeignKey('borrowing.Loan', on_delete=models.PROTECT, related_name='member_payment_transactions')
    member = models.ForeignKey('members.Member', on_delete=models.PROTECT, related_name='payment_transactions')
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    method = models.CharField(max_length=10, choices=METHOD_CHOICES)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=PENDING)
    receipt_number = models.CharField(max_length=32, unique=True, blank=True, null=True)
    transaction_reference = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    paid_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='verified_member_payments')

    class Meta:
        ordering = ['-created_at', '-pk']

    def __str__(self):
        return f'Payment #{self.pk} - {self.member.name} - RM {self.amount}'

    def save(self, *args, **kwargs):
        if self.status == self.PAID and not self.paid_at:
            self.paid_at = timezone.now()
            if kwargs.get('update_fields') is not None:
                kwargs['update_fields'] = set(kwargs['update_fields']) | {'paid_at'}
        super().save(*args, **kwargs)
        if self.status == self.PAID and not self.receipt_number:
            self.receipt_number = f'RCP-{timezone.localdate():%Y%m%d}-{self.pk:06d}'
            super().save(update_fields=['receipt_number'])
