from django.contrib import admin
from .models import CartItem

@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "quantity", "added_at")
    list_select_related = ("user", "product")
    search_fields = ("user__username", "user__email", "product__name")
