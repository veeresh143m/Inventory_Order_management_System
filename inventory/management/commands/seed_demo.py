from decimal import Decimal
from django.core.management.base import BaseCommand
from inventory.models import Product, StockMovement, Supplier

class Command(BaseCommand):
    help = "Create sample inventory for a new installation; safe to run more than once."

    def handle(self, *args, **options):
        supplier, _ = Supplier.objects.get_or_create(
            name="Demo Office Supply Co.",
            defaults={"contact_name": "Sample Contact", "email": "supplier@example.com", "phone": "555-0100"},
        )
        items = [
            ("BUS-001", "City Bus Ticket", "Transport", "25.00", 120, 20),
            ("EDU-001", "Employee Handbook", "Office", "8.50", 24, 8),
            ("MOU-001", "Wireless Mouse", "Electronics", "24.99", 26, 8),
            ("HUB-001", "USB-C Hub", "Electronics", "39.50", 12, 4),
            ("MON-001", "24-inch Monitor", "Electronics", "159.00", 7, 3),
            ("HDP-001", "USB Headset", "Electronics", "32.00", 4, 6),
            ("STD-001", "Adjustable Laptop Stand", "Office Accessories", "28.75", 15, 5),
            ("CAM-001", "HD Webcam", "Electronics", "49.99", 9, 3),
            ("CBL-001", "HDMI Cable 2m", "Cables", "8.50", 34, 10),
            ("PPR-001", "A4 Paper Ream", "Stationery", "6.25", 2, 8),
            ("LMP-001", "LED Desk Lamp", "Office Accessories", "21.00", 11, 4),
            ("BTL-001", "Stainless Water Bottle", "Kitchen", "14.95", 18, 6),
            ("KB-001", "Mechanical Keyboard", "Electronics", "59.99", 18, 5),
        ]
        created = 0
        for sku, name, category, price, quantity, reorder_level in items:
            product, was_created = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "name": name, "category": category, "description": "Sample item for the Stockroom demo.",
                    "supplier": supplier, "unit_price": Decimal(price), "quantity": quantity,
                    "reorder_level": reorder_level,
                },
            )
            if was_created:
                created += 1
                if quantity:
                    StockMovement.objects.create(
                        product=product, kind=StockMovement.Kind.ADJUSTMENT,
                        quantity_change=quantity, balance_after=quantity, note="Demo opening stock",
                    )
        self.stdout.write(self.style.SUCCESS(f"Sample inventory ready. Added {created} products."))
