def inventory_permissions(request):
    user = request.user
    can_manage_inventory = user.is_authenticated and (
        user.is_superuser or user.groups.filter(name__in={"Inventory Manager", "Inventory Staff"}).exists()
    )
    return {"can_manage_inventory": can_manage_inventory}
