# booking/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/patient/', views.patient_register, name='patient_register'),
    path('register/practitioner/', views.practitioner_register, name='practitioner_register'),
    path('login/', views.user_login, name='user_login'),
    path('logout/', views.user_logout, name='user_logout'),
    
    # Patient-specific URLs
    path('patient/dashboard/', views.patient_dashboard, name='patient_dashboard'),
    path('slot/<int:slot_id>/book/', views.book_slot, name='book_slot'),
    path('slot/<int:slot_id>/cancel/', views.cancel_booking, name='cancel_booking'),
    
    # Practitioner-specific URLs
    path('practitioner/dashboard/', views.practitioner_dashboard, name='practitioner_dashboard'),
    path('slot/<int:slot_id>/edit/', views.edit_slot, name='edit_slot'),
    path('slot/<int:slot_id>/delete/', views.delete_slot, name='delete_slot'),
]