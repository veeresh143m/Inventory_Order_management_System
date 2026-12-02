from django.contrib.auth.models import Group, User
from django.test import TestCase, override_settings
from django.urls import reverse
from .models import Product, StockMovement, Supplier, Order
from decimal import Decimal

@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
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

    def test_public_signup_creates_sales_account_and_signs_user_in(self):
        response = self.client.post(reverse("signup"), {
            "username": "newbuyer",
            "email": "buyer@example.com",
            "password1": "StrongPass_2026!",
            "password2": "StrongPass_2026!",
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(self.client.session.get("_auth_user_id"))
        user = User.objects.get(username="newbuyer")
        self.assertTrue(user.groups.filter(name="Sales Staff").exists())

    def test_sales_users_only_see_their_own_orders(self):
        owner = User.objects.get(username="seller")
        other = User.objects.create_user(username="another", password="test-password-2026")
        group = Group.objects.get(name="Sales Staff")
        other.groups.add(group)
        own_order = Order.objects.create(customer_name="My Customer", created_by=owner)
        other_order = Order.objects.create(customer_name="Private Customer", created_by=other)
        self.client.login(username="seller", password="test-password-2026")
        response = self.client.get(reverse("order_list"))
        self.assertContains(response, own_order.order_number)
        self.assertNotContains(response, other_order.order_number)
        self.assertEqual(self.client.get(reverse("order_detail", args=[other_order.pk])).status_code, 404)

    def test_public_signup_can_browse_products_and_place_orders(self):
        self.client.post(reverse("signup"), {
            "username": "newbuyer",
            "email": "buyer@example.com",
            "password1": "StrongPass_2026!",
            "password2": "StrongPass_2026!",
        })
        self.assertEqual(self.client.get(reverse("product_list")).status_code, 200)
        response = self.client.post(reverse("order_create"), {
            "customer_name": "New Buyer",
            "customer_email": "buyer@example.com",
            "lines": "MUG-001, 1",
        })
        self.assertRedirects(response, reverse("order_detail", args=[Order.objects.latest("created_at").pk]))
