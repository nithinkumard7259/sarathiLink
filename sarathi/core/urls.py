# sarathi/urls.py
from django.contrib import admin
from django.urls import path, include
from core import views

urlpatterns = [
    # Custom admin URLs with different prefix
    path('', views.index, name='home'),
    path('dashboard/admin-login/', views.admin_login, name='admin_login'),
    path('dashboard/admin-logout/', views.admin_logout, name='admin_logout'),
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/users/', views.manage_users, name='manage_users'),
    path('dashboard/vehicles/', views.manage_vehicles, name='manage_vehicles'),
    path('dashboard/bookings/', views.manage_bookings, name='manage_bookings'),
    path('dashboard/requests/', views.manage_requests, name='manage_requests'),
    path('dashboard/reports/', views.admin_reports, name='admin_reports'),
    path('dashboard/create-admin/', views.create_admin_user, name='create_admin_user'),
    path('dashboard/booking/<int:booking_id>/update/', views.update_booking_status, name='update_booking_status'),
    path('dashboard/user/<int:user_id>/delete/', views.delete_user, name='delete_user'),
    path('dashboard/vehicle/<int:vehicle_id>/toggle/', views.toggle_vehicle_availability, name='toggle_vehicle_availability'),
      
    # Driver URLs
    path('driver-signup/', views.driver_signup, name='driver_signup'),
    path('driver-login/', views.driver_login, name='driver_login'),
    path('driver-logout/', views.driver_logout, name='driver_logout'),
    path('driver-dashboard/', views.driver_dashboard, name='driver_dashboard'),
    path('driver/profile/', views.driver_profile, name='driver_profile'),
    path('driver/toggle-availability/', views.driver_toggle_availability, name='driver_toggle_availability'),
    path('driver/my-vehicles/', views.driver_my_vehicles, name='driver_my_vehicles'),
    path('driver/request-vehicle/', views.driver_request_vehicle, name='driver_request_vehicle'),
    path('driver/my-trips/', views.driver_my_trips, name='driver_my_trips'),
    path('driver/trip/<int:booking_id>/', views.driver_trip_detail, name='driver_trip_detail'),
    path('driver/trip/<int:booking_id>/update/', views.driver_update_trip_status, name='driver_update_trip_status'),
    path('driver/earnings/', views.driver_earnings, name='driver_earnings'),
    path('driver/my-requests/', views.driver_my_requests, name='driver_my_requests'),
    path('driver/cancel-request/<int:request_id>/', views.driver_cancel_request, name='driver_cancel_request'),
    # Add to urls.py
    path('driver/hire-requests/', views.driver_hire_requests, name='driver_hire_requests'),
    path('driver/respond-hire-request/<int:request_id>/', views.driver_respond_hire_request, name='driver_respond_hire_request'),
    path('driver/check-new-requests/', views.driver_check_new_requests, name='driver_check_new_requests'),
    # Django's default admin
    # path('admin/', admin.site.urls),
    path('owner-signup/', views.owner_signup, name='owner_signup'),
    path('owner-login/', views.owner_login, name='owner_login'),
    path('owner-logout/', views.owner_logout, name='owner_logout'),
    path('owner-dashboard/', views.owner_dashboard, name='owner_dashboard'),
    path('owner/profile/', views.owner_profile, name='owner_profile'),
    path('owner/add-vehicle/', views.owner_add_vehicle, name='owner_add_vehicle'),
    path('owner/edit-vehicle/<int:vehicle_id>/', views.owner_edit_vehicle, name='owner_edit_vehicle'),
    path('owner/delete-vehicle/<int:vehicle_id>/', views.owner_delete_vehicle, name='owner_delete_vehicle'),
    path('owner/toggle-vehicle/<int:vehicle_id>/', views.owner_toggle_vehicle_availability, name='owner_toggle_vehicle_availability'),
    path('owner/my-vehicles/', views.owner_my_vehicles, name='owner_my_vehicles'),
    path('owner/vehicle/<int:vehicle_id>/', views.owner_vehicle_detail, name='owner_vehicle_detail'),
    path('owner/assign-driver/<int:vehicle_id>/', views.owner_assign_driver, name='owner_assign_driver'),
    path('owner/remove-driver/<int:assignment_id>/', views.owner_remove_driver, name='owner_remove_driver'),
    path('owner/search-drivers/', views.owner_search_drivers, name='owner_search_drivers'),
    path('owner/hire-driver/<int:driver_id>/', views.owner_hire_driver, name='owner_hire_driver'),
    path('owner/hire-requests/', views.owner_hire_requests, name='owner_hire_requests'),
    path('owner/update-hire-request/<int:request_id>/', views.owner_update_hire_request, name='owner_update_hire_request'),
    path('owner/bookings/', views.owner_bookings, name='owner_bookings'),
    path('owner/booking/<int:booking_id>/', views.owner_booking_detail, name='owner_booking_detail'),
    path('owner/update-booking/<int:booking_id>/', views.owner_update_booking_status, name='owner_update_booking_status'),
    path('owner/earnings/', views.owner_earnings, name='owner_earnings'),
    # Add to your urls.py
    path('owner/search-drivers-suggest/', views.owner_search_drivers_suggest, name='owner_search_drivers_suggest'),
    # Driver Payment URLs
    path('driver/payment-requests/', views.driver_payment_requests, name='driver_payment_requests'),
    path('driver/create-payment-request/<int:booking_id>/', views.driver_create_payment_request, name='driver_create_payment_request'),
    path('driver/payment-history/', views.driver_payment_history, name='driver_payment_history'),

    # Owner Payment URLs
    path('owner/payment-requests/', views.owner_payment_requests, name='owner_payment_requests'),
    path('owner/process-payment-request/<int:request_id>/', views.owner_process_payment_request, name='owner_process_payment_request'),
    path('owner/payment-history/', views.owner_payment_history, name='owner_payment_history'),
]