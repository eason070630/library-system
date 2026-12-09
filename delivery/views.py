"""
Module: Delivery Management
Developer: Tung Chee Hinz
Responsibilities:
- Delivery Details Report
- Delivery Tracking
- Delivery Cancellation
- Admin Delivery Updates
"""
from django.utils import timezone
from django.contrib import messages
from django.db import transaction
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from borrowing.models import Loan
from members.models import Member
from accounts.rights import has_right
from accounts.audit import log_action
from .forms import DeliveryAddressForm, DeliveryRequestForm
from .models import DeliveryAddress, DeliveryRequest, DeliveryPayment

def _member(request):
    return get_object_or_404(Member, user=request.user)


@login_required
def address_list(request):
    member = _member(request)
    addresses = DeliveryAddress.objects.filter(member=member)
    return render(request, 'delivery/address_list.html', {'addresses': addresses})


@login_required
def address_add(request):
    member = _member(request)
    form = DeliveryAddressForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        address = form.save(commit=False)
        address.member = member
        if address.is_default:
            DeliveryAddress.objects.filter(member=member).update(is_default=False)
        address.save()
        messages.success(request, 'Delivery address added.')
        return redirect('delivery:addresses')
    return render(request, 'delivery/address_form.html', {'form': form, 'title': 'Add Delivery Address'})


@login_required
def address_edit(request, pk):
    member = _member(request)
    address = get_object_or_404(DeliveryAddress, pk=pk, member=member)
    form = DeliveryAddressForm(request.POST or None, instance=address)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        if obj.is_default:
            DeliveryAddress.objects.filter(member=member).exclude(pk=obj.pk).update(is_default=False)
        obj.save()
        messages.success(request, 'Delivery address updated.')
        return redirect('delivery:addresses')
    return render(request, 'delivery/address_form.html', {'form': form, 'title': 'Edit Delivery Address'})


@require_POST
@login_required
def address_delete(request, pk):
    member = _member(request)
    address = get_object_or_404(DeliveryAddress, pk=pk, member=member)
    if address.delivery_requests.exists():
        messages.error(request, 'This address is linked to a delivery record and cannot be deleted.')
    else:
        address.delete()
        messages.success(request, 'Delivery address deleted.')
    return redirect('delivery:addresses')



@login_required
def request_delivery(request):
    member = _member(request)
    form = DeliveryRequestForm(request.POST or None, member=member)

    if request.method == 'POST' and form.is_valid():
        loan = form.cleaned_data['loan']
        address = form.cleaned_data['address']
        payment_method = form.cleaned_data['payment_method']
        transaction_reference = form.cleaned_data['transaction_reference'].strip()

        if DeliveryRequest.objects.filter(loan=loan).exclude(
            status=DeliveryRequest.CANCELLED
        ).exists():
            form.add_error(
                'loan',
                'An active delivery request already exists for this borrowed book.'
            )
        else:
            full_address = (
                f'{address.address_line}, {address.postcode} '
                f'{address.city}, {address.state}'
            )

            with transaction.atomic():
                delivery = DeliveryRequest.objects.create(
                    loan=loan,
                    member=member,
                    address=address,
                    recipient_name=address.recipient_name,
                    phone=address.phone,
                    full_address=full_address,
                    delivery_note=address.delivery_note
                )

                # Online Transfer is automatically marked as Paid.
# Cash payment still requires admin verification.
                if payment_method == DeliveryPayment.ONLINE_TRANSFER:
                    payment_status = DeliveryPayment.PAID
                    payment_date = timezone.now()
                else:
                    payment_status = DeliveryPayment.PENDING
                    payment_date = None

                DeliveryPayment.objects.create(
                    delivery=delivery,
                    amount=5.00,
                    payment_method=payment_method,
                    transaction_reference=transaction_reference,
                    payment_status=payment_status,
                    payment_date=payment_date
                )

            log_action(
                'delivery_requested',
                str(delivery.pk),
                f'{member.name}; {loan.book.title}; {delivery.tracking_number}',
                request=request
            )

            messages.success(
                request,
                f'Delivery request submitted. Tracking number: {delivery.tracking_number}. '
                f'Delivery Fee: RM5.00. Payment status: {payment_status.title()}.'
            )
            return redirect('delivery:tracking')

    return render(request, 'delivery/request.html', {'form': form})



