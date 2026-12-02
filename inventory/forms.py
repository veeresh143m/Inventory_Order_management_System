from django import forms
from .models import Order, Product, Supplier

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["sku", "name", "category", "description", "supplier", "unit_price", "reorder_level"]
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}

class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ["name", "contact_name", "email", "phone", "address", "is_active"]
        widgets = {"address": forms.Textarea(attrs={"rows": 2})}

class ReceiveStockForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, label="Quantity to add")
    note = forms.CharField(max_length=240, required=False, label="Reference or note")

class OrderForm(forms.ModelForm):
    lines = forms.CharField(label="Order items", widget=forms.Textarea(attrs={"rows": 5, "placeholder": "One product per line: SKU, quantity\nExample: MUG-001, 3"}), help_text="Enter one SKU and quantity per line, separated by a comma.")
    class Meta:
        model = Order
        fields = ["customer_name", "customer_email"]
