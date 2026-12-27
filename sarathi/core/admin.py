# core/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from django.urls import reverse
from .models import (
    Driver, VehicleOwner, Traveler, Vehicle, 
    DriverVehicle, DriverHireRequest, VehicleDriveRequest, 
    Booking, Review
)

# Custom User Admin to show user type
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'get_user_type', 'is_staff', 'is_active')
    list_filter = ('is_staff', 'is_active', 'is_superuser')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    
    def get_user_type(self, obj):
        if hasattr(obj, 'driver_profile'):
            return format_html('<span style="color: blue;">🚗 Driver</span>')
        elif hasattr(obj, 'owner_profile'):
            return format_html('<span style="color: green;">🏢 Vehicle Owner</span>')
        elif hasattr(obj, 'traveler_profile'):
            return format_html('<span style="color: orange;">🧳 Traveler</span>')
        return format_html('<span style="color: gray;">👤 User</span>')
    get_user_type.short_description = 'User Type'

# Unregister default User admin and register custom one
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

# Driver Admin
@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ('get_full_name', 'phone', 'license_number', 'experience_years', 'available', 'get_vehicle_count')
    list_filter = ('available', 'experience_years')
    search_fields = ('user__first_name', 'user__last_name', 'phone', 'license_number')
    list_editable = ('available',)
    readonly_fields = ('get_assigned_vehicles',)
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'phone', 'address')
        }),
        ('License Information', {
            'fields': ('license_number', 'experience_years')
        }),
        ('Status', {
            'fields': ('available', 'get_assigned_vehicles')
        }),
    )
    
    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = 'Driver Name'
    get_full_name.admin_order_field = 'user__first_name'
    
    def get_vehicle_count(self, obj):
        count = DriverVehicle.objects.filter(driver=obj, active=True).count()
        return format_html('<b>{}</b> vehicle(s)</b>', count)
    get_vehicle_count.short_description = 'Assigned Vehicles'
    
    def get_assigned_vehicles(self, obj):
        assignments = DriverVehicle.objects.filter(driver=obj, active=True)
        if assignments:
            vehicles = [f"{a.vehicle.vehicle_number} ({a.vehicle.brand} {a.vehicle.model})" for a in assignments]
            return ", ".join(vehicles)
        return "No vehicles assigned"
    get_assigned_vehicles.short_description = 'Current Vehicles'

# Vehicle Owner Admin
@admin.register(VehicleOwner)
class VehicleOwnerAdmin(admin.ModelAdmin):
    list_display = ('get_full_name', 'phone', 'get_vehicle_count', 'get_active_vehicles')
    search_fields = ('user__first_name', 'user__last_name', 'phone')
    readonly_fields = ('get_vehicles_list',)
    
    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = 'Owner Name'
    
    def get_vehicle_count(self, obj):
        count = obj.vehicles.count()
        return format_html('<b>{}</b> vehicles', count)
    get_vehicle_count.short_description = 'Total Vehicles'
    
    def get_active_vehicles(self, obj):
        active = obj.vehicles.filter(available=True).count()
        return format_html('<span style="color: green;">{} active</span>', active)
    get_active_vehicles.short_description = 'Active Vehicles'
    
    def get_vehicles_list(self, obj):
        vehicles = obj.vehicles.all()
        if vehicles:
            items = []
            for v in vehicles:
                status = '🟢 Available' if v.available else '🔴 Not Available'
                items.append(f"{v.vehicle_number} - {v.brand} {v.model} ({status})")
            return format_html("<br>".join(items))
        return "No vehicles registered"
    get_vehicles_list.short_description = 'Registered Vehicles'

# Traveler Admin
@admin.register(Traveler)
class TravelerAdmin(admin.ModelAdmin):
    list_display = ('get_full_name', 'phone', 'get_booking_count', 'get_total_spent')
    search_fields = ('user__first_name', 'user__last_name', 'phone')
    readonly_fields = ('get_booking_history',)
    
    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = 'Traveler Name'
    
    def get_booking_count(self, obj):
        count = Booking.objects.filter(traveler=obj).count()
        return format_html('<b>{}</b> bookings', count)
    get_booking_count.short_description = 'Total Bookings'
    
    def get_total_spent(self, obj):
        total = Booking.objects.filter(traveler=obj, status='COMPLETED').aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0
        return format_html('${:.2f}', total)
    get_total_spent.short_description = 'Total Spent'
    
    def get_booking_history(self, obj):
        bookings = Booking.objects.filter(traveler=obj).order_by('-booked_at')[:10]
        if bookings:
            items = []
            for b in bookings:
                items.append(
                    f"#{b.id} - {b.pickup_location} → {b.drop_location} "
                    f"({b.journey_date}) - ${b.total_amount} - {b.status}"
                )
            return format_html("<br>".join(items))
        return "No bookings yet"
    get_booking_history.short_description = 'Recent Bookings'

