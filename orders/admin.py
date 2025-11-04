from django.contrib import admin
from .models import Order, OrderItem

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "name", "price", "quantity")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "full_name", "email", "total", "paid", "created")
    list_filter = ("paid", "created")
    search_fields = ("full_name", "email", "id")
    date_hierarchy = "created"
    inlines = [OrderItemInline]
