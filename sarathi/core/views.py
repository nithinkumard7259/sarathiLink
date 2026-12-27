# core/views.py
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import timedelta
from .models import *
from django.http import JsonResponse
from django.core.paginator import Paginator



def index(request):
    return render(request,"core/index.html")
# Helper function to check if user is admin
def is_admin(user):
    """Check if user is admin (staff or superuser)"""
    return user.is_authenticated and (user.is_staff or user.is_superuser)

def admin_login(request):
    """Admin login page"""
    # If already logged in as admin, redirect to dashboard
    if request.user.is_authenticated and is_admin(request.user):
        return redirect('admin_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Authenticate user
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Check if user is admin (staff or superuser)
            if user.is_staff or user.is_superuser:
                login(request, user)
                messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                
                # Redirect to next parameter if present
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                return redirect('admin_dashboard')
            else:
                messages.error(request, 'You do not have admin privileges. Please contact system administrator.')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    
    return render(request, 'core/admin/login.html')

def admin_logout(request):
    """Admin logout"""
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('admin_login')

# Apply admin_required decorator to all admin views
@user_passes_test(is_admin, login_url='admin_login')
def admin_dashboard(request):
    """Admin Dashboard with analytics"""
    # Statistics
    total_users = User.objects.count()
    total_drivers = Driver.objects.count()
    total_owners = VehicleOwner.objects.count()
    total_travelers = Traveler.objects.count()
    total_vehicles = Vehicle.objects.count()
    
    # Booking Stats
    total_bookings = Booking.objects.count()
    pending_bookings = Booking.objects.filter(status='PENDING').count()
    confirmed_bookings = Booking.objects.filter(status='CONFIRMED').count()
    completed_bookings = Booking.objects.filter(status='COMPLETED').count()
    cancelled_bookings = Booking.objects.filter(status='CANCELLED').count()
    
    # Revenue Stats
    total_revenue = Booking.objects.filter(status='COMPLETED').aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    
    # Monthly Revenue (last 6 months)
    monthly_revenue = []
    for i in range(6):
        month_start = timezone.now().replace(day=1) - timedelta(days=30*i)
        month_end = (month_start + timedelta(days=32)).replace(day=1)
        revenue = Booking.objects.filter(
            status='COMPLETED',
            booked_at__gte=month_start,
            booked_at__lt=month_end
        ).aggregate(total=Sum('total_amount'))['total'] or 0
        monthly_revenue.append({
            'month': month_start.strftime('%B %Y'),
            'revenue': float(revenue)
        })
    
    # Vehicle Status
    available_vehicles = Vehicle.objects.filter(available=True).count()
    unavailable_vehicles = total_vehicles - available_vehicles
    
    # Driver Status
    available_drivers = Driver.objects.filter(available=True).count()
    unavailable_drivers = total_drivers - available_drivers
    
    # Recent Activities
    recent_bookings = Booking.objects.order_by('-booked_at')[:10]
    recent_requests = list(DriverHireRequest.objects.order_by('-created_at')[:5]) + \
                     list(VehicleDriveRequest.objects.order_by('-created_at')[:5])
    recent_requests.sort(key=lambda x: x.created_at, reverse=True)
    
    # Get recent users
    recent_users = User.objects.order_by('-date_joined')[:5]
    
    context = {
        'total_users': total_users,
        'total_drivers': total_drivers,
        'total_owners': total_owners,
        'total_travelers': total_travelers,
        'total_vehicles': total_vehicles,
        'total_bookings': total_bookings,
        'pending_bookings': pending_bookings,
        'confirmed_bookings': confirmed_bookings,
        'completed_bookings': completed_bookings,
        'cancelled_bookings': cancelled_bookings,
        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,
        'available_vehicles': available_vehicles,
        'unavailable_vehicles': unavailable_vehicles,
        'available_drivers': available_drivers,
        'unavailable_drivers': unavailable_drivers,
        'recent_bookings': recent_bookings,
        'recent_requests': recent_requests,
        'recent_users': recent_users,
    }
    
    return render(request, 'core/admin/dashboard.html', context)

@user_passes_test(is_admin, login_url='admin_login')
def manage_users(request):
    """Manage all users"""
    users = User.objects.all().select_related('driver_profile', 'owner_profile', 'traveler_profile')
    
    # Filter by user type
    user_type = request.GET.get('type')
    if user_type == 'driver':
        users = users.filter(driver_profile__isnull=False)
    elif user_type == 'owner':
        users = users.filter(owner_profile__isnull=False)
    elif user_type == 'traveler':
        users = users.filter(traveler_profile__isnull=False)
    elif user_type == 'admin':
        users = users.filter(is_staff=True)
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'user_type': user_type,
        'search_query': search_query,
    }
    return render(request, 'core/admin/manage_users.html', context)

@user_passes_test(is_admin, login_url='admin_login')
def manage_vehicles(request):
    """Manage all vehicles"""
    vehicles = Vehicle.objects.all().select_related('owner__user')
    
    # Filter by availability
    availability = request.GET.get('availability')
    if availability == 'available':
        vehicles = vehicles.filter(available=True)
    elif availability == 'unavailable':
        vehicles = vehicles.filter(available=False)
    
    # Filter by type
    vehicle_type = request.GET.get('type')
    if vehicle_type:
        vehicles = vehicles.filter(vehicle_type=vehicle_type)
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        vehicles = vehicles.filter(
            Q(vehicle_number__icontains=search_query) |
            Q(brand__icontains=search_query) |
            Q(model__icontains=search_query) |
            Q(registration_number__icontains=search_query)
        )
    
    paginator = Paginator(vehicles, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'vehicle_types': Vehicle.VEHICLE_TYPES,
        'current_availability': availability,
        'current_type': vehicle_type,
        'search_query': search_query,
    }
    return render(request, 'core/admin/manage_vehicles.html', context)

@user_passes_test(is_admin, login_url='admin_login')
def manage_bookings(request):
    """Manage all bookings"""
    bookings = Booking.objects.all().select_related('traveler__user', 'vehicle', 'driver__user')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        bookings = bookings.filter(status=status)
    
    # Filter by date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        bookings = bookings.filter(journey_date__gte=date_from)
    if date_to:
        bookings = bookings.filter(journey_date__lte=date_to)
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        bookings = bookings.filter(
            Q(traveler__user__first_name__icontains=search_query) |
            Q(traveler__user__last_name__icontains=search_query) |
            Q(vehicle__vehicle_number__icontains=search_query) |
            Q(pickup_location__icontains=search_query) |
            Q(drop_location__icontains=search_query)
        )
    
    paginator = Paginator(bookings, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'status_choices': Booking.STATUS_CHOICES,
        'current_status': status,
        'search_query': search_query,
        'date_from': date_from,
        'date_to': date_to,
    }
    return render(request, 'core/admin/manage_bookings.html', context)

@user_passes_test(is_admin, login_url='admin_login')
def manage_requests(request):
    """Manage hire and drive requests"""
    hire_requests = DriverHireRequest.objects.all().select_related('owner__user', 'driver__user')
    drive_requests = VehicleDriveRequest.objects.all().select_related('driver__user', 'vehicle__owner__user')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        hire_requests = hire_requests.filter(status=status)
        drive_requests = drive_requests.filter(status=status)
    
    paginator_hire = Paginator(hire_requests, 10)
    paginator_drive = Paginator(drive_requests, 10)
    
    page_hire = request.GET.get('page_hire')
    page_drive = request.GET.get('page_drive')
    
    context = {
        'hire_requests': paginator_hire.get_page(page_hire),
        'drive_requests': paginator_drive.get_page(page_drive),
        'status_choices': DriverHireRequest.STATUS_CHOICES,
        'current_status': status,
    }
    return render(request, 'core/admin/manage_requests.html', context)

