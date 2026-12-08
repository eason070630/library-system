
from django import forms
from library_system.formstyle import BootstrapFormMixin
from .models import DeliveryAddress, DeliveryRequest, DeliveryPayment
from borrowing.models import Loan


class DeliveryAddressForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = DeliveryAddress
        fields = [
            'recipient_name',
            'phone',
            'address_line',
            'city',
            'state',
            'postcode',
            'delivery_note',
            'is_default'
        ]
        widgets = {
            'delivery_note': forms.Textarea(attrs={'rows': 2})
        }


class DeliveryRequestForm(BootstrapFormMixin, forms.Form):

    loan = forms.ModelChoiceField(
        queryset=Loan.objects.none(),
        empty_label='-- Select a borrowed book --'
    )

    address = forms.ModelChoiceField(
        queryset=DeliveryAddress.objects.none(),
        empty_label='-- Select delivery address --'
    )

    payment_method = forms.ChoiceField(
        choices=DeliveryPayment.PAYMENT_METHOD_CHOICES,
        widget=forms.RadioSelect,
        label='Payment Method'
    )

    transaction_reference = forms.CharField(
        required=False,
        max_length=100,
        label='Transaction Reference',
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter your transfer reference (if applicable)'
        })
    )

    def __init__(self, *args, member=None, **kwargs):
        super().__init__(*args, **kwargs)

        active_delivery_loan_ids = DeliveryRequest.objects.exclude(
            status=DeliveryRequest.CANCELLED
        ).values_list('loan_id', flat=True)

        self.fields['loan'].queryset = (
            Loan.objects.filter(
                member=member,
                status=Loan.ACTIVE
            )
            .exclude(pk__in=active_delivery_loan_ids)
            .select_related('book')
        )

        self.fields['loan'].label_from_instance = (
            lambda loan: f'{loan.book.title} (Due {loan.due_date:%d %b %Y})'
        )

        self.fields['address'].queryset = DeliveryAddress.objects.filter(
            member=member
        )

    def clean(self):
        cleaned_data = super().clean()

        payment_method = cleaned_data.get('payment_method')
        transaction_reference = cleaned_data.get('transaction_reference', '').strip()

        if payment_method == DeliveryPayment.ONLINE_TRANSFER and not transaction_reference:
            self.add_error(
                'transaction_reference',
                'Please enter your online transfer reference.'
            )

        return cleaned_data
