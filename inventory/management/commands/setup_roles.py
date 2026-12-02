from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group

class Command(BaseCommand):
    help = "Create the inventory app's default access groups."
    def handle(self,*args,**options):
        for name in ["Inventory Manager","Inventory Staff","Sales Staff"]:
            Group.objects.get_or_create(name=name)
            self.stdout.write(self.style.SUCCESS(f"Ready: {name}"))
