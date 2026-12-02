import csv
from datetime import timedelta
from decimal import Decimal
from functools import wraps
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.db import transaction
from django.db.models import F, Sum, Count
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import OrderForm, ProductForm, ReceiveStockForm, SignUpForm, SupplierForm
from .models import Order, OrderItem, Product, StockMovement, Supplier

MANAGERS = {"Inventory Manager"}
INVENTORY = {"Inventory Manager", "Inventory Staff"}
SALES = {"Inventory Manager", "Sales Staff"}

def can_see_all_orders(user):
    return user.is_superuser or user.groups.filter(name__in=MANAGERS | INVENTORY).exists()

def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        sales_group, _ = Group.objects.get_or_create(name="Sales Staff")
        user.groups.add(sales_group)
        login(request, user)
        messages.success(request, "Your account is ready. You can browse products and place orders.")
        return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})

def role_required(roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(request, *args, **kwargs):
            if request.user.is_superuser or request.user.groups.filter(name__in=roles).exists():
                return view(request, *args, **kwargs)
            messages.error(request, "Your account does not have access to that action.")
            return redirect("dashboard")
        return wrapped
    return decorator

@login_required
def dashboard(request):
    products=Product.objects.all()
    recent_orders = Order.objects.select_related("created_by")
    recent_movements = StockMovement.objects.select_related("product","user")
    if not can_see_all_orders(request.user):
        recent_orders = recent_orders.filter(created_by=request.user)
        recent_movements = recent_movements.filter(user=request.user)
    context={"product_count":products.count(),"low_stock":products.filter(quantity__lte=F("reorder_level")),
      "low_count":products.filter(quantity__lte=F("reorder_level")).count(),"supplier_count":Supplier.objects.filter(is_active=True).count(),
      "pending_count":Order.objects.filter(status=Order.Status.PENDING).count(),"recent_orders":recent_orders[:6],
      "recent_movements":recent_movements[:7],
      "can_manage_inventory":request.user.is_superuser or request.user.groups.filter(name__in=INVENTORY).exists()}
    return render(request,"inventory/dashboard.html",context)

@login_required
def product_list(request):
    qs=Product.objects.select_related("supplier")
    query=request.GET.get("q","").strip()
    if query: qs=qs.filter(sku__icontains=query) | qs.filter(name__icontains=query) | qs.filter(category__icontains=query)
    if request.GET.get("low"): qs=qs.filter(quantity__lte=F("reorder_level"))
    return render(request,"inventory/product_list.html",{"products":qs,"query":query,
        "can_manage_inventory":request.user.is_superuser or request.user.groups.filter(name__in=INVENTORY).exists()})

@role_required(INVENTORY)
def product_create(request):
    form=ProductForm(request.POST or None)
    if request.method=="POST" and form.is_valid(): form.save(); messages.success(request,"Product added."); return redirect("product_list")
    return render(request,"inventory/form.html",{"form":form,"title":"Add product","cancel_url":"product_list"})

@role_required(INVENTORY)
def product_update(request,pk):
    product=get_object_or_404(Product,pk=pk); form=ProductForm(request.POST or None,instance=product)
    if request.method=="POST" and form.is_valid(): form.save(); messages.success(request,"Product updated."); return redirect("product_list")
    return render(request,"inventory/form.html",{"form":form,"title":f"Edit {product.name}","cancel_url":"product_list"})

@role_required(INVENTORY)
def receive_stock(request,pk):
    product=get_object_or_404(Product,pk=pk); form=ReceiveStockForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        with transaction.atomic():
            locked=Product.objects.select_for_update().get(pk=product.pk); qty=form.cleaned_data["quantity"]; locked.quantity=F("quantity")+qty; locked.save(update_fields=["quantity","updated_at"]); locked.refresh_from_db()
            StockMovement.objects.create(product=locked,user=request.user,kind=StockMovement.Kind.RECEIPT,quantity_change=qty,balance_after=locked.quantity,note=form.cleaned_data["note"])
        messages.success(request,f"Received {qty} units of {product.sku}."); return redirect("product_list")
    return render(request,"inventory/form.html",{"form":form,"title":f"Receive stock: {product.name}","cancel_url":"product_list"})

@role_required(INVENTORY)
def supplier_list(request):
    return render(request,"inventory/supplier_list.html",{"suppliers":Supplier.objects.all(),
        "can_manage_inventory":request.user.is_superuser or request.user.groups.filter(name__in=INVENTORY).exists()})

@role_required(INVENTORY)
def supplier_create(request):
    form=SupplierForm(request.POST or None)
    if request.method=="POST" and form.is_valid(): form.save(); messages.success(request,"Supplier added."); return redirect("supplier_list")
    return render(request,"inventory/form.html",{"form":form,"title":"Add supplier","cancel_url":"supplier_list"})

@login_required
def order_list(request):
    orders = Order.objects.all()
    if not can_see_all_orders(request.user):
        orders = orders.filter(created_by=request.user)
    return render(request,"inventory/order_list.html",{"orders":orders})

@role_required(SALES)
def order_create(request):
    form=OrderForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        parsed=[]; errors=[]
        for line_no,line in enumerate(form.cleaned_data["lines"].splitlines(),1):
            if not line.strip(): continue
            bits=[b.strip() for b in line.split(",")]
            if len(bits)!=2: errors.append(f"Line {line_no}: use SKU, quantity."); continue
            try: qty=int(bits[1])
            except ValueError: errors.append(f"Line {line_no}: quantity must be a whole number."); continue
            if qty<1: errors.append(f"Line {line_no}: quantity must be at least 1."); continue
            product=Product.objects.filter(sku__iexact=bits[0]).first()
            if not product: errors.append(f"Line {line_no}: SKU {bits[0]} was not found."); continue
            parsed.append((product,qty))
        if not parsed: errors.append("Add at least one valid item.")
        if errors:
            for error in errors: form.add_error("lines",error)
        else:
            try:
                with transaction.atomic():
                    order=form.save(commit=False); order.created_by=request.user; order.save()
                    for product,qty in parsed:
                        locked=Product.objects.select_for_update().get(pk=product.pk)
                        if locked.quantity<qty: raise ValueError(f"Not enough stock for {locked.sku} (available: {locked.quantity}).")
                        locked.quantity=F("quantity")-qty; locked.save(update_fields=["quantity","updated_at"]); locked.refresh_from_db()
                        OrderItem.objects.create(order=order,product=locked,quantity=qty,unit_price=locked.unit_price)
                        StockMovement.objects.create(product=locked,user=request.user,kind=StockMovement.Kind.SALE,quantity_change=-qty,balance_after=locked.quantity,note=order.order_number)
                messages.success(request,f"Order {order.order_number} created and stock deducted."); return redirect("order_detail",pk=order.pk)
            except ValueError as exc: form.add_error("lines",str(exc))
    return render(request,"inventory/form.html",{"form":form,"title":"Create order","cancel_url":"order_list"})

@login_required
def order_detail(request,pk):
    can_cancel=request.user.is_superuser or request.user.groups.filter(name="Inventory Manager").exists()
    order = get_object_or_404(Order.objects.prefetch_related("items__product"),pk=pk)
    if not can_see_all_orders(request.user) and order.created_by_id != request.user.id:
        raise Http404
    return render(request,"inventory/order_detail.html",{"order":order,"can_cancel":can_cancel})

@role_required(MANAGERS)
def order_cancel(request,pk):
    order=get_object_or_404(Order.objects.prefetch_related("items__product"),pk=pk)
    if request.method=="POST" and order.status==Order.Status.PENDING:
        with transaction.atomic():
            order=Order.objects.select_for_update().get(pk=pk)
            for item in order.items.select_related("product"):
                p=Product.objects.select_for_update().get(pk=item.product_id); p.quantity=F("quantity")+item.quantity; p.save(update_fields=["quantity","updated_at"]); p.refresh_from_db()
                StockMovement.objects.create(product=p,user=request.user,kind=StockMovement.Kind.RETURN,quantity_change=item.quantity,balance_after=p.quantity,note=f"Cancelled {order.order_number}")
            order.status=Order.Status.CANCELLED; order.save(update_fields=["status"])
        messages.success(request,"Order cancelled and stock restored.")
    return redirect("order_detail",pk=pk)

@role_required(SALES | INVENTORY)
def reports(request):
    since=timezone.now()-timedelta(days=30)
    movements = StockMovement.objects.filter(created_at__gte=since)
    sales = Order.objects.filter(status__in=[Order.Status.PENDING,Order.Status.COMPLETED],created_at__gte=since)
    if not can_see_all_orders(request.user):
        movements = movements.filter(user=request.user)
        sales = sales.filter(created_by=request.user)
    return render(request,"inventory/reports.html",{"low_stock":Product.objects.filter(quantity__lte=F("reorder_level")),"sales":sales.annotate(item_count=Count("items")),"movement_count":movements.count(),"period_start":since.date()})

@login_required
def movement_export(request):
    response=HttpResponse(content_type="text/csv"); response["Content-Disposition"]='attachment; filename="stock-movements.csv"'
    writer=csv.writer(response); writer.writerow(["Date","SKU","Product","Type","Change","Balance","User","Note"])
    movements = StockMovement.objects.select_related("product","user")
    if not can_see_all_orders(request.user):
        movements = movements.filter(user=request.user)
    for m in movements:
        writer.writerow([m.created_at.isoformat(),m.product.sku,m.product.name,m.get_kind_display(),m.quantity_change,m.balance_after,m.user or "",m.note])
    return response