@user_passes_test(is_admin, login_url='admin_login')
def update_booking_status(request, booking_id):
    """Update booking status"""
    if request.method == 'POST':
        booking = get_object_or_404(Booking, id=booking_id)
        new_status = request.POST.get('status')
        if new_status in dict(Booking.STATUS_CHOICES):
            booking.status = new_status
            booking.save()
            messages.success(request, f'Booking #{booking_id} status updated to {new_status}')
        else:
            messages.error(request, 'Invalid status')
    return redirect('manage_bookings')

@user_passes_test(is_admin, login_url='admin_login')
def delete_user(request, user_id):
    """Delete a user and all related data"""
    if request.method == 'POST':
        user = get_object_or_404(User, id=user_id)
        
        # Prevent deleting superuser if it's the last one
        if user.is_superuser and User.objects.filter(is_superuser=True).count() == 1:
            messages.error(request, 'Cannot delete the last superuser account.')
            return redirect('manage_users')
        
        username = user.username
        user.delete()
        messages.success(request, f'User "{username}" has been deleted successfully.')
    return redirect('manage_users')

@user_passes_test(is_admin, login_url='admin_login')
def toggle_vehicle_availability(request, vehicle_id):
    """Toggle vehicle availability"""
    if request.method == 'POST':
        vehicle = get_object_or_404(Vehicle, id=vehicle_id)
        vehicle.available = not vehicle.available
        vehicle.save()
        status = "available" if vehicle.available else "unavailable"
        messages.success(request, f'Vehicle {vehicle.vehicle_number} is now {status}.')
    return redirect('manage_vehicles')

@user_passes_test(is_admin, login_url='admin_login')
def admin_reports(request):
    """Generate admin reports"""
    from django.db.models.functions import TruncMonth
    
    # Report type
    report_type = request.GET.get('type', 'bookings')
    
    # Bookings by month
    bookings_by_month = Booking.objects.annotate(
        month=TruncMonth('booked_at')
    ).values('month').annotate(
        total=Count('id'),
        revenue=Sum('total_amount')
    ).order_by('-month')
    
    # Most popular vehicles
    popular_vehicles = Vehicle.objects.annotate(
        booking_count=Count('booking')
    ).order_by('-booking_count')[:10]
    
    # Top travelers
    top_travelers = Traveler.objects.annotate(
        booking_count=Count('booking'),
        total_spent=Sum('booking__total_amount')
    ).filter(booking_count__gt=0).order_by('-total_spent')[:10]
    
    # Driver performance
    driver_performance = Driver.objects.annotate(
        completed_trips=Count('booking', filter=Q(booking__status='COMPLETED')),
        total_rating=Sum('review__rating'),
        review_count=Count('review')
    )
    
    context = {
        'report_type': report_type,
        'bookings_by_month': bookings_by_month,
        'popular_vehicles': popular_vehicles,
        'top_travelers': top_travelers,
        'driver_performance': driver_performance,
    }
    return render(request, 'core/admin/reports.html', context)

@user_passes_test(is_admin, login_url='admin_login')
def create_admin_user(request):
    """Create a new admin user (superuser/staff)"""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        is_superuser = request.POST.get('is_superuser') == 'on'
        is_staff = request.POST.get('is_staff') == 'on'
        
        # Validation
        if password != password_confirm:
            messages.error(request, 'Passwords do not match.')
            return redirect('create_admin_user')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('create_admin_user')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')
            return redirect('create_admin_user')
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            is_staff=is_staff or is_superuser,  # Superuser must be staff
            is_superuser=is_superuser
        )
        
        messages.success(request, f'Admin user "{username}" created successfully.')
        return redirect('manage_users')
    
    return render(request, 'core/admin/create_admin.html')



# Driver Functions
# Add this function to core/views.py - For drivers to check new requests
@login_required
def driver_check_new_requests(request):
    """AJAX endpoint to check for new hire requests"""
    if not hasattr(request.user, 'driver_profile'):
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    driver = request.user.driver_profile
    pending_count = DriverHireRequest.objects.filter(driver=driver, status='PENDING').count()
    
    return JsonResponse({'new_requests_count': pending_count})

# Add this function if not already present - For drivers to view hire requests
@login_required
def driver_hire_requests(request):
    """View all hire requests received by driver"""
    if not hasattr(request.user, 'driver_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    driver = request.user.driver_profile
    
    # Filter by status
    status = request.GET.get('status', '')
    hire_requests = DriverHireRequest.objects.filter(driver=driver).order_by('-created_at')
    
    if status:
        hire_requests = hire_requests.filter(status=status)
    
    # Statistics
    pending_count = DriverHireRequest.objects.filter(driver=driver, status='PENDING').count()
    approved_count = DriverHireRequest.objects.filter(driver=driver, status='APPROVED').count()
    rejected_count = DriverHireRequest.objects.filter(driver=driver, status='REJECTED').count()
    
    context = {
        'hire_requests': hire_requests,
        'current_status': status,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
    }
    return render(request, 'core/driver/hire_requests.html', context)

# Add this function - For drivers to respond to hire requests
# In views.py - Update the driver_respond_hire_request function

@login_required
def driver_respond_hire_request(request, request_id):
    """Driver responds to hire request (accept/reject) - creates booking if accepted"""
    if request.method == 'POST':
        from datetime import datetime, timedelta
        
        hire_request = get_object_or_404(
            DriverHireRequest, 
            id=request_id, 
            driver=request.user.driver_profile,
            status='PENDING'
        )
        
        action = request.POST.get('action')
        
        if action == 'accept':
            hire_request.status = 'APPROVED'
            hire_request.save()
            
            # Create a sample booking for testing/demo
            # In production, the owner would create actual bookings
            from .models import Traveler, Booking
            
            # Get or create a sample traveler (for demo)
            sample_user = User.objects.filter(username='sample_traveler').first()
            if sample_user:
                traveler = Traveler.objects.filter(user=sample_user).first()
            else:
                # Create sample traveler if none exists
                sample_user = User.objects.create_user(
                    username='sample_traveler',
                    email='traveler@example.com',
                    password='traveler123'
                )
                traveler = Traveler.objects.create(
                    user=sample_user,
                    phone='9999999999'
                )
            
            # Create a demo booking
            demo_booking = Booking.objects.create(
                traveler=traveler,
                vehicle=hire_request.owner.vehicles.first(),  # Get owner's first vehicle
                driver=hire_request.driver,
                pickup_location="Sample Pickup Location",
                drop_location="Sample Drop Location",
                journey_date=datetime.now().date() + timedelta(days=1),
                passengers=1,
                total_amount=500.00,
                status='CONFIRMED'
            )
            
            messages.success(request, f'You have accepted the hire request from {hire_request.owner.user.get_full_name()}. A demo trip has been created. You can now see it in "My Trips".')
            
        elif action == 'reject':
            hire_request.status = 'REJECTED'
            hire_request.save()
            messages.success(request, f'You have rejected the hire request from {hire_request.owner.user.get_full_name()}')
        
    return redirect('driver_hire_requests')

# core/views.py - Add these driver-related views
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.utils import timezone
from .models import Driver, Vehicle, DriverVehicle, VehicleDriveRequest, Booking
from django.db.models import Q, Count, Sum, Avg
from datetime import datetime

def driver_signup(request):
    """Driver registration view"""
    if request.user.is_authenticated:
        return redirect('driver_dashboard')
    
    if request.method == 'POST':
        # Get form data
        username = request.POST.get('username')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        # Get driver specific data
        phone = request.POST.get('phone')
        license_number = request.POST.get('license_number')
        experience_years = request.POST.get('experience_years')
        address = request.POST.get('address')
        
        # Validation
        errors = []
        
        if not username or not email or not password:
            errors.append('Username, email, and password are required.')
        
        if password != confirm_password:
            errors.append('Passwords do not match.')
        
        if len(password) < 8:
            errors.append('Password must be at least 8 characters long.')
        
        if User.objects.filter(username=username).exists():
            errors.append('Username already exists.')
        
        if User.objects.filter(email=email).exists():
            errors.append('Email already exists.')
        
        if Driver.objects.filter(license_number=license_number).exists():
            errors.append('License number already registered.')
        
        if not errors:
            try:
                # Create user
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )
                
                # Create driver profile
                driver = Driver.objects.create(
                    user=user,
                    phone=phone,
                    license_number=license_number,
                    experience_years=experience_years or 0,
                    address=address,
                    available=True
                )
                
                # Log the user in
                login(request, user)
                messages.success(request, f'Welcome {first_name}! Your driver account has been created successfully.')
                return redirect('driver_dashboard')
                
            except Exception as e:
                messages.error(request, f'An error occurred: {str(e)}')
        else:
            for error in errors:
                messages.error(request, error)
    
    return render(request, 'core/driver/signup.html')

