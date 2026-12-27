from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from decimal import Decimal
import qrcode
from io import BytesIO
import base64
from urllib.parse import quote
from django.utils import timezone
# ----------------------
# User Profiles
# ----------------------

class Driver(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='driver_profile'
    )

    phone = models.CharField(max_length=15)
    license_number = models.CharField(max_length=50, unique=True)
    experience_years = models.PositiveIntegerField(default=0)
    address = models.TextField()
    available = models.BooleanField(default=True)
    
    # Payment details
    upi_id = models.CharField(max_length=100, blank=True, null=True, help_text="UPI ID for receiving payments")
    
    def __str__(self):
        return self.user.get_full_name() or self.user.username
    
    def get_full_name(self):
        return self.user.get_full_name() or self.user.username


class VehicleOwner(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='owner_profile'
    )

    phone = models.CharField(max_length=15)
    address = models.TextField()
    
    # Business details
    business_name = models.CharField(max_length=200, blank=True, null=True)
    upi_id = models.CharField(max_length=100, blank=True, null=True, help_text="UPI ID for receiving payments")

    def __str__(self):
        return self.user.get_full_name() or self.user.username
    
    def get_full_name(self):
        return self.user.get_full_name() or self.user.username


class Traveler(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='traveler_profile'
    )

    phone = models.CharField(max_length=15)

    def __str__(self):
        return self.user.get_full_name() or self.user.username


# ----------------------
# Vehicle
# ----------------------

class Vehicle(models.Model):

    VEHICLE_TYPES = [
        ('CAR', 'Car'),
        ('SUV', 'SUV'),
        ('VAN', 'Van'),
        ('BUS', 'Bus'),
        ('TRUCK', 'Truck'),
    ]

    owner = models.ForeignKey(
        VehicleOwner,
        on_delete=models.CASCADE,
        related_name='vehicles'
    )

    vehicle_number = models.CharField(max_length=20, unique=True)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_TYPES)
    brand = models.CharField(max_length=100)
    model = models.CharField(max_length=100)
    seating_capacity = models.PositiveIntegerField()
    registration_number = models.CharField(max_length=50, unique=True)
    insurance_valid_till = models.DateField()
    available = models.BooleanField(default=True)
    
    # Pricing
    base_price_per_km = models.DecimalField(max_digits=10, decimal_places=2, default=10.00)
    base_price_per_hour = models.DecimalField(max_digits=10, decimal_places=2, default=100.00)

    def __str__(self):
        return f"{self.vehicle_number} - {self.brand}"


# ----------------------
# Driver Vehicle Assignment
# ----------------------

class DriverVehicle(models.Model):

    driver = models.ForeignKey(Driver, on_delete=models.CASCADE)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)
    assigned_date = models.DateField(auto_now_add=True)
    active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('driver', 'vehicle')

    def __str__(self):
        return f"{self.driver} -> {self.vehicle}"


# ----------------------
# Driver Search Request (Owner hires driver)
# ----------------------

class DriverHireRequest(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    owner = models.ForeignKey(VehicleOwner, on_delete=models.CASCADE)
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.owner} -> {self.driver}"


# ----------------------
# Vehicle Search Request (Driver requests vehicle)
# ----------------------

class VehicleDriveRequest(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    driver = models.ForeignKey(Driver, on_delete=models.CASCADE)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.driver} -> {self.vehicle}"


# ----------------------
# Payment Settings
# ----------------------

class PaymentSettings(models.Model):
    """Store payment configuration for the platform"""
    
    UPI_ID = models.CharField(max_length=100, blank=True, null=True, help_text="Your UPI ID for receiving payments")
    UPI_NAME = models.CharField(max_length=100, blank=True, null=True, help_text="Your name as per UPI")
    MERCHANT_NAME = models.CharField(max_length=100, blank=True, null=True, help_text="Merchant/Business name")
    
    # Payment modes enabled
    CASH_ENABLED = models.BooleanField(default=True)
    UPI_ENABLED = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Payment Settings - UPI: {self.UPI_ID}"
    
    class Meta:
        verbose_name_plural = "Payment Settings"


