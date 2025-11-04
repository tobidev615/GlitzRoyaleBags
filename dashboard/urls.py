from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='dashboard_index'),
    path('products/', views.products, name='dashboard_products'),
    path('products/new/', views.product_create, name='dashboard_product_create'),
    path('products/<int:pk>/edit/', views.product_edit, name='dashboard_product_edit'),
    path('products/<int:pk>/delete/', views.product_delete, name='dashboard_product_delete'),
    path('products/<int:pk>/toggle/', views.product_toggle_availability, name='dashboard_product_toggle'),
    path('products/<int:pk>/stock/', views.product_update_stock, name='dashboard_product_update_stock'),
    path('orders/', views.orders, name='dashboard_orders'),
    path('customers/', views.customers, name='dashboard_customers'),
    path('analytics/', views.analytics, name='dashboard_analytics'),
    path('collections/', views.collections, name='dashboard_collections'),
]