def driver_login(request):
    """Driver login view"""
    if request.user.is_authenticated:
        if hasattr(request.user, 'driver_profile'):
            return redirect('driver_dashboard')
        elif request.user.is_staff:
            return redirect('admin_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not username or not password:
            messages.error(request, 'Please enter both username and password.')
            return render(request, 'core/driver/login.html')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if hasattr(user, 'driver_profile'):
                login(request, user)
                messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                
                # Redirect to next parameter if present
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                return redirect('driver_dashboard')
            else:
                messages.error(request, 'This account is not registered as a driver.')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    
    return render(request, 'core/driver/login.html')

def driver_logout(request):
    """Driver logout view"""
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('driver_login')

@login_required
def driver_dashboard(request):
    """Driver dashboard view"""
    # Check if user has driver profile
    if not hasattr(request.user, 'driver_profile'):
        messages.error(request, 'Access denied. Driver profile required.')
        return redirect('home')
    
    driver = request.user.driver_profile
    
    # Get driver statistics
    total_assigned_vehicles = DriverVehicle.objects.filter(driver=driver, active=True).count()
    total_completed_trips = Booking.objects.filter(driver=driver, status='COMPLETED').count()
    total_earnings = Booking.objects.filter(driver=driver, status='COMPLETED').aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    
    # Get current vehicle
    current_vehicle = DriverVehicle.objects.filter(driver=driver, active=True).first()
    current_vehicle_obj = current_vehicle.vehicle if current_vehicle else None
    
    # Get upcoming trips
    upcoming_trips = Booking.objects.filter(
        driver=driver,
        status='CONFIRMED',
        journey_date__gte=timezone.now().date()
    ).order_by('journey_date', 'booked_at')[:5]
    
    # Get recent trips
    recent_trips = Booking.objects.filter(driver=driver).order_by('-booked_at')[:5]
    
    # Get vehicle drive requests (driver requesting vehicles)
    drive_requests = VehicleDriveRequest.objects.filter(driver=driver).order_by('-created_at')[:5]
    
    # Get available vehicles to request
    available_vehicles = Vehicle.objects.filter(available=True).exclude(
        drivervehicle__driver=driver,
        drivervehicle__active=True
    )[:10]
    
    # Get today's schedule
    today_schedule = Booking.objects.filter(
        driver=driver,
        journey_date=timezone.now().date(),
        status__in=['CONFIRMED', 'PENDING']
    ).order_by('journey_date')
    
    # Driver rating
    avg_rating = driver.review_set.aggregate(avg=Avg('rating'))['avg'] or 0
    
    context = {
        'driver': driver,
        'total_assigned_vehicles': total_assigned_vehicles,
        'total_completed_trips': total_completed_trips,
        'total_earnings': total_earnings,
        'current_vehicle': current_vehicle_obj,
        'upcoming_trips': upcoming_trips,
        'recent_trips': recent_trips,
        'drive_requests': drive_requests,
        'available_vehicles': available_vehicles,
        'today_schedule': today_schedule,
        'avg_rating': avg_rating,
    }
    
    return render(request, 'core/driver/dashboard.html', context)

@login_required
def driver_profile(request):
    """View and edit driver profile"""
    if not hasattr(request.user, 'driver_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    driver = request.user.driver_profile
    
    if request.method == 'POST':
        # Update user info
        request.user.first_name = request.POST.get('first_name')
        request.user.last_name = request.POST.get('last_name')
        request.user.email = request.POST.get('email')
        request.user.save()
        
        # Update driver info
        driver.phone = request.POST.get('phone')
        driver.address = request.POST.get('address')
        driver.experience_years = request.POST.get('experience_years')
        
        # Check if license number is being changed and is unique
        new_license = request.POST.get('license_number')
        if new_license != driver.license_number:
            if Driver.objects.filter(license_number=new_license).exists():
                messages.error(request, 'License number already exists.')
            else:
                driver.license_number = new_license
        
        driver.save()
        messages.success(request, 'Profile updated successfully.')
        return redirect('driver_profile')
    
    context = {
        'driver': driver,
    }
    return render(request, 'core/driver/profile.html', context)

@login_required
def driver_toggle_availability(request):
    """Toggle driver availability"""
    if request.method == 'POST':
        driver = request.user.driver_profile
        driver.available = not driver.available
        driver.save()
        status = "available" if driver.available else "unavailable"
        messages.success(request, f'You are now {status} for work.')
    return redirect('driver_dashboard')

@login_required
def driver_my_vehicles(request):
    """View vehicles assigned to driver"""
    if not hasattr(request.user, 'driver_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    driver = request.user.driver_profile
    assigned_vehicles = DriverVehicle.objects.filter(driver=driver).order_by('-assigned_date')
    
    # Get pending vehicle requests
    vehicle_requests = VehicleDriveRequest.objects.filter(
        driver=driver, 
        status='PENDING'
    ).order_by('-created_at')
    
    # Calculate total completed trips
    total_completed_trips = Booking.objects.filter(
        driver=driver, 
        status='COMPLETED'
    ).count()
    
    context = {
        'assigned_vehicles': assigned_vehicles,
        'vehicle_requests': vehicle_requests,
        'total_completed_trips': total_completed_trips,
    }
    return render(request, 'core/driver/my_vehicles.html', context)

@login_required
def driver_request_vehicle(request):
    """Request a vehicle to drive"""
    if request.method == 'POST':
        vehicle_id = request.POST.get('vehicle_id')
        message = request.POST.get('message', '')
        
        driver = request.user.driver_profile
        vehicle = get_object_or_404(Vehicle, id=vehicle_id)
        
        # Check if already requested
        existing_request = VehicleDriveRequest.objects.filter(
            driver=driver,
            vehicle=vehicle,
            status='PENDING'
        ).exists()
        
        if existing_request:
            messages.error(request, 'You already have a pending request for this vehicle.')
        else:
            drive_request = VehicleDriveRequest.objects.create(
                driver=driver,
                vehicle=vehicle,
                message=message
            )
            messages.success(request, f'Request sent to vehicle owner for {vehicle.vehicle_number}')
    
    return redirect('driver_dashboard')

@login_required
def driver_my_trips(request):
    """View all driver trips"""
    if not hasattr(request.user, 'driver_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    driver = request.user.driver_profile
    
    # Filter by status
    status = request.GET.get('status', '')
    trips = Booking.objects.filter(driver=driver).order_by('-journey_date', '-booked_at')
    
    if status:
        trips = trips.filter(status=status)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(trips, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Calculate statistics
    total_trips = Booking.objects.filter(driver=driver).count()
    confirmed_trips = Booking.objects.filter(driver=driver, status='CONFIRMED').count()
    completed_trips = Booking.objects.filter(driver=driver, status='COMPLETED').count()
    pending_count = Booking.objects.filter(driver=driver, status='PENDING').count()
    cancelled_count = Booking.objects.filter(driver=driver, status='CANCELLED').count()
    
    total_earnings = Booking.objects.filter(driver=driver, status='COMPLETED').aggregate(
        total=models.Sum('total_amount')
    )['total'] or 0
    
    # Prepare monthly earnings data for chart
    from django.db.models.functions import TruncMonth
    monthly_data = Booking.objects.filter(
        driver=driver, 
        status='COMPLETED'
    ).annotate(
        month=TruncMonth('journey_date')
    ).values('month').annotate(
        total=models.Sum('total_amount')
    ).order_by('month')[:6]
    
    monthly_earnings_data = {
        'labels': [item['month'].strftime('%b %Y') for item in monthly_data if item['month']],
        'values': [float(item['total']) for item in monthly_data]
    }
    
    context = {
        'trips': page_obj,
        'current_status': status,
        'total_trips': total_trips,
        'confirmed_trips': confirmed_trips,
        'completed_trips': completed_trips,
        'pending_count': pending_count,
        'cancelled_count': cancelled_count,
        'total_earnings': total_earnings,
        'monthly_earnings_data': monthly_earnings_data,
    }
    return render(request, 'core/driver/my_trips.html', context)

@login_required
def driver_trip_detail(request, booking_id):
    """View trip details"""
    if not hasattr(request.user, 'driver_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    trip = get_object_or_404(Booking, id=booking_id, driver=request.user.driver_profile)
    
    context = {
        'trip': trip,
    }
    return render(request, 'core/driver/trip_detail.html', context)

@login_required
def driver_update_trip_status(request, booking_id):
    """Update trip status - allows payment request after completion"""
    if request.method == 'POST':
        trip = get_object_or_404(Booking, id=booking_id, driver=request.user.driver_profile)
        new_status = request.POST.get('status')
        
        if new_status in ['PENDING', 'CONFIRMED', 'COMPLETED', 'CANCELLED']:
            old_status = trip.status
            trip.status = new_status
            trip.save()
            
            messages.success(request, f'Trip #{booking_id} status updated to {new_status}')
            
            # If trip is completed, notify that payment can be requested
            if new_status == 'COMPLETED' and old_status != 'COMPLETED':
                messages.info(request, f'Trip #{booking_id} completed! You can now request payment from the owner.')
        else:
            messages.error(request, 'Invalid status')
    
    return redirect('driver_trip_detail', booking_id=booking_id)
@login_required
def driver_earnings(request):
    """View driver earnings report"""
    if not hasattr(request.user, 'driver_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    driver = request.user.driver_profile
    
    # Get date filters
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    period = request.GET.get('period')
    
    # Base queryset for completed trips
    completed_trips = Booking.objects.filter(driver=driver, status='COMPLETED')
    
    # Apply period filter
    from django.utils import timezone
    from datetime import timedelta
    
    today = timezone.now().date()
    
    if period == 'today':
        date_from = today
        date_to = today
    elif period == 'week':
        date_from = today - timedelta(days=today.weekday())
        date_to = today
    elif period == 'month':
        date_from = today.replace(day=1)
        date_to = today
    elif period == 'year':
        date_from = today.replace(month=1, day=1)
        date_to = today
    
    # Apply date filters
    if date_from:
        completed_trips = completed_trips.filter(journey_date__gte=date_from)
    if date_to:
        completed_trips = completed_trips.filter(journey_date__lte=date_to)
    
    # Calculate filtered earnings
    filtered_earnings = completed_trips.aggregate(total=models.Sum('total_amount'))['total'] or 0
    
    # Get total earnings all time
    total_earnings = Booking.objects.filter(driver=driver, status='COMPLETED').aggregate(
        total=models.Sum('total_amount')
    )['total'] or 0
    
    # Get completed trips count for filtered period
    completed_trips_count = completed_trips.count()
    
    # Calculate average per trip
    avg_per_trip = filtered_earnings / completed_trips_count if completed_trips_count > 0 else 0
    
    # Monthly earnings breakdown
    from django.db.models.functions import TruncMonth
    monthly_earnings = []
    monthly_data = Booking.objects.filter(
        driver=driver, 
        status='COMPLETED'
    ).annotate(
        month=TruncMonth('journey_date')
    ).values('month').annotate(
        total=models.Sum('total_amount'),
        trip_count=models.Count('id')
    ).order_by('-month')
    
    for i, data in enumerate(monthly_data):
        avg = data['total'] / data['trip_count'] if data['trip_count'] > 0 else 0
        growth = 0
        if i < len(monthly_data) - 1:
            prev_total = monthly_data[i + 1]['total']
            if prev_total > 0:
                growth = ((data['total'] - prev_total) / prev_total) * 100
        
        monthly_earnings.append({
            'month': data['month'],
            'total': data['total'],
            'trip_count': data['trip_count'],
            'average': avg,
            'growth': round(growth, 1)
        })
    
    # Get recent transactions with pagination
    from django.core.paginator import Paginator
    recent_transactions = completed_trips.order_by('-journey_date', '-booked_at')
    paginator = Paginator(recent_transactions, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Calculate totals for footers
    total_trips_all = Booking.objects.filter(driver=driver, status='COMPLETED').count()
    overall_avg = total_earnings / total_trips_all if total_trips_all > 0 else 0
    
    # Performance insights
    best_month = monthly_earnings[0] if monthly_earnings else None
    highest_trip = Booking.objects.filter(driver=driver, status='COMPLETED').order_by('-total_amount').first()
    
    # Simple projection (average of last 3 months)
    last_three_months = monthly_earnings[:3] if len(monthly_earnings) >= 3 else monthly_earnings
    projected_earnings = sum(m['total'] for m in last_three_months) / len(last_three_months) if last_three_months else 0
    
    context = {
        'total_earnings': total_earnings,
        'filtered_earnings': filtered_earnings,
        'avg_per_trip': avg_per_trip,
        'completed_trips': completed_trips_count,
        'monthly_earnings': monthly_earnings,
        'recent_transactions': page_obj,
        'total_trips_all': total_trips_all,
        'overall_avg': overall_avg,
        'date_from': date_from,
        'date_to': date_to,
        'period': period,
        'best_month': best_month,
        'highest_trip': highest_trip,
        'projected_earnings': projected_earnings,
    }
    return render(request, 'core/driver/earnings.html', context)

@login_required
def driver_my_requests(request):
    """View driver's vehicle requests"""
    if not hasattr(request.user, 'driver_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    driver = request.user.driver_profile
    
    # Filter by status
    status = request.GET.get('status', '')
    requests = VehicleDriveRequest.objects.filter(driver=driver).order_by('-created_at')
    
    if status:
        requests = requests.filter(status=status)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(requests, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Calculate statistics
    total_requests = VehicleDriveRequest.objects.filter(driver=driver).count()
    pending_count = VehicleDriveRequest.objects.filter(driver=driver, status='PENDING').count()
    approved_count = VehicleDriveRequest.objects.filter(driver=driver, status='APPROVED').count()
    rejected_count = VehicleDriveRequest.objects.filter(driver=driver, status='REJECTED').count()
    
    context = {
        'requests': page_obj,
        'current_status': status,
        'total_requests': total_requests,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
    }
    return render(request, 'core/driver/my_requests.html', context)

@login_required
def driver_cancel_request(request, request_id):
    """Cancel a pending vehicle request"""
    if request.method == 'POST':
        drive_request = get_object_or_404(VehicleDriveRequest, id=request_id, driver=request.user.driver_profile)
        
        if drive_request.status == 'PENDING':
            drive_request.status = 'REJECTED'
            drive_request.save()
            messages.success(request, 'Request cancelled successfully.')
        else:
            messages.error(request, 'Cannot cancel this request.')
    
    return redirect('driver_my_requests')


# Owner Functions

# core/views.py - Add these vehicle owner views

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.utils import timezone
from .models import VehicleOwner, Vehicle, DriverVehicle, DriverHireRequest, Booking, Driver
from django.db.models import Q, Count, Sum, Avg
from datetime import datetime, timedelta

def owner_signup(request):
    """Vehicle owner registration view"""
    if request.user.is_authenticated:
        return redirect('owner_dashboard')
    
    if request.method == 'POST':
        # Get form data
        username = request.POST.get('username')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        # Get owner specific data
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        company_name = request.POST.get('company_name', '')
        
        # Validation
        errors = []
        
        if not username or not email or not password:
            errors.append('Username, email, and password are required.')
        
        if password != confirm_password:
            errors.append('Passwords do not match.')
        
        if len(password) < 8:
            errors.append('Password must be at least 8 characters long.')
        
        if User.objects.filter(username=username).exists():
            errors.append('Username already exists.')
        
        if User.objects.filter(email=email).exists():
            errors.append('Email already exists.')
        
        if not errors:
            try:
                # Create user
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )
                
                # Create owner profile
                owner = VehicleOwner.objects.create(
                    user=user,
                    phone=phone,
                    address=address
                )
                
                # Log the user in
                login(request, user)
                messages.success(request, f'Welcome {first_name}! Your vehicle owner account has been created successfully.')
                return redirect('owner_dashboard')
                
            except Exception as e:
                messages.error(request, f'An error occurred: {str(e)}')
        else:
            for error in errors:
                messages.error(request, error)
    
    return render(request, 'core/owner/signup.html')

def owner_login(request):
    """Vehicle owner login view"""
    if request.user.is_authenticated:
        if hasattr(request.user, 'owner_profile'):
            return redirect('owner_dashboard')
        elif request.user.is_staff:
            return redirect('admin_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not username or not password:
            messages.error(request, 'Please enter both username and password.')
            return render(request, 'core/owner/login.html')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if hasattr(user, 'owner_profile'):
                login(request, user)
                messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                return redirect('owner_dashboard')
            else:
                messages.error(request, 'This account is not registered as a vehicle owner.')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    
    return render(request, 'core/owner/login.html')

def owner_logout(request):
    """Vehicle owner logout view"""
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('owner_login')

@login_required
def owner_dashboard(request):
    """Vehicle owner dashboard view"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied. Vehicle owner profile required.')
        return redirect('home')
    
    owner = request.user.owner_profile
    
    # Get statistics
    total_vehicles = owner.vehicles.count()
    available_vehicles = owner.vehicles.filter(available=True).count()
    unavailable_vehicles = total_vehicles - available_vehicles
    
    total_bookings = Booking.objects.filter(vehicle__owner=owner).count()
    completed_bookings = Booking.objects.filter(vehicle__owner=owner, status='COMPLETED').count()
    pending_bookings = Booking.objects.filter(vehicle__owner=owner, status='PENDING').count()
    
    total_revenue = Booking.objects.filter(vehicle__owner=owner, status='COMPLETED').aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    
    # Driver hire requests
    hire_requests = DriverHireRequest.objects.filter(owner=owner, status='PENDING').order_by('-created_at')[:5]
    
    # Recent bookings
    recent_bookings = Booking.objects.filter(vehicle__owner=owner).order_by('-booked_at')[:5]
    
    # Popular vehicles
    popular_vehicles = owner.vehicles.annotate(
        booking_count=Count('booking')
    ).order_by('-booking_count')[:5]
    
    context = {
        'owner': owner,
        'total_vehicles': total_vehicles,
        'available_vehicles': available_vehicles,
        'unavailable_vehicles': unavailable_vehicles,
        'total_bookings': total_bookings,
        'completed_bookings': completed_bookings,
        'pending_bookings': pending_bookings,
        'total_revenue': total_revenue,
        'hire_requests': hire_requests,
        'recent_bookings': recent_bookings,
        'popular_vehicles': popular_vehicles,
    }
    return render(request, 'core/owner/dashboard.html', context)

@login_required
def owner_add_vehicle(request):
    """Add a new vehicle"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    if request.method == 'POST':
        owner = request.user.owner_profile
        
        # Get vehicle data
        vehicle_number = request.POST.get('vehicle_number')
        vehicle_type = request.POST.get('vehicle_type')
        brand = request.POST.get('brand')
        model = request.POST.get('model')
        seating_capacity = request.POST.get('seating_capacity')
        registration_number = request.POST.get('registration_number')
        insurance_valid_till = request.POST.get('insurance_valid_till')
        
        # Validation
        errors = []
        
        if Vehicle.objects.filter(vehicle_number=vehicle_number).exists():
            errors.append('Vehicle number already exists.')
        
        if Vehicle.objects.filter(registration_number=registration_number).exists():
            errors.append('Registration number already exists.')
        
        if not errors:
            try:
                vehicle = Vehicle.objects.create(
                    owner=owner,
                    vehicle_number=vehicle_number,
                    vehicle_type=vehicle_type,
                    brand=brand,
                    model=model,
                    seating_capacity=seating_capacity,
                    registration_number=registration_number,
                    insurance_valid_till=insurance_valid_till,
                    available=True
                )
                messages.success(request, f'Vehicle {vehicle_number} added successfully!')
                return redirect('owner_my_vehicles')
            except Exception as e:
                messages.error(request, f'Error adding vehicle: {str(e)}')
        else:
            for error in errors:
                messages.error(request, error)
    
    return render(request, 'core/owner/add_vehicle.html')

@login_required
def owner_edit_vehicle(request, vehicle_id):
    """Edit vehicle details"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    vehicle = get_object_or_404(Vehicle, id=vehicle_id, owner=request.user.owner_profile)
    
    if request.method == 'POST':
        # Update vehicle data
        vehicle.vehicle_type = request.POST.get('vehicle_type')
        vehicle.brand = request.POST.get('brand')
        vehicle.model = request.POST.get('model')
        vehicle.seating_capacity = request.POST.get('seating_capacity')
        vehicle.insurance_valid_till = request.POST.get('insurance_valid_till')
        
        # Check if vehicle number is being changed
        new_number = request.POST.get('vehicle_number')
        if new_number != vehicle.vehicle_number:
            if Vehicle.objects.filter(vehicle_number=new_number).exclude(id=vehicle.id).exists():
                messages.error(request, 'Vehicle number already exists.')
            else:
                vehicle.vehicle_number = new_number
        
        # Check if registration number is being changed
        new_reg = request.POST.get('registration_number')
        if new_reg != vehicle.registration_number:
            if Vehicle.objects.filter(registration_number=new_reg).exclude(id=vehicle.id).exists():
                messages.error(request, 'Registration number already exists.')
            else:
                vehicle.registration_number = new_reg
        
        vehicle.save()
        messages.success(request, 'Vehicle updated successfully!')
        return redirect('owner_my_vehicles')
    
    context = {
        'vehicle': vehicle,
    }
    return render(request, 'core/owner/edit_vehicle.html', context)

@login_required
def owner_delete_vehicle(request, vehicle_id):
    """Delete a vehicle"""
    if request.method == 'POST':
        vehicle = get_object_or_404(Vehicle, id=vehicle_id, owner=request.user.owner_profile)
        vehicle_number = vehicle.vehicle_number
        vehicle.delete()
        messages.success(request, f'Vehicle {vehicle_number} has been deleted.')
    return redirect('owner_my_vehicles')

@login_required
def owner_toggle_vehicle_availability(request, vehicle_id):
    """Toggle vehicle availability"""
    if request.method == 'POST':
        vehicle = get_object_or_404(Vehicle, id=vehicle_id, owner=request.user.owner_profile)
        vehicle.available = not vehicle.available
        vehicle.save()
        status = "available" if vehicle.available else "unavailable"
        messages.success(request, f'Vehicle {vehicle.vehicle_number} is now {status}.')
    return redirect('owner_my_vehicles')

@login_required
def owner_my_vehicles(request):
    """View all owner vehicles"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    owner = request.user.owner_profile
    vehicles = owner.vehicles.all().order_by('-id')
    
    # Filter by availability
    availability = request.GET.get('availability')
    if availability == 'available':
        vehicles = vehicles.filter(available=True)
    elif availability == 'unavailable':
        vehicles = vehicles.filter(available=False)
    
    # Filter by type
    vehicle_type = request.GET.get('type')
    if vehicle_type:
        vehicles = vehicles.filter(vehicle_type=vehicle_type)
    
    context = {
        'vehicles': vehicles,
        'vehicle_types': Vehicle.VEHICLE_TYPES,
        'current_availability': availability,
        'current_type': vehicle_type,
    }
    return render(request, 'core/owner/my_vehicles.html', context)

@login_required
def owner_vehicle_detail(request, vehicle_id):
    """View vehicle details"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    vehicle = get_object_or_404(Vehicle, id=vehicle_id, owner=request.user.owner_profile)
    
    # Get assigned driver
    current_assignment = DriverVehicle.objects.filter(vehicle=vehicle, active=True).first()
    current_driver = current_assignment.driver if current_assignment else None
    
    # Get booking history
    bookings = Booking.objects.filter(vehicle=vehicle).order_by('-booked_at')[:10]
    
    # Get driver assignment history
    assignment_history = DriverVehicle.objects.filter(vehicle=vehicle).order_by('-assigned_date')
    
    context = {
        'vehicle': vehicle,
        'current_driver': current_driver,
        'bookings': bookings,
        'assignment_history': assignment_history,
    }
    return render(request, 'core/owner/vehicle_detail.html', context)

@login_required
def owner_hire_requests(request):
    """View driver hire requests"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    owner = request.user.owner_profile
    
    # Filter by status
    status = request.GET.get('status', '')
    hire_requests = DriverHireRequest.objects.filter(owner=owner).order_by('-created_at')
    
    if status:
        hire_requests = hire_requests.filter(status=status)
    
    context = {
        'hire_requests': hire_requests,
        'current_status': status,
    }
    return render(request, 'core/owner/hire_requests.html', context)

@login_required
def owner_update_hire_request(request, request_id):
    """Approve or reject driver hire request"""
    if request.method == 'POST':
        hire_request = get_object_or_404(DriverHireRequest, id=request_id, owner=request.user.owner_profile)
        action = request.POST.get('action')
        
        if action == 'approve':
            hire_request.status = 'APPROVED'
            messages.success(request, f'Driver {hire_request.driver.user.get_full_name()} has been approved.')
        elif action == 'reject':
            hire_request.status = 'REJECTED'
            messages.success(request, f'Driver {hire_request.driver.user.get_full_name()} has been rejected.')
        
        hire_request.save()
    
    return redirect('owner_hire_requests')

@login_required
def owner_assign_driver(request, vehicle_id):
    """Assign a driver to a vehicle"""
    if request.method == 'POST':
        driver_id = request.POST.get('driver_id')
        vehicle = get_object_or_404(Vehicle, id=vehicle_id, owner=request.user.owner_profile)
        driver = get_object_or_404(Driver, id=driver_id)
        
        # Check if driver already assigned to another vehicle
        existing_assignment = DriverVehicle.objects.filter(driver=driver, active=True).first()
        if existing_assignment:
            messages.error(request, f'Driver {driver.user.get_full_name()} is already assigned to vehicle {existing_assignment.vehicle.vehicle_number}')
        else:
            # Create assignment
            assignment = DriverVehicle.objects.create(
                driver=driver,
                vehicle=vehicle,
                active=True
            )
            messages.success(request, f'Driver {driver.user.get_full_name()} assigned to {vehicle.vehicle_number}')
    
    return redirect('owner_vehicle_detail', vehicle_id=vehicle_id)

@login_required
def owner_remove_driver(request, assignment_id):
    """Remove driver from vehicle"""
    if request.method == 'POST':
        assignment = get_object_or_404(DriverVehicle, id=assignment_id, vehicle__owner=request.user.owner_profile)
        assignment.active = False
        assignment.save()
        messages.success(request, f'Driver removed from vehicle {assignment.vehicle.vehicle_number}')
    
    return redirect('owner_vehicle_detail', vehicle_id=assignment.vehicle.id)

@login_required
def owner_search_drivers(request):
    """Search for available drivers to hire"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    owner = request.user.owner_profile
    search_query = request.GET.get('search', '').strip()
    experience_filter = request.GET.get('experience', '')
    is_ajax = request.GET.get('ajax', False)
    
    # Start with all available drivers
    drivers = Driver.objects.filter(available=True)
    
    # Debug print
    print(f"Total available drivers before filter: {drivers.count()}")
    
    # Apply search filter - make it more flexible
    if search_query:
        # Split search query into words for partial matching
        search_terms = search_query.split()
        
        # Create Q objects for each term
        q_objects = Q()
        for term in search_terms:
            q_objects |= Q(user__first_name__icontains=term)
            q_objects |= Q(user__last_name__icontains=term)
            q_objects |= Q(user__username__icontains=term)
            q_objects |= Q(license_number__icontains=term)
            q_objects |= Q(phone__icontains=term)
        
        # Apply the OR filter - match ANY term
        drivers = drivers.filter(q_objects)
        
        print(f"Drivers after search filter: {drivers.count()}")
    
    # Apply experience filter - FIXED to include exact matches
    if experience_filter:
        if experience_filter == '0-2':
            drivers = drivers.filter(experience_years__lte=2)
        elif experience_filter == '3-5':
            drivers = drivers.filter(experience_years__gte=3, experience_years__lte=5)
        elif experience_filter == '6-10':
            drivers = drivers.filter(experience_years__gte=6, experience_years__lte=10)
        elif experience_filter == '10+':
            drivers = drivers.filter(experience_years__gte=10)
        
        print(f"Drivers after experience filter: {drivers.count()}")
    
    # Exclude drivers already hired by this owner with pending/approved requests
    existing_requests = DriverHireRequest.objects.filter(
        owner=owner, 
        status__in=['PENDING', 'APPROVED']
    ).values_list('driver_id', flat=True)
    drivers = drivers.exclude(id__in=existing_requests)
    
    print(f"Final drivers count: {drivers.count()}")
    
    # If AJAX request, return only the drivers list HTML
    if is_ajax:
        return render(request, 'core/owner/drivers_list_partial.html', {
            'drivers': drivers,
            'search_query': search_query,
        })
    
    context = {
        'drivers': drivers,
        'search_query': search_query,
        'experience_filter': experience_filter,
    }
    return render(request, 'core/owner/search_drivers.html', context)

def owner_search_drivers_suggest(request):
    """AJAX endpoint for driver search suggestions"""
    query = request.GET.get('q', '').strip()
    suggestions = []
    
    if query and len(query) >= 2:
        drivers = Driver.objects.filter(
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(user__username__icontains=query) |
            Q(license_number__icontains=query) |
            Q(phone__icontains=query)
        ).filter(available=True)[:10]
        
        for driver in drivers:
            # Add driver name
            driver_name = driver.user.get_full_name() or driver.user.username
            if driver_name and driver_name not in suggestions:
                suggestions.append(driver_name)
            # Add license number
            if driver.license_number not in suggestions:
                suggestions.append(driver.license_number)
            # Add phone
            if driver.phone not in suggestions:
                suggestions.append(driver.phone)
    
    return JsonResponse({'suggestions': suggestions[:10]})

@login_required
def owner_hire_driver(request, driver_id):
    """Send hire request to a driver"""
    if request.method == 'POST':
        owner = request.user.owner_profile
        driver = get_object_or_404(Driver, id=driver_id)
        message = request.POST.get('message', '')
        
        # Check if request already exists
        existing_request = DriverHireRequest.objects.filter(
            owner=owner,
            driver=driver,
            status__in=['PENDING', 'APPROVED']
        ).exists()
        
        if existing_request:
            messages.error(request, 'You already have a pending or approved request for this driver.')
        else:
            hire_request = DriverHireRequest.objects.create(
                owner=owner,
                driver=driver,
                message=message
            )
            messages.success(request, f'Hire request sent to {driver.user.get_full_name()}')
    
    return redirect('owner_search_drivers')

@login_required
def owner_bookings(request):
    """View all bookings for owner's vehicles"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    owner = request.user.owner_profile
    
    # Filter by status
    status = request.GET.get('status', '')
    bookings = Booking.objects.filter(vehicle__owner=owner).order_by('-booked_at')
    
    if status:
        bookings = bookings.filter(status=status)
    
    context = {
        'bookings': bookings,
        'current_status': status,
    }
    return render(request, 'core/owner/bookings.html', context)

@login_required
def owner_booking_detail(request, booking_id):
    """View booking details"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    booking = get_object_or_404(Booking, id=booking_id, vehicle__owner=request.user.owner_profile)
    
    context = {
        'booking': booking,
    }
    return render(request, 'core/owner/booking_detail.html', context)

@login_required
def owner_update_booking_status(request, booking_id):
    """Update booking status"""
    if request.method == 'POST':
        booking = get_object_or_404(Booking, id=booking_id, vehicle__owner=request.user.owner_profile)
        new_status = request.POST.get('status')
        
        if new_status in ['PENDING', 'CONFIRMED', 'COMPLETED', 'CANCELLED']:
            booking.status = new_status
            booking.save()
            messages.success(request, f'Booking #{booking_id} status updated to {new_status}')
        else:
            messages.error(request, 'Invalid status')
    
    return redirect('owner_booking_detail', booking_id=booking_id)

@login_required
def owner_earnings(request):
    """View owner earnings report"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    owner = request.user.owner_profile
    
    # Get date filters
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    period = request.GET.get('period')
    
    # Base queryset
    completed_bookings = Booking.objects.filter(vehicle__owner=owner, status='COMPLETED')
    
    # Apply period filter
    today = timezone.now().date()
    
    if period == 'today':
        date_from = today
        date_to = today
    elif period == 'week':
        date_from = today - timedelta(days=today.weekday())
        date_to = today
    elif period == 'month':
        date_from = today.replace(day=1)
        date_to = today
    elif period == 'year':
        date_from = today.replace(month=1, day=1)
        date_to = today
    
    if date_from:
        completed_bookings = completed_bookings.filter(journey_date__gte=date_from)
    if date_to:
        completed_bookings = completed_bookings.filter(journey_date__lte=date_to)
    
    filtered_earnings = completed_bookings.aggregate(total=Sum('total_amount'))['total'] or 0
    total_earnings = Booking.objects.filter(vehicle__owner=owner, status='COMPLETED').aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Earnings by vehicle
    earnings_by_vehicle = owner.vehicles.annotate(
        total_earnings=Sum('booking__total_amount', filter=Q(booking__status='COMPLETED')),
        trip_count=Count('booking', filter=Q(booking__status='COMPLETED'))
    ).order_by('-total_earnings')
    
    context = {
        'total_earnings': total_earnings,
        'filtered_earnings': filtered_earnings,
        'completed_count': completed_bookings.count(),
        'earnings_by_vehicle': earnings_by_vehicle,
        'date_from': date_from,
        'date_to': date_to,
        'period': period,
    }
    return render(request, 'core/owner/earnings.html', context)

@login_required
def owner_profile(request):
    """View and edit owner profile"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    owner = request.user.owner_profile
    
    if request.method == 'POST':
        # Update user info
        request.user.first_name = request.POST.get('first_name')
        request.user.last_name = request.POST.get('last_name')
        request.user.email = request.POST.get('email')
        request.user.save()
        
        # Update owner info
        owner.phone = request.POST.get('phone')
        owner.address = request.POST.get('address')
        owner.save()
        
        messages.success(request, 'Profile updated successfully.')
        return redirect('owner_profile')
    
    context = {
        'owner': owner,
    }
    return render(request, 'core/owner/profile.html', context)

# Add this function to your views.py

from django.http import JsonResponse
from django.db.models import Q

def owner_search_drivers_suggest(request):
    """AJAX endpoint for driver search suggestions"""
    query = request.GET.get('q', '')
    suggestions = []
    
    if query and len(query) >= 2:
        drivers = Driver.objects.filter(
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(license_number__icontains=query) |
            Q(phone__icontains=query)
        )[:10]  # Limit to 10 suggestions
        
        for driver in drivers:
            suggestions.append(driver.user.get_full_name() or driver.user.username)
            suggestions.append(driver.license_number)
            suggestions.append(driver.phone)
    
    # Remove duplicates and limit
    suggestions = list(dict.fromkeys(suggestions))[:10]
    
    return JsonResponse({'suggestions': suggestions})
    
# Add to core/views.py

from django.utils import timezone
from .models import DriverPayment, DriverPaymentRequest, OwnerPaymentRequest

# Driver Side Views
@login_required
def driver_payment_requests(request):
    """View all payment requests by driver"""
    if not hasattr(request.user, 'driver_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    driver = request.user.driver_profile
    payment_requests = DriverPaymentRequest.objects.filter(driver=driver).order_by('-created_at')
    
    # Calculate totals
    pending_amount = payment_requests.filter(status='PENDING').aggregate(total=models.Sum('amount'))['total'] or 0
    approved_amount = payment_requests.filter(status='APPROVED').aggregate(total=models.Sum('amount'))['total'] or 0
    paid_amount = payment_requests.filter(status='PAID').aggregate(total=models.Sum('amount'))['total'] or 0
    
    context = {
        'payment_requests': payment_requests,
        'pending_amount': pending_amount,
        'approved_amount': approved_amount,
        'paid_amount': paid_amount,
    }
    return render(request, 'core/driver/payment_requests.html', context)


@login_required
def driver_create_payment_request(request, booking_id):
    """Driver creates payment request for completed trip"""
    if request.method == 'POST':
        driver = request.user.driver_profile
        booking = get_object_or_404(Booking, id=booking_id, driver=driver, status='COMPLETED')
        
        # Check if payment request already exists
        existing_request = DriverPaymentRequest.objects.filter(
            driver=driver,
            booking=booking,
            status__in=['PENDING', 'APPROVED']
        ).exists()
        
        if existing_request:
            messages.error(request, 'You already have a pending payment request for this trip.')
            return redirect('driver_my_trips')
        
        # Get driver's payment info
        upi_id = request.POST.get('upi_id', driver.upi_id)
        bank_account = request.POST.get('bank_account', '')
        bank_ifsc = request.POST.get('bank_ifsc', '')
        bank_name = request.POST.get('bank_name', '')
        message = request.POST.get('message', '')
        
        # Create payment request
        payment_request = DriverPaymentRequest.objects.create(
            driver=driver,
            owner=booking.vehicle.owner,
            booking=booking,
            amount=booking.total_amount,
            message=message,
            driver_upi_id=upi_id,
            driver_bank_account=bank_account,
            driver_bank_ifsc=bank_ifsc,
            driver_bank_name=bank_name
        )
        
        messages.success(request, f'Payment request of ₹{booking.total_amount} sent to owner.')
        return redirect('driver_payment_requests')
    
    return redirect('driver_my_trips')


@login_required
def driver_payment_history(request):
    """View all payments received by driver"""
    if not hasattr(request.user, 'driver_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    driver = request.user.driver_profile
    payments = DriverPaymentRequest.objects.filter(driver=driver).order_by('-created_at')
    
    # Add pagination
    from django.core.paginator import Paginator
    paginator = Paginator(payments, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Calculate statistics
    total_earned = payments.filter(status='PAID').aggregate(total=models.Sum('amount'))['total'] or 0
    completed_payments = payments.filter(status='PAID').aggregate(total=models.Sum('amount'))['total'] or 0
    pending_payments = payments.filter(status__in=['PENDING', 'APPROVED']).aggregate(total=models.Sum('amount'))['total'] or 0
    total_transactions = payments.count()
    
    # Monthly earnings data for chart
    from django.db.models.functions import TruncMonth
    monthly_data = payments.filter(status='PAID').annotate(
        month=TruncMonth('paid_at')
    ).values('month').annotate(
        total=models.Sum('amount')
    ).order_by('-month')[:6]
    
    monthly_earnings_data = {
        'labels': [item['month'].strftime('%b %Y') for item in reversed(list(monthly_data)) if item['month']],
        'values': [float(item['total']) for item in reversed(list(monthly_data))]
    }
    
    context = {
        'payments': page_obj,
        'total_earned': total_earned,
        'completed_payments': completed_payments,
        'pending_payments': pending_payments,
        'total_transactions': total_transactions,
        'monthly_earnings_data': monthly_earnings_data,
    }
    return render(request, 'core/driver/payment_history.html', context)


# Owner Side Views
# In views.py - Update the owner_payment_requests view to generate QR codes

@login_required
def owner_payment_requests(request):
    """View payment requests from drivers to owner with QR codes"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    owner = request.user.owner_profile
    payment_requests = DriverPaymentRequest.objects.filter(owner=owner).order_by('-created_at')
    
    # Generate QR codes for approved requests
    import qrcode
    from io import BytesIO
    import base64
    from urllib.parse import quote
    
    for req in payment_requests:
        if req.status == 'APPROVED' and req.driver_upi_id:
            # Generate UPI QR code
            upi_url = f"upi://pay?pa={req.driver_upi_id}&pn={quote(req.driver.user.get_full_name() or 'Driver')}&am={float(req.amount)}&cu=INR&tn={quote(f'Payment for Booking #{req.booking.id}')}"
            
            qr = qrcode.QRCode(version=1, box_size=10, border=4)
            qr.add_data(upi_url)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            buffer = BytesIO()
            img.save(buffer, format="PNG")
            req.qr_code = base64.b64encode(buffer.getvalue()).decode()
    
    # Filter by status
    status = request.GET.get('status', '')
    if status:
        payment_requests = payment_requests.filter(status=status)
    
    # Calculate total pending amount
    pending_total = DriverPaymentRequest.objects.filter(owner=owner, status='PENDING').aggregate(
        total=models.Sum('amount')
    )['total'] or 0
    
    context = {
        'payment_requests': payment_requests,
        'pending_total': pending_total,
        'current_status': status,
    }
    return render(request, 'core/owner/payment_requests.html', context)
@login_required
def owner_process_payment_request(request, request_id):
    """Owner processes a driver's payment request (approve/reject/mark paid)"""
    if request.method == 'POST':
        payment_request = get_object_or_404(
            DriverPaymentRequest, 
            id=request_id, 
            owner=request.user.owner_profile
        )
        
        action = request.POST.get('action')
        
        if action == 'approve':
            payment = payment_request.approve()
            messages.success(request, f'Payment request approved. Ready to send payment.')
            
        elif action == 'reject':
            reason = request.POST.get('reason', '')
            payment_request.reject(reason)
            messages.warning(request, f'Payment request rejected.')
            
        elif action == 'mark_paid':
            transaction_id = request.POST.get('transaction_id', '')
            payment_request.mark_paid(transaction_id)
            messages.success(request, f'Payment marked as completed.')
    
    return redirect('owner_payment_requests')


@login_required
def owner_payment_history(request):
    """View all payments made by owner to drivers"""
    if not hasattr(request.user, 'owner_profile'):
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    owner = request.user.owner_profile
    payments = DriverPayment.objects.filter(owner=owner).order_by('-created_at')
    
    total_paid = payments.filter(status='COMPLETED').aggregate(total=models.Sum('amount'))['total'] or 0
    
    context = {
        'payments': payments,
        'total_paid': total_paid,
    }
    return render(request, 'core/owner/payment_history.html', context)