# ----------------------
# Booking Payment
# ----------------------

class BookingPayment(models.Model):
    """Track payment for individual booking"""
    
    PAYMENT_STATUS = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('FAILED', 'Failed'),
        ('REFUNDED', 'Refunded'),
    ]
    
    PAYMENT_MODE = [
        ('CASH', 'Cash'),
        ('UPI', 'UPI'),
    ]
    
    booking = models.OneToOneField('Booking', on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_mode = models.CharField(max_length=10, choices=PAYMENT_MODE)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='PENDING')
    
    # UPI specific fields
    upi_transaction_id = models.CharField(max_length=100, blank=True, null=True)
    upi_qr_code = models.TextField(blank=True, null=True, help_text="Base64 encoded QR code")
    upi_payment_link = models.URLField(blank=True, null=True)
    
    # Cash specific fields
    cash_received_by = models.CharField(max_length=100, blank=True, null=True)
    cash_received_date = models.DateTimeField(blank=True, null=True)
    
    payment_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Payment #{self.booking.id} - {self.payment_mode} - {self.status}"
    
    def generate_upi_qr(self):
        """Generate UPI QR code for this payment"""
        payment_settings = PaymentSettings.objects.first()
        if payment_settings and payment_settings.UPI_ID:
            upi_id = payment_settings.UPI_ID
            name = payment_settings.UPI_NAME or payment_settings.MERCHANT_NAME or "Transport Service"
            amount = float(self.amount)
            order_id = self.booking.id
            
            # Create UPI URL
            upi_url = f"upi://pay?pa={upi_id}&pn={quote(name)}&am={amount}&cu=INR&tn={quote(f'Payment for Booking #{order_id}')}"
            
            # Generate QR code
            qr = qrcode.QRCode(version=1, box_size=10, border=4)
            qr.add_data(upi_url)
            qr.make(fit=True)
            
            # Create QR code image
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Convert to base64
            buffer = BytesIO()
            img.save(buffer, format="PNG")
            qr_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            self.upi_qr_code = qr_base64
            self.upi_payment_link = upi_url
            return qr_base64
        return None


# ----------------------
# Traveler Booking
# ----------------------

class Booking(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]

    traveler = models.ForeignKey(Traveler, on_delete=models.CASCADE)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE)
    pickup_location = models.CharField(max_length=255)
    drop_location = models.CharField(max_length=255)
    journey_date = models.DateField()
    passengers = models.PositiveIntegerField()
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    booked_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Booking #{self.id}"
    
    def create_payment_record(self, payment_mode='CASH'):
        """Create payment record for this booking"""
        payment, created = BookingPayment.objects.get_or_create(
            booking=self,
            defaults={
                'amount': self.total_amount,
                'payment_mode': payment_mode,
                'status': 'PENDING'
            }
        )
        if payment_mode == 'UPI' and not payment.upi_qr_code:
            payment.generate_upi_qr()
        return payment


# ----------------------
# Ratings & Reviews
# ----------------------

class Review(models.Model):

    traveler = models.ForeignKey(Traveler, on_delete=models.CASCADE)
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, null=True, blank=True)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, null=True, blank=True)
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.rating} Stars"


# ----------------------
# Signals
# ----------------------

@receiver(post_save, sender=Booking)
def create_booking_payment(sender, instance, created, **kwargs):
    """Auto-create payment record when booking is created"""
    if created:
        instance.create_payment_record('CASH')

# Add these to your existing models.py

