from django.urls import path
from . import views

app_name = 'payments'
urlpatterns = [
    path('', views.outstanding, name='outstanding'),
    path('make/', views.make_payment, name='make_payment'),
    path('history/', views.history, name='history'),
    path('receipt/<int:pk>/', views.receipt, name='receipt'),
    path('<int:pk>/cancel/', views.cancel_payment, name='cancel'),
    path('manage/', views.admin_list, name='admin_list'),
    path('manage/<int:pk>/status/', views.admin_update_status, name='admin_update_status'),
]
