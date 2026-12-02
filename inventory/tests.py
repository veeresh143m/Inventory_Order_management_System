from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from .models import Product, StockMovement, Supplier, Order
from decimal import Decimal

class InventoryWorkflowTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(username="seller",password="test-password-2026")
        group,_=Group.objects.get_or_create(name="Sales Staff"); self.user.groups.add(group)
        self.supplier=Supplier.objects.create(name="Northwind Supplies")
        self.product=Product.objects.create(sku="MUG-001",name="Ceramic Mug",supplier=self.supplier,unit_price=Decimal("12.50"),quantity=10,reorder_level=2)
    def test_order_deducts_stock_and_creates_audit_movement(self):
        self.client.login(username="seller",password="test-password-2026")
        response=self.client.post(reverse("order_create"),{"customer_name":"Test Buyer","customer_email":"buyer@example.com","lines":"MUG-001, 3"})
        self.assertEqual(response.status_code,302)
        self.product.refresh_from_db(); self.assertEqual(self.product.quantity,7)
        self.assertEqual(Order.objects.count(),1); self.assertEqual(StockMovement.objects.get().quantity_change,-3)
    def test_invalid_order_does_not_change_stock(self):
        self.client.login(username="seller",password="test-password-2026")
        response=self.client.post(reverse("order_create"),{"customer_name":"Test Buyer","customer_email":"","lines":"MUG-001, 99"})
        self.assertEqual(response.status_code,200); self.product.refresh_from_db(); self.assertEqual(self.product.quantity,10); self.assertEqual(Order.objects.count(),0)
    def test_low_stock_dashboard(self):
        self.client.login(username="seller",password="test-password-2026")
        self.product.quantity=2; self.product.save()
        response=self.client.get(reverse("dashboard")); self.assertContains(response,"Ceramic Mug")
