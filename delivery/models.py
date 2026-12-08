from django.conf import settings
from django.db import models
from django.utils import timezone


class DeliveryAddress(models.Model):
    member = models.ForeignKey('members.Member', on_delete=models.CASCADE, related_name='delivery_addresses')
    recipient_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    address_line = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postcode = models.CharField(max_length=10)
    delivery_note = models.CharField(max_length=255, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_default', '-created_at']

    def __str__(self):
        return f'{self.recipient_name} - {self.address_line}, {self.city}'


class DeliveryRequest(models.Model):
    PENDING = 'pending'
    PROCESSING = 'processing'
    OUT_FOR_DELIVERY = 'out_for_delivery'
    DELIVERED = 'delivered'
    CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (PROCESSING, 'Preparing for Delivery'),
        (OUT_FOR_DELIVERY, 'Out for Delivery'),
        (DELIVERED, 'Delivered'),
        (CANCELLED, 'Cancelled'),
    ]

    loan = models.ForeignKey(
        'borrowing.Loan',
        on_delete=models.PROTECT,
        related_name='delivery_requests'
    )
    member = models.ForeignKey('members.Member', on_delete=models.PROTECT, related_name='delivery_requests')
    address = models.ForeignKey(DeliveryAddress, on_delete=models.PROTECT, related_name='delivery_requests')
    recipient_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    full_address = models.TextField()
    delivery_note = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    tracking_number = models.CharField(max_length=32, unique=True, blank=True, null=True)
    admin_note = models.CharField(max_length=255, blank=True)
    requested_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    dispatched_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='updated_delivery_requests')

    class Meta:
        ordering = ['-requested_at', '-pk']

    def __str__(self):
        return f'Delivery #{self.pk} - {self.member.name} - {self.loan.book.title}'

    def save(self, *args, **kwargs):
        extra_fields = set()
        if self.status == self.OUT_FOR_DELIVERY and not self.dispatched_at:
            self.dispatched_at = timezone.now()
            extra_fields.add('dispatched_at')
        if self.status == self.DELIVERED and not self.delivered_at:
            self.delivered_at = timezone.now()
            extra_fields.add('delivered_at')
        if kwargs.get('update_fields') is not None and extra_fields:
            kwargs['update_fields'] = set(kwargs['update_fields']) | extra_fields
        super().save(*args, **kwargs)
        if not self.tracking_number:
            self.tracking_number = f'DLV-{timezone.localdate():%Y%m%d}-{self.pk:06d}'
            super().save(update_fields=['tracking_number'])


class DeliveryPayment(models.Model):
    CASH = 'cash'
    ONLINE_TRANSFER = 'online_transfer'

    PAYMENT_METHOD_CHOICES = [
        (CASH, 'Cash'),
        (ONLINE_TRANSFER, 'Online Transfer'),
    ]

    PENDING = 'pending'
    PAID = 'paid'
    FAILED = 'failed'

    PAYMENT_STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (PAID, 'Paid'),
        (FAILED, 'Failed'),
    ]

    delivery = models.OneToOneField(
        DeliveryRequest,
        on_delete=models.PROTECT,
        related_name='payment'
    )

    amount = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=5.00
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES
    )

    payment_status = models.CharField(
        max_length=10,
        choices=PAYMENT_STATUS_CHOICES,
        default=PENDING
    )

    transaction_reference = models.CharField(
        max_length=100,
        blank=True
    )

    payment_date = models.DateTimeField(
        null=True,
        blank=True
    )

    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='received_delivery_payments'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Payment for Delivery #{self.delivery.pk} - RM{self.amount}'
