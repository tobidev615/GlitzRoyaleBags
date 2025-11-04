from django import forms

class OrderForm(forms.Form):
    full_name = forms.CharField(max_length=200)
    email = forms.EmailField()
    address1 = forms.CharField(max_length=255, label="Address line 1")
    address2 = forms.CharField(max_length=255, required=False, label="Address line 2")
    city = forms.CharField(max_length=100)
    state = forms.CharField(max_length=100, required=False)
    postal_code = forms.CharField(max_length=20)
    country = forms.CharField(max_length=100)
