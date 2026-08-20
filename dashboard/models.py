from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Vehicle(models.Model):
    """Model for vehicles in the fleet"""
    VEHICLE_STATUS = [
        ('active', 'Active'),
        ('maintenance', 'Under Maintenance'),
        ('inactive', 'Inactive'),
        ('on_trip', 'On Trip'),
    ]
    
    VEHICLE_TYPES = [
        ('sedan', 'Sedan'),
        ('suv', 'SUV'),
        ('minibus', 'Minibus'),
        ('coach', 'Coach Bus'),
        ('limo', 'Limo'),
    ]
    
    vehicle_number = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_TYPES, default='sedan')
    capacity = models.IntegerField(help_text="Number of passengers")
    status = models.CharField(max_length=20, choices=VEHICLE_STATUS, default='active')
    image = models.ImageField(upload_to='vehicles/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} ({self.vehicle_number})"

class Driver(models.Model):
    """Model for drivers"""
    DRIVER_STATUS = [
        ('available', 'Available'),
        ('on_trip', 'On Trip'),
        ('off_duty', 'Off Duty'),
        ('on_leave', 'On Leave'),
    ]
    
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    license_number = models.CharField(max_length=50, unique=True)
    assigned_vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name='drivers')
    status = models.CharField(max_length=20, choices=DRIVER_STATUS, default='available')
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    hire_date = models.DateField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class Trip(models.Model):
    """Model for trips/routes"""
    TRIP_TYPES = [
        ('airport_transfer', 'Airport Transfer'),
        ('private_chauffeur', 'Private Chauffeur'),
        ('business_function', 'Business Function'),
        ('social_function', 'Social Function'),
        ('point_to_point', 'Point-to-Point Transport'),
        ('weekend_travel', 'Weekend Travel'),
        ('custom', 'Custom'),
    ]
    
    TRIP_STATUS = [
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('pending', 'Pending'),
    ]
    
    trip_type = models.CharField(max_length=30, choices=TRIP_TYPES, default='custom')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='trips')
    driver = models.ForeignKey(Driver, on_delete=models.SET_NULL, null=True, blank=True, related_name='trips')
    pickup_location = models.CharField(max_length=300)
    dropoff_location = models.CharField(max_length=300)
    pickup_time = models.DateTimeField()
    dropoff_time = models.DateTimeField()
    estimated_duration = models.DurationField(blank=True, null=True)
    distance_km = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    fare_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(max_length=20, choices=TRIP_STATUS, default='scheduled')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.pickup_location} → {self.dropoff_location} ({self.pickup_time})"

class Booking(models.Model):
    """Model for customer bookings"""
    BOOKING_STATUS = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('partial', 'Partial'),
        ('refunded', 'Refunded'),
    ]
    
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='bookings')
    customer_name = models.CharField(max_length=200)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=15)
    passenger_count = models.IntegerField(default=1)
    special_requirements = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=BOOKING_STATUS, default='pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    booking_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Booking for {self.customer_name} - {self.trip.pickup_location}"

class Payment(models.Model):
    """Model for payments"""
    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('online', 'Online'),
        ('bank_transfer', 'Bank Transfer'),
    ]
    
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    payment_date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"Payment for {self.booking.customer_name} - {self.amount}"
    
    # Add these models to your existing models.py file

