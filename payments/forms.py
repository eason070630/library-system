from django import forms
from library_system.formstyle import BootstrapFormMixin
from .models import PaymentTransaction
from borrowing.models import Loan


class MemberPaymentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = PaymentTransaction
        fields = ['loan', 'method', 'transaction_reference']
        widgets = {'transaction_reference': forms.TextInput(attrs={'placeholder': 'Optional transaction reference'})}

    def __init__(self, *args, member=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.member = member
        self.fields['loan'].queryset = (
            Loan.objects.filter(member=member, status=Loan.RETURNED, fine_amount__gt=0)
            .select_related('book')
        )
        self.fields['loan'].label_from_instance = lambda loan: (
            f'{loan.book.title} — outstanding RM {loan.outstanding_fine:.2f}'
        )

    def clean_loan(self):
        loan = self.cleaned_data['loan']
        if loan.outstanding_fine <= 0:
            raise forms.ValidationError('This loan has no outstanding fine.')
        return loan
