from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Order
class CheckoutForm(forms.Form):
    request_id=forms.UUIDField()
    name=forms.CharField(max_length=160)
    phone=forms.CharField(max_length=50,min_length=5)
    email=forms.EmailField(required=False)
    recipient=forms.CharField(required=False,max_length=160)
    fulfillment=forms.ChoiceField(choices=Order.Fulfillment.choices)
    address=forms.CharField(required=False,max_length=350)
    note=forms.CharField(required=False,max_length=800)
    payment=forms.ChoiceField(choices=Order.Payment.choices)
    def clean(self):
        data=super().clean()
        if data.get("fulfillment")==Order.Fulfillment.DELIVERY and not data.get("address"):
            self.add_error("address","Address is required for delivery.")
        if data.get("payment")==Order.Payment.CARD and not data.get("email"):
            self.add_error("email","Email is required for a card payment request.")
        return data
class SignupForm(UserCreationForm):
    email=forms.EmailField(required=True)
    class Meta:
        model=User
        fields=("username","email","password1","password2")
