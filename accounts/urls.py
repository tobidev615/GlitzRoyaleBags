from django.urls import path, include, re_path
from . import views
from django.contrib.auth.views import LoginView

urlpatterns = [
    re_path(r'^$', views.account_home, name='account_home'),
    path('signup/', views.signup, name='signup'),
    path('profile/', views.profile, name='profile'),
    path('', include('django.contrib.auth.urls')),  # login, logout, password_* routes
]