# Vehicle Admin
@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('vehicle_number', 'brand', 'model', 'vehicle_type', 'seating_capacity', 
                   'available', 'owner_name', 'get_current_driver')
    list_filter = ('vehicle_type', 'available', 'brand')
    search_fields = ('vehicle_number', 'registration_number', 'brand', 'model')
    list_editable = ('available',)
    readonly_fields = ('get_booking_history', 'get_assignment_history')
    
    def owner_name(self, obj):
        return obj.owner.user.get_full_name()
    owner_name.short_description = 'Owner'
    owner_name.admin_order_field = 'owner__user__first_name'
    
    def get_current_driver(self, obj):
        assignment = DriverVehicle.objects.filter(vehicle=obj, active=True).first()
        if assignment:
            return assignment.driver.user.get_full_name()
        return format_html('<span style="color: red;">No driver assigned</span>')
    get_current_driver.short_description = 'Current Driver'
    
    def get_booking_history(self, obj):
        bookings = Booking.objects.filter(vehicle=obj).order_by('-booked_at')[:10]
        if bookings:
            items = []
            for b in bookings:
                items.append(
                    f"#{b.id} - {b.traveler.user.get_full_name()} - "
                    f"{b.journey_date} - {b.status}"
                )
            return format_html("<br>".join(items))
        return "No bookings"
    get_booking_history.short_description = 'Recent Bookings'
    
    def get_assignment_history(self, obj):
        assignments = DriverVehicle.objects.filter(vehicle=obj).order_by('-assigned_date')
        if assignments:
            items = []
            for a in assignments:
                status = 'Active' if a.active else 'Inactive'
                items.append(f"{a.driver.user.get_full_name()} - Assigned: {a.assigned_date} ({status})")
            return format_html("<br>".join(items))
        return "No assignments"
    get_assignment_history.short_description = 'Driver Assignment History'

# DriverVehicle Admin
@admin.register(DriverVehicle)
class DriverVehicleAdmin(admin.ModelAdmin):
    list_display = ('driver_name', 'vehicle_info', 'assigned_date', 'active')
    list_filter = ('active', 'assigned_date')
    search_fields = ('driver__user__first_name', 'driver__user__last_name', 'vehicle__vehicle_number')
    list_editable = ('active',)
    
    def driver_name(self, obj):
        return obj.driver.user.get_full_name()
    driver_name.short_description = 'Driver'
    
    def vehicle_info(self, obj):
        return f"{obj.vehicle.vehicle_number} - {obj.vehicle.brand} {obj.vehicle.model}"
    vehicle_info.short_description = 'Vehicle'

# DriverHireRequest Admin
@admin.register(DriverHireRequest)
class DriverHireRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'owner_name', 'driver_name', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('owner__user__first_name', 'driver__user__first_name', 'message')
    list_editable = ('status',)
    actions = ['approve_requests', 'reject_requests']
    
    def owner_name(self, obj):
        return obj.owner.user.get_full_name()
    owner_name.short_description = 'Vehicle Owner'
    
    def driver_name(self, obj):
        return obj.driver.user.get_full_name()
    driver_name.short_description = 'Driver'
    
    def approve_requests(self, request, queryset):
        updated = queryset.update(status='APPROVED')
        self.message_user(request, f'{updated} request(s) approved.')
    approve_requests.short_description = 'Approve selected requests'
    
    def reject_requests(self, request, queryset):
        updated = queryset.update(status='REJECTED')
        self.message_user(request, f'{updated} request(s) rejected.')
    reject_requests.short_description = 'Reject selected requests'

