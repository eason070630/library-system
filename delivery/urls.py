
from django.urls import path
from . import views

app_name = 'delivery'

urlpatterns = [
    path('', views.tracking, name='tracking'),
    path('request/', views.request_delivery, name='request'),
    path('addresses/', views.address_list, name='addresses'),
    path('addresses/add/', views.address_add, name='address_add'),
    path('addresses/<int:pk>/edit/', views.address_edit, name='address_edit'),
    path('addresses/<int:pk>/delete/', views.address_delete, name='address_delete'),
    path('<int:pk>/cancel/', views.cancel_delivery, name='cancel'),

    path('manage/', views.admin_list, name='admin_list'),
    path('manage/<int:pk>/update/', views.admin_update, name='admin_update'),

    # Admin Payment Management
    path(
        'manage/<int:pk>/payment/',
        views.admin_payment_update,
        name='admin_payment_update'
    ),
]