class CompanySettings(models.Model):
    """Company-wide settings for Tendani Shuttle & Tours"""
    
    # Company Information
    company_name = models.CharField(max_length=200, default='Tendani Shuttle And Tours (Pty) Ltd')
    company_tagline = models.CharField(max_length=200, blank=True, default='Your Trusted Transport Partner')
    company_email = models.EmailField(default='info@tendanishuttle.co.za')
    company_phone = models.CharField(max_length=20, default='+27 82 123 4567')
    company_address = models.TextField(default='Johannesburg, Gauteng, South Africa')
    company_website = models.URLField(blank=True, default='www.tendanishuttle.co.za')
    company_logo = models.ImageField(upload_to='company/', blank=True, null=True)
    
    # Business Hours
    business_hours_start = models.TimeField(default='06:00')
    business_hours_end = models.TimeField(default='22:00')
    days_of_operation = models.CharField(max_length=100, default='Mon-Sun')
    
    # Booking Settings
    booking_lead_time_hours = models.IntegerField(default=2, help_text="Minimum hours before trip for booking")
    cancellation_policy_hours = models.IntegerField(default=24, help_text="Hours before trip for free cancellation")
    max_passengers_per_booking = models.IntegerField(default=20)
    
    # Pricing Settings
    base_fare_per_km = models.DecimalField(max_digits=10, decimal_places=2, default=12.50)
    airport_transfer_fixed_rate = models.DecimalField(max_digits=10, decimal_places=2, default=550.00)
    waiting_time_charge_per_minute = models.DecimalField(max_digits=10, decimal_places=2, default=5.00)
    
    # Notification Settings
    send_booking_confirmation = models.BooleanField(default=True)
    send_trip_reminders = models.BooleanField(default=True)
    sms_notifications_enabled = models.BooleanField(default=True)
    email_notifications_enabled = models.BooleanField(default=True)
    
    # System Settings
    maintenance_mode = models.BooleanField(default=False)
    allow_online_bookings = models.BooleanField(default=True)
    require_driver_assignment = models.BooleanField(default=True)
    
    # Theme Settings
    primary_color = models.CharField(max_length=7, default='#1a2a6c')
    secondary_color = models.CharField(max_length=7, default='#b21f1f')
    accent_color = models.CharField(max_length=7, default='#fdbb2d')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Settings - {self.company_name}"
    
    class Meta:
        verbose_name_plural = "Company Settings"

class SystemLog(models.Model):
    """System activity log"""
    
    LOG_TYPES = [
        ('info', 'Information'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('success', 'Success'),
        ('debug', 'Debug'),
    ]
    
    user = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=200)
    log_type = models.CharField(max_length=20, choices=LOG_TYPES, default='info')
    details = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
def __str__(self):
        return f"{self.log_type}: {self.action} - {self.created_at}"


class Invoice(models.Model):
    """Model for customer invoices"""
    INVOICE_STATUS = [
        ('unpaid', 'Unpaid'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    ]

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='invoices')
    invoice_number = models.CharField(max_length=50, unique=True)
    issue_date = models.DateField(auto_now_add=True)
    due_date = models.DateField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=INVOICE_STATUS, default='unpaid')
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Invoice {self.invoice_number} - {self.booking.customer_name}"

class Route(models.Model):
    """Model for reusable named routes"""
    ROUTE_STATUS = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]

    name = models.CharField(max_length=200)
    pickup_location = models.CharField(max_length=300)
    dropoff_location = models.CharField(max_length=300)
    distance_km = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    estimated_duration = models.DurationField(blank=True, null=True)
    base_fare = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(max_length=20, choices=ROUTE_STATUS, default='active')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.pickup_location} → {self.dropoff_location})"

class Expense(models.Model):
    """Model for business expenses"""
    EXPENSE_CATEGORIES = [
        ('fuel', 'Fuel'),
        ('toll', 'Toll'),
        ('maintenance', 'Maintenance'),
        ('driver_allowance', 'Driver Allowance'),
        ('vendor_payout', 'Vendor Payout'),
        ('other', 'Other'),
    ]

    category = models.CharField(max_length=30, choices=EXPENSE_CATEGORIES)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name='expenses')
    driver = models.ForeignKey(Driver, on_delete=models.SET_NULL, null=True, blank=True, related_name='expenses')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    expense_date = models.DateField()
    description = models.CharField(max_length=300, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_category_display()} - R{self.amount} ({self.expense_date})"

class BookingRequest(models.Model):
    """Public booking inquiries submitted via the website"""
    REQUEST_STATUS = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('converted', 'Converted to Booking'),
        ('cancelled', 'Cancelled'),
    ]

    customer_name = models.CharField(max_length=200)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=15)
    pickup_location = models.CharField(max_length=300)
    dropoff_location = models.CharField(max_length=300)
    preferred_date = models.DateField()
    passenger_count = models.IntegerField(default=1)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=REQUEST_STATUS, default='new')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.customer_name} - {self.pickup_location} to {self.dropoff_location}"