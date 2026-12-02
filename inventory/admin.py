from django.contrib import admin
from .models import Order, OrderItem, Product, StockMovement, Supplier

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display=("sku","name","category","supplier","quantity","reorder_level","unit_price")
    search_fields=("sku","name"); list_filter=("category","supplier")
@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin): list_display=("name","contact_name","email","phone","is_active"); search_fields=("name","email")
class OrderItemInline(admin.TabularInline): model=OrderItem; extra=0; readonly_fields=("unit_price",)
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin): list_display=("order_number","customer_name","status","created_at"); list_filter=("status","created_at"); search_fields=("order_number","customer_name"); inlines=[OrderItemInline]
@admin.register(StockMovement)
class MovementAdmin(admin.ModelAdmin): list_display=("created_at","product","kind","quantity_change","balance_after","user"); list_filter=("kind","created_at"); search_fields=("product__sku","product__name"); readonly_fields=("created_at",)