@login_required
def tracking(request):
    member = _member(request)
    deliveries = DeliveryRequest.objects.filter(member=member).select_related('loan__book', 'address')
    return render(request, 'delivery/tracking.html', {'deliveries': deliveries})


@require_POST
@login_required
def cancel_delivery(request, pk):
    member = _member(request)
    delivery = get_object_or_404(DeliveryRequest, pk=pk, member=member)
    if delivery.status != DeliveryRequest.PENDING:
        messages.error(request, 'Only pending delivery requests can be cancelled.')
    else:
        delivery.status = DeliveryRequest.CANCELLED
        delivery.save(update_fields=['status', 'updated_at'])
        log_action('delivery_cancelled', str(delivery.pk), delivery.tracking_number, request=request)
        messages.warning(request, 'Delivery request cancelled.')
    return redirect('delivery:tracking')


@login_required
def admin_list(request):
    if not has_right(request.user, 'delivery.manage'):
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden('You do not have permission to manage deliveries.')
    status = request.GET.get('status', '')
    deliveries = DeliveryRequest.objects.select_related('member', 'loan__book', 'address', 'updated_by')
    if status in dict(DeliveryRequest.STATUS_CHOICES):
        deliveries = deliveries.filter(status=status)
    return render(request, 'delivery/admin_list.html', {'deliveries': deliveries, 'status': status,
                   'statuses': DeliveryRequest.STATUS_CHOICES})


@require_POST
@login_required
def admin_update(request, pk):
    if not has_right(request.user, 'delivery.manage'):
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden('You do not have permission to manage deliveries.')
    delivery = get_object_or_404(DeliveryRequest, pk=pk)
    new_status = request.POST.get('status')
    if new_status in dict(DeliveryRequest.STATUS_CHOICES) and delivery.status != DeliveryRequest.CANCELLED:
        delivery.status = new_status
        delivery.admin_note = request.POST.get('admin_note', '').strip()[:255]
        delivery.updated_by = request.user
        delivery.save()
        log_action('delivery_status_updated', str(delivery.pk), f'{delivery.tracking_number}: {new_status}', request=request)
        messages.success(request, 'Delivery status updated.')
    else:
        messages.error(request, 'Invalid delivery status update.')
    return redirect('delivery:admin_list')


@require_POST
@login_required
def admin_payment_update(request, pk):
    if not has_right(request.user, 'delivery.manage'):
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden(
            'You do not have permission to manage deliveries.'
        )

    payment = get_object_or_404(
        DeliveryPayment.objects.select_related('delivery'),
        delivery_id=pk
    )

    new_status = request.POST.get('payment_status')

    if payment.payment_status != DeliveryPayment.PENDING:
        messages.error(request, 'This payment has already been processed.')

    elif new_status not in [DeliveryPayment.PAID, DeliveryPayment.FAILED]:
        messages.error(request, 'Invalid payment status.')

    elif (
        payment.delivery.status == DeliveryRequest.CANCELLED
        and new_status == DeliveryPayment.PAID
    ):
        messages.error(
            request,
            'Payment cannot be marked as Paid because this delivery was cancelled.'
        )

    else:
        payment.payment_status = new_status

        if new_status == DeliveryPayment.PAID:
            payment.payment_date = timezone.now()
            payment.received_by = request.user

        payment.save()

        messages.success(
            request,
            f'Payment for Delivery #{pk} updated to {new_status.title()}.'
        )

    return redirect('delivery:admin_list')
