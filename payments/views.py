"""
Module: Payment Management
Developer: Tung Chee Hinz
Responsibilities:
- Payment Receipt
- Payment Options
- Payment Cancellation
- Payment History
"""
from delivery.models import DeliveryPayment
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from borrowing.models import Loan
from members.models import Member
from accounts.rights import has_right
from accounts.audit import log_action
from .forms import MemberPaymentForm
from .models import PaymentTransaction


def _member(request):
    return get_object_or_404(Member, user=request.user)


@login_required
def outstanding(request):
    member = _member(request)
    loans = [loan for loan in Loan.objects.filter(member=member, status=Loan.RETURNED).select_related('book').prefetch_related('payments', 'member_payment_transactions') if loan.outstanding_fine > 0]
    pending = PaymentTransaction.objects.filter(member=member, status=PaymentTransaction.PENDING)
    return render(request, 'payments/outstanding.html', {'loans': loans, 'pending': pending})


@login_required
def make_payment(request):
    member = _member(request)
    form = MemberPaymentForm(request.POST or None, member=member)
    if request.method == 'POST' and form.is_valid():
        loan = form.cleaned_data['loan']
        with transaction.atomic():
            loan = Loan.objects.select_for_update().get(pk=loan.pk, member=member)
            amount = loan.outstanding_fine
            if amount <= 0:
                form.add_error('loan', 'There is no outstanding fine for this loan.')
            elif PaymentTransaction.objects.filter(member=member, loan=loan, status=PaymentTransaction.PENDING).exists():
                form.add_error('loan', 'You already have a pending payment for this fine.')
            else:
                payment = form.save(commit=False)
                payment.member = member
                payment.amount = amount
               
# Online payment is automatically completed.
# Cash payment still requires admin verification.
            if payment.method in [
                PaymentTransaction.ONLINE,
                PaymentTransaction.EWALLET,
                PaymentTransaction.CARD
            ]:
                payment.status = PaymentTransaction.PAID
            else:
                payment.status = PaymentTransaction.PENDING

            payment.save()

            log_action(
                'member_payment_created',
                str(payment.pk),
                f'{member.name}; RM {amount}; {payment.get_method_display()}; {payment.status}',
                request=request
            )

            if payment.status == PaymentTransaction.PAID:
                messages.success(request, 'Online payment successful! Your receipt is ready.')
                return redirect('payments:receipt', pk=payment.pk)

            messages.success(
                request,
                'Cash payment request submitted. Please wait for library verification.'
            )
            return redirect('payments:history')

    return render(request, 'payments/make_payment.html', {'form': form})




@login_required
def history(request):
    member = _member(request)

    # Overdue Fine Payments
    fine_payments = PaymentTransaction.objects.filter(
        member=member
    ).select_related(
        'loan__book',
        'verified_by'
    )

    # Delivery Payments
    delivery_payments = DeliveryPayment.objects.filter(
        delivery__member=member
    ).select_related(
        'delivery__loan__book'
    )

    payment_records = []

    for p in fine_payments:
        payment_records.append({
            'type': 'Overdue Fine',
            'reference': p.receipt_number or f'Fine #{p.pk}',
            'book_title': p.loan.book.title,
            'amount': p.amount,
            'method': p.get_method_display(),
            'created_at': p.created_at,
            'status': p.status,
            'status_display': p.get_status_display(),
            'payment_id': p.pk,
            'can_receipt': p.status == PaymentTransaction.PAID,
            'can_cancel': p.status == PaymentTransaction.PENDING,
        })

    for p in delivery_payments:
        payment_records.append({
            'type': 'Delivery',
            'reference': p.delivery.tracking_number or f'Delivery #{p.delivery.pk}',
            'book_title': p.delivery.loan.book.title,
            'amount': p.amount,
            'method': p.get_payment_method_display(),
            'created_at': p.created_at,
            'status': p.payment_status,
            'status_display': p.get_payment_status_display(),
            'payment_id': None,
            'can_receipt': False,
            'can_cancel': False,
        })

    payment_records.sort(
        key=lambda p: p['created_at'],
        reverse=True
    )

    return render(
        request,
        'payments/history.html',
        {'payments': payment_records}
    )




@login_required
def receipt(request, pk):
    member = _member(request)
    payment = get_object_or_404(PaymentTransaction, pk=pk, member=member, status=PaymentTransaction.PAID)
    return render(request, 'payments/receipt.html', {'payment': payment})


@require_POST
@login_required
def cancel_payment(request, pk):
    member = _member(request)
    payment = get_object_or_404(PaymentTransaction, pk=pk, member=member)
    if payment.status != PaymentTransaction.PENDING:
        messages.error(request, 'Only pending payments can be cancelled.')
    else:
        payment.status = PaymentTransaction.CANCELLED
        payment.save(update_fields=['status', 'updated_at'])
        log_action('member_payment_cancelled', str(payment.pk), payment.receipt_number, request=request)
        messages.success(request, 'Pending payment cancelled.')
    return redirect('payments:history')


@login_required
def admin_list(request):
    if not has_right(request.user, 'payments.manage'):
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden('You do not have permission to manage payments.')
    status = request.GET.get('status', '')
    payments = PaymentTransaction.objects.select_related('member', 'loan__book', 'verified_by')
    if status in dict(PaymentTransaction.STATUS_CHOICES):
        payments = payments.filter(status=status)
    return render(request, 'payments/admin_list.html', {'payments': payments, 'status': status,
                   'statuses': PaymentTransaction.STATUS_CHOICES})


@require_POST
@login_required
def admin_update_status(request, pk):
    if not has_right(request.user, 'payments.manage'):
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden('You do not have permission to manage payments.')
    payment = get_object_or_404(PaymentTransaction, pk=pk)
    new_status = request.POST.get('status')
    if payment.status == PaymentTransaction.PENDING and new_status in {PaymentTransaction.PAID, PaymentTransaction.FAILED}:
        if new_status == PaymentTransaction.PAID and payment.amount > payment.loan.outstanding_fine:
            messages.error(request, 'This payment exceeds the current outstanding fine. Review the loan payment records first.')
        else:
            payment.status = new_status
            payment.verified_by = request.user
            payment.save()
            log_action('payment_status_updated', str(payment.pk), f'{payment.status}; RM {payment.amount}', request=request)
            messages.success(request, 'Payment status updated.')
    else:
        messages.error(request, 'This payment cannot be updated with the selected status.')
    return redirect('payments:admin_list')
