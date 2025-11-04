from django.urls import path
from . import views

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('confirmation/<int:order_id>/', views.order_confirmation, name='order_confirmation'),
    path('payment/<int:order_id>/', views.payment, name='payment'),
    path('payment/<int:order_id>/verify/', views.paystack_verify, name='paystack_verify'),
    path('history/', views.order_history, name='order_history'),
]