class DriverPayment(models.Model):
    """Track payments made to drivers for completed trips"""
    
    PAYMENT_STATUS = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
    
    PAYMENT_METHOD = [
        ('BANK_TRANSFER', 'Bank Transfer'),
        ('UPI', 'UPI'),
        ('CASH', 'Cash'),
        ('WALLET', 'Wallet'),
    ]
    
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, related_name='payments')
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='driver_payments')
    owner = models.ForeignKey(VehicleOwner, on_delete=models.CASCADE, related_name='driver_payments')
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='PENDING')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD, default='UPI')
    
    # Payment details
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    payment_date = models.DateTimeField(blank=True, null=True)
    
    # Driver's payment info
    driver_upi_id = models.CharField(max_length=100, blank=True, null=True)
    driver_bank_account = models.CharField(max_length=50, blank=True, null=True)
    driver_bank_ifsc = models.CharField(max_length=20, blank=True, null=True)
    
    # Owner who made the payment
    paid_by_owner = models.ForeignKey(VehicleOwner, on_delete=models.SET_NULL, null=True, related_name='payments_made')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"Payment to {self.driver.get_full_name()} - ₹{self.amount} - {self.status}"
    
    class Meta:
        ordering = ['-created_at']


class DriverPaymentRequest(models.Model):
    """When driver requests payment from owner"""
    
    REQUEST_STATUS = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('PAID', 'Paid'),
    ]
    
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, related_name='payment_requests')
    owner = models.ForeignKey(VehicleOwner, on_delete=models.CASCADE, related_name='payment_requests')
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='payment_requests')
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=REQUEST_STATUS, default='PENDING')
    
    # Request details
    message = models.TextField(blank=True, help_text="Additional notes from driver")
    response_message = models.TextField(blank=True, help_text="Response from owner")
    
    # Driver's payment info at request time
    driver_upi_id = models.CharField(max_length=100, blank=True, null=True)
    driver_bank_account = models.CharField(max_length=50, blank=True, null=True)
    driver_bank_ifsc = models.CharField(max_length=20, blank=True, null=True)
    driver_bank_name = models.CharField(max_length=100, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(blank=True, null=True)
    
    def __str__(self):
        return f"Payment Request #{self.id} - {self.driver.get_full_name()} - ₹{self.amount}"
    
    def approve(self):
        """Approve payment request"""
        self.status = 'APPROVED'
        self.save()
        
        # Create payment record
        payment = DriverPayment.objects.create(
            driver=self.driver,
            booking=self.booking,
            owner=self.owner,
            amount=self.amount,
            status='PROCESSING',
            driver_upi_id=self.driver_upi_id,
            driver_bank_account=self.driver_bank_account,
            driver_bank_ifsc=self.driver_bank_ifsc,
            paid_by_owner=self.owner,
            notes=f"Payment request #{self.id} approved"
        )
        return payment
    
    def reject(self, reason=""):
        """Reject payment request"""
        self.status = 'REJECTED'
        self.response_message = reason
        self.save()
    
    def mark_paid(self, transaction_id=None):
        """Mark as paid"""
        self.status = 'PAID'
        self.paid_at = timezone.now()
        if transaction_id:
            self.transaction_id = transaction_id
        self.save()
        
        # Update corresponding payment record
        payment = DriverPayment.objects.filter(
            driver=self.driver,
            booking=self.booking,
            amount=self.amount,
            status='PROCESSING'
        ).first()
        if payment:
            payment.status = 'COMPLETED'
            payment.transaction_id = transaction_id
            payment.payment_date = timezone.now()
            payment.save()


class OwnerPaymentRequest(models.Model):
    """When owner requests payment from driver (if driver pays owner)"""
    
    REQUEST_STATUS = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('PAID', 'Paid'),
    ]
    
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, related_name='owner_payment_requests')
    owner = models.ForeignKey(VehicleOwner, on_delete=models.CASCADE, related_name='owner_payment_requests')
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='owner_payment_requests')
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=REQUEST_STATUS, default='PENDING')
    
    message = models.TextField(blank=True)
    response_message = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(blank=True, null=True)
    
    def __str__(self):
        return f"Owner Payment Request #{self.id} - ₹{self.amount}"