# VehicleDriveRequest Admin
@admin.register(VehicleDriveRequest)
class VehicleDriveRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'driver_name', 'vehicle_info', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('driver__user__first_name', 'vehicle__vehicle_number', 'message')
    list_editable = ('status',)
    actions = ['approve_requests', 'reject_requests']
    
    def driver_name(self, obj):
        return obj.driver.user.get_full_name()
    driver_name.short_description = 'Driver'
    
    def vehicle_info(self, obj):
        return f"{obj.vehicle.vehicle_number} - {obj.vehicle.brand} {obj.vehicle.model}"
    vehicle_info.short_description = 'Vehicle'
    
    def approve_requests(self, request, queryset):
        updated = queryset.update(status='APPROVED')
        self.message_user(request, f'{updated} request(s) approved.')
    approve_requests.short_description = 'Approve selected requests'
    
    def reject_requests(self, request, queryset):
        updated = queryset.update(status='REJECTED')
        self.message_user(request, f'{updated} request(s) rejected.')
    reject_requests.short_description = 'Reject selected requests'

# Booking Admin
@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'traveler_name', 'vehicle_info', 'driver_name', 'journey_date', 
                   'passengers', 'total_amount', 'status', 'booked_at')
    list_filter = ('status', 'journey_date', 'booked_at')
    search_fields = ('traveler__user__first_name', 'vehicle__vehicle_number', 
                    'pickup_location', 'drop_location')
    list_editable = ('status',)
    readonly_fields = ('booked_at',)
    actions = ['confirm_bookings', 'complete_bookings', 'cancel_bookings']
    
    def traveler_name(self, obj):
        return obj.traveler.user.get_full_name()
    traveler_name.short_description = 'Traveler'
    
    def vehicle_info(self, obj):
        return f"{obj.vehicle.vehicle_number} ({obj.vehicle.brand} {obj.vehicle.model})"
    vehicle_info.short_description = 'Vehicle'
    
    def driver_name(self, obj):
        return obj.driver.user.get_full_name()
    driver_name.short_description = 'Driver'
    
    def confirm_bookings(self, request, queryset):
        updated = queryset.update(status='CONFIRMED')
        self.message_user(request, f'{updated} booking(s) confirmed.')
    confirm_bookings.short_description = 'Confirm selected bookings'
    
    def complete_bookings(self, request, queryset):
        updated = queryset.update(status='COMPLETED')
        self.message_user(request, f'{updated} booking(s) marked as completed.')
    complete_bookings.short_description = 'Complete selected bookings'
    
    def cancel_bookings(self, request, queryset):
        updated = queryset.update(status='CANCELLED')
        self.message_user(request, f'{updated} booking(s) cancelled.')
    cancel_bookings.short_description = 'Cancel selected bookings'

# Review Admin
@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('id', 'traveler_name', 'driver_name', 'vehicle_info', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('traveler__user__first_name', 'driver__user__first_name', 
                    'vehicle__vehicle_number', 'comment')
    readonly_fields = ('created_at',)
    
    def traveler_name(self, obj):
        return obj.traveler.user.get_full_name()
    traveler_name.short_description = 'Traveler'
    
    def driver_name(self, obj):
        return obj.driver.user.get_full_name() if obj.driver else 'N/A'
    driver_name.short_description = 'Driver'
    
    def vehicle_info(self, obj):
        return f"{obj.vehicle.vehicle_number}" if obj.vehicle else 'N/A'
    vehicle_info.short_description = 'Vehicle'

# Dashboard Stats for Admin Index
class CustomAdminSite(admin.AdminSite):
    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        
        # Add statistics to admin dashboard
        extra_context['total_drivers'] = Driver.objects.count()
        extra_context['total_owners'] = VehicleOwner.objects.count()
        extra_context['total_travelers'] = Traveler.objects.count()
        extra_context['total_vehicles'] = Vehicle.objects.count()
        extra_context['active_bookings'] = Booking.objects.filter(status='CONFIRMED').count()
        extra_context['pending_requests'] = DriverHireRequest.objects.filter(status='PENDING').count() + \
                                           VehicleDriveRequest.objects.filter(status='PENDING').count()
        extra_context['total_revenue'] = Booking.objects.filter(status='COMPLETED').aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0
        
        return super().index(request, extra_context)

# Uncomment to use custom admin site
# admin_site = CustomAdminSite(name='myadmin')
# admin_site.register(User, CustomUserAdmin)
# ... register all models with admin_site instead of admin