from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import Sum, Count, Q, Avg
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group, Permission
from .models import Vehicle, Driver, Trip, Booking, Payment
from .models import CompanySettings, SystemLog, Invoice, Route, Expense, BookingRequest

import datetime
import json

@login_required
def dispatch_kiosk(request):
    """Main dashboard for Tendani Shuttle & Tours"""
    today = timezone.localdate()
    start_of_day = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.min.time()))
    end_of_day = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.max.time()))
    
    # Company Information
    company_info = {
        'name': 'Tendani Shuttle And Tours (Pty) Ltd',
        'location': 'Johannesburg, Gauteng',
        'services': ['Airport Transfers', 'Private Chauffeurs', 'Business Functions', 
                     'Social Functions', 'Point-to-Point Transport', 'Weekend Travel'],
    }
    
    # Today's trips (all types)
    trips_today = Trip.objects.filter(
        pickup_time__range=(start_of_day, end_of_day)
    ).order_by('pickup_time')
    
    # Stats
    active_vehicles = Vehicle.objects.filter(status='active').count()
    available_drivers = Driver.objects.filter(status='available').count()
    total_trips_today = trips_today.count()
    
    total_passengers_today = Booking.objects.filter(
        trip__in=trips_today, 
        status='confirmed'
    ).aggregate(total=Sum('passenger_count'))['total'] or 0
    
    # Revenue today
    revenue_today = Booking.objects.filter(
        trip__in=trips_today,
        payment_status='paid'
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Fleet overview with trip count
    fleet = Vehicle.objects.all().annotate(
        trip_count=Count('trips', filter=Q(trips__pickup_time__range=(start_of_day, end_of_day)))
    )
    
    # Drivers status
    drivers = Driver.objects.all()[:10]
    
    # Upcoming trips (next 7 days)
    next_week = today + datetime.timedelta(days=7)
    upcoming_trips = Trip.objects.filter(
        pickup_time__range=(timezone.now(), timezone.make_aware(timezone.datetime.combine(next_week, timezone.datetime.max.time())))
    ).order_by('pickup_time')[:15]
    
    # Recent bookings
    recent_bookings = Booking.objects.all().order_by('-booking_date')[:10]
    
    # Airport transfers today
    airport_transfers = Trip.objects.filter(
        trip_type='airport_transfer',
        pickup_time__range=(start_of_day, end_of_day)
    ).count()
    
    # Service breakdown
    service_breakdown = Trip.objects.filter(
        pickup_time__range=(start_of_day, end_of_day)
    ).values('trip_type').annotate(count=Count('id'))
    
    context = {
        'company_info': company_info,
        'trips_today': trips_today,
        'active_vehicles': active_vehicles,
        'available_drivers': available_drivers,
        'total_trips_today': total_trips_today,
        'total_passengers_today': total_passengers_today,
        'revenue_today': revenue_today,
        'fleet': fleet,
        'drivers': drivers,
        'today_date': today,
        'upcoming_trips': upcoming_trips,
        'recent_bookings': recent_bookings,
        'airport_transfers': airport_transfers,
        'service_breakdown': service_breakdown,
    }
    return render(request, 'dashboard/home.html', context)
@login_required
def settings_dashboard(request):
    """Main settings dashboard"""
    try:
        settings = CompanySettings.objects.first()
        if not settings:
            settings = CompanySettings.objects.create()
    except:
        settings = CompanySettings.objects.create()
    
    context = {
        'settings': settings,
    }
    return render(request, 'dashboard/settings/index.html', context)

@login_required
def settings_company(request):
    """Company information settings"""
    if request.method == 'POST':
        settings = CompanySettings.objects.first()
        if not settings:
            settings = CompanySettings.objects.create()
        
        # Update company info
        settings.company_name = request.POST.get('company_name', settings.company_name)
        settings.company_tagline = request.POST.get('company_tagline', settings.company_tagline)
        settings.company_email = request.POST.get('company_email', settings.company_email)
        settings.company_phone = request.POST.get('company_phone', settings.company_phone)
        settings.company_address = request.POST.get('company_address', settings.company_address)
        settings.company_website = request.POST.get('company_website', settings.company_website)
        settings.save()
        
        # Log the activity
        SystemLog.objects.create(
            user=request.user,
            action='Updated company settings',
            log_type='success',
            details=f'Updated company info by {request.user.username}'
        )
        
        messages.success(request, 'Company settings updated successfully!')
        return redirect('settings_company')
    
    settings = CompanySettings.objects.first()
    context = {
        'settings': settings,
        'active_tab': 'company'
    }
    return render(request, 'dashboard/settings/company.html', context)

@login_required
def settings_booking(request):
    """Booking settings"""
    if request.method == 'POST':
        settings = CompanySettings.objects.first()
        if not settings:
            settings = CompanySettings.objects.create()
        
        settings.booking_lead_time_hours = int(request.POST.get('booking_lead_time_hours', 2))
        settings.cancellation_policy_hours = int(request.POST.get('cancellation_policy_hours', 24))
        settings.max_passengers_per_booking = int(request.POST.get('max_passengers_per_booking', 20))
        settings.allow_online_bookings = request.POST.get('allow_online_bookings') == 'on'
        settings.require_driver_assignment = request.POST.get('require_driver_assignment') == 'on'
        settings.save()
        
        SystemLog.objects.create(
            user=request.user,
            action='Updated booking settings',
            log_type='success',
            details=f'Updated booking settings by {request.user.username}'
        )
        
        messages.success(request, 'Booking settings updated successfully!')
        return redirect('settings_booking')
    
    settings = CompanySettings.objects.first()
    context = {
        'settings': settings,
        'active_tab': 'booking'
    }
    return render(request, 'dashboard/settings/booking.html', context)

@login_required
def settings_pricing(request):
    """Pricing settings"""
    if request.method == 'POST':
        settings = CompanySettings.objects.first()
        if not settings:
            settings = CompanySettings.objects.create()
        
        settings.base_fare_per_km = float(request.POST.get('base_fare_per_km', 12.50))
        settings.airport_transfer_fixed_rate = float(request.POST.get('airport_transfer_fixed_rate', 550.00))
        settings.waiting_time_charge_per_minute = float(request.POST.get('waiting_time_charge_per_minute', 5.00))
        settings.save()
        
        SystemLog.objects.create(
            user=request.user,
            action='Updated pricing settings',
            log_type='success',
            details=f'Updated pricing settings by {request.user.username}'
        )
        
        messages.success(request, 'Pricing settings updated successfully!')
        return redirect('settings_pricing')
    
    settings = CompanySettings.objects.first()
    context = {
        'settings': settings,
        'active_tab': 'pricing'
    }
    return render(request, 'dashboard/settings/pricing.html', context)

@login_required
def settings_notifications(request):
    """Notification settings"""
    if request.method == 'POST':
        settings = CompanySettings.objects.first()
        if not settings:
            settings = CompanySettings.objects.create()
        
        settings.send_booking_confirmation = request.POST.get('send_booking_confirmation') == 'on'
        settings.send_trip_reminders = request.POST.get('send_trip_reminders') == 'on'
        settings.sms_notifications_enabled = request.POST.get('sms_notifications_enabled') == 'on'
        settings.email_notifications_enabled = request.POST.get('email_notifications_enabled') == 'on'
        settings.save()
        
        SystemLog.objects.create(
            user=request.user,
            action='Updated notification settings',
            log_type='success',
            details=f'Updated notification settings by {request.user.username}'
        )
        
        messages.success(request, 'Notification settings updated successfully!')
        return redirect('settings_notifications')
    
    settings = CompanySettings.objects.first()
    context = {
        'settings': settings,
        'active_tab': 'notifications'
    }
    return render(request, 'dashboard/settings/notifications.html', context)

@login_required
def settings_theme(request):
    """Theme settings"""
    if request.method == 'POST':
        settings = CompanySettings.objects.first()
        if not settings:
            settings = CompanySettings.objects.create()
        
        settings.primary_color = request.POST.get('primary_color', '#1a2a6c')
        settings.secondary_color = request.POST.get('secondary_color', '#b21f1f')
        settings.accent_color = request.POST.get('accent_color', '#fdbb2d')
        settings.save()
        
        SystemLog.objects.create(
            user=request.user,
            action='Updated theme settings',
            log_type='success',
            details=f'Updated theme settings by {request.user.username}'
        )
        
        messages.success(request, 'Theme settings updated successfully!')
        return redirect('settings_theme')
    
    settings = CompanySettings.objects.first()
    context = {
        'settings': settings,
        'active_tab': 'theme'
    }
    return render(request, 'dashboard/settings/theme.html', context)

@login_required
def settings_system(request):
    """System settings"""
    if request.method == 'POST':
        settings = CompanySettings.objects.first()
        if not settings:
            settings = CompanySettings.objects.create()
        
        settings.maintenance_mode = request.POST.get('maintenance_mode') == 'on'
        settings.business_hours_start = request.POST.get('business_hours_start', '06:00')
        settings.business_hours_end = request.POST.get('business_hours_end', '22:00')
        settings.days_of_operation = request.POST.get('days_of_operation', 'Mon-Sun')
        settings.save()
        
        SystemLog.objects.create(
            user=request.user,
            action='Updated system settings',
            log_type='success',
            details=f'Updated system settings by {request.user.username}'
        )
        
        messages.success(request, 'System settings updated successfully!')
        return redirect('settings_system')
    
    settings = CompanySettings.objects.first()
    context = {
        'settings': settings,
        'active_tab': 'system'
    }
    return render(request, 'dashboard/settings/system.html', context)

@login_required
def settings_logs(request):
    """View system logs"""
    logs = SystemLog.objects.all().order_by('-created_at')[:100]
    context = {
        'logs': logs,
        'active_tab': 'logs'
    }
    return render(request, 'dashboard/settings/logs.html', context)

@login_required
def clear_logs(request):
    """Clear all system logs"""
    if request.method == 'POST':
        SystemLog.objects.all().delete()
        messages.success(request, 'All logs cleared!')
    return redirect('settings_logs')

@login_required
def save_theme_ajax(request):
    """Save theme settings via AJAX"""
    if request.method == 'POST':
        data = json.loads(request.body)
        settings = CompanySettings.objects.first()
        if not settings:
            settings = CompanySettings.objects.create()
        
        if 'primary_color' in data:
            settings.primary_color = data['primary_color']
        if 'secondary_color' in data:
            settings.secondary_color = data['secondary_color']
        if 'accent_color' in data:
            settings.accent_color = data['accent_color']
        
        settings.save()
        return JsonResponse({'success': True})
    return JsonResponse({'error': 'Invalid request'}, status=400)

@login_required
def add_trip(request):
    """Add a new trip"""
    if request.method == 'POST':
        vehicle_id = request.POST.get('vehicle')
        driver_id = request.POST.get('driver')
        trip_type = request.POST.get('trip_type')
        pickup_location = request.POST.get('pickup_location')
        dropoff_location = request.POST.get('dropoff_location')
        pickup_time = request.POST.get('pickup_time')
        dropoff_time = request.POST.get('dropoff_time')
        fare_amount = request.POST.get('fare_amount', 0)
        notes = request.POST.get('notes', '')
        
        vehicle = get_object_or_404(Vehicle, id=vehicle_id)
        driver = None
        if driver_id:
            driver = get_object_or_404(Driver, id=driver_id)
        
        trip = Trip.objects.create(
            vehicle=vehicle,
            driver=driver,
            trip_type=trip_type,
            pickup_location=pickup_location,
            dropoff_location=dropoff_location,
            pickup_time=pickup_time,
            dropoff_time=dropoff_time,
            fare_amount=fare_amount,
            notes=notes,
            status='scheduled'
        )
        
        messages.success(request, f'Trip from {pickup_location} to {dropoff_location} scheduled successfully!')
        return redirect('home')
    
    vehicles = Vehicle.objects.filter(status='active')
    drivers = Driver.objects.filter(status='available')
    return render(request, 'dashboard/add_trip.html', {
        'vehicles': vehicles,
        'drivers': drivers,
        'trip_types': Trip.TRIP_TYPES,
    })

@login_required
def add_vehicle(request):
    """Add a new vehicle"""
    if request.method == 'POST':
        vehicle_number = request.POST.get('vehicle_number')
        name = request.POST.get('name')
        vehicle_type = request.POST.get('vehicle_type')
        capacity = request.POST.get('capacity')
        status = request.POST.get('status', 'active')
        
        vehicle = Vehicle.objects.create(
            vehicle_number=vehicle_number,
            name=name,
            vehicle_type=vehicle_type,
            capacity=capacity,
            status=status
        )
        
        messages.success(request, f'Vehicle {name} added to fleet!')
        return redirect('home')
    
    return render(request, 'dashboard/add_vehicle.html', {
        'vehicle_types': Vehicle.VEHICLE_TYPES,
    })

@login_required
def add_driver(request):
    """Add a new driver"""
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        email = request.POST.get('email')
        license_number = request.POST.get('license_number')
        
        driver = Driver.objects.create(
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            email=email,
            license_number=license_number,
            status='available'
        )
        
        messages.success(request, f'Driver {first_name} {last_name} added successfully!')
        return redirect('home')
    
    return render(request, 'dashboard/add_driver.html')

@login_required
def create_booking(request):
    trips = Trip.objects.filter(
        status__in=['scheduled', 'pending'],
        pickup_time__gte=timezone.now()
    ).order_by('pickup_time')

    if request.method == 'POST':
        trip_id = request.POST.get('trip')
        customer_name = request.POST.get('customer_name', '').strip()
        customer_email = request.POST.get('customer_email', '').strip()
        customer_phone = request.POST.get('customer_phone', '').strip()
        passenger_count = request.POST.get('passenger_count', '1')
        special_requirements = request.POST.get(
            'special_requirements', ''
        ).strip()

        # Basic validation
        if not trip_id:
            messages.error(request, "Please select a trip.")
            return redirect('create_booking')

        if not customer_name:
            messages.error(request, "Please enter the customer's name.")
            return redirect('create_booking')

        if not customer_phone:
            messages.error(request, "Please enter the customer's phone number.")
            return redirect('create_booking')

        try:
            passenger_count = int(passenger_count)
        except ValueError:
            messages.error(request, "Passenger count must be a number.")
            return redirect('create_booking')

        if passenger_count < 1:
            messages.error(request, "At least one passenger is required.")
            return redirect('create_booking')

        # Get selected trip
        trip = get_object_or_404(Trip, id=trip_id)

        # Check that the trip is still bookable
        if trip.status not in ['scheduled', 'pending']:
            messages.error(
                request,
                "This trip is no longer available for booking."
            )
            return redirect('create_booking')

        # Check vehicle capacity
        if passenger_count > trip.vehicle.capacity:
            messages.error(
                request,
                f"This vehicle can only carry "
                f"{trip.vehicle.capacity} passengers."
            )
            return redirect('create_booking')

        # Calculate total
        total_amount = trip.fare_amount * passenger_count

        # Create booking
        booking = Booking.objects.create(
            trip=trip,
            customer_name=customer_name,
            customer_email=customer_email,
            customer_phone=customer_phone,
            passenger_count=passenger_count,
            special_requirements=special_requirements,
            status='pending',
            payment_status='pending',
            total_amount=total_amount,
        )

        messages.success(
            request,
            f"Booking #{booking.id} created successfully!"
        )

        return redirect('bookings')

    context = {
        'trips': trips,
    }

    return render(request, 'dashboard/create_booking.html', context)

@login_required
def get_dashboard_stats(request):
    """Get real-time dashboard stats via AJAX"""
    today = timezone.localdate()
    start_of_day = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.min.time()))
    end_of_day = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.max.time()))
    
    trips_today = Trip.objects.filter(
        pickup_time__range=(start_of_day, end_of_day)
    )
    
    data = {
        'active_vehicles': Vehicle.objects.filter(status='active').count(),
        'available_drivers': Driver.objects.filter(status='available').count(),
        'total_trips': trips_today.count(),
        'total_passengers': Booking.objects.filter(
            trip__in=trips_today, 
            status='confirmed'
        ).aggregate(total=Sum('passenger_count'))['total'] or 0,
        'revenue_today': Booking.objects.filter(
            trip__in=trips_today,
            payment_status='paid'
        ).aggregate(total=Sum('total_amount'))['total'] or 0,
        'pending_bookings': Booking.objects.filter(status='pending').count(),
    }
    return JsonResponse(data)

@login_required
def get_trip_details(request, trip_id):
    """Get trip details for modal view"""
    trip = get_object_or_404(Trip, id=trip_id)
    
    data = {
        'id': trip.id,
        'trip_type': trip.get_trip_type_display(),
        'pickup_location': trip.pickup_location,
        'dropoff_location': trip.dropoff_location,
        'pickup_time': trip.pickup_time.strftime('%Y-%m-%d %H:%M'),
        'dropoff_time': trip.dropoff_time.strftime('%Y-%m-%d %H:%M'),
        'status': trip.status,
        'vehicle': trip.vehicle.name,
        'driver': trip.driver.first_name + ' ' + trip.driver.last_name if trip.driver else 'Not Assigned',
        'fare_amount': str(trip.fare_amount),
        'booked_seats': trip.bookings.filter(status='confirmed').aggregate(total=Sum('passenger_count'))['total'] or 0,
        'notes': trip.notes or 'No notes',
    }
    return JsonResponse(data)

@login_required
def update_trip_status(request, trip_id):
    """Update trip status via AJAX"""
    if request.method == 'POST':
        status = request.POST.get('status')
        trip = get_object_or_404(Trip, id=trip_id)
        trip.status = status
        trip.save()
        
        return JsonResponse({'success': True, 'status': status, 'message': 'Trip status updated!'})
    return JsonResponse({'error': 'Invalid request'}, status=400)

@login_required
def bookings(request):
    bookings = Booking.objects.select_related(
        'trip',
        'trip__vehicle',
        'trip__driver'
    ).order_by('-booking_date')

    return render(
        request,
        'dashboard/bookings.html',
        {'bookings': bookings}
    )
@login_required
def trips(request):
    trips = Trip.objects.select_related(
        'vehicle',
        'driver'
    ).order_by('-pickup_time')

    return render(
        request,
        'dashboard/trips.html',
        {'trips': trips}
    )

@login_required
def dispatch(request):
    trips = Trip.objects.filter(
        status__in=['scheduled', 'in_progress']
    ).select_related('vehicle', 'driver').order_by('pickup_time')

    return render(
        request,
        'dashboard/dispatch.html',
        {'trips': trips}
    )
@login_required
def payments(request):
    payments = Payment.objects.select_related('booking').order_by('-payment_date')

    return render(
        request,
        'dashboard/payments.html',
        {'payments': payments}
    )

@login_required
def add_payment(request):
    if request.method == 'POST':
        booking_id = request.POST.get('booking')
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        transaction_id = request.POST.get('transaction_id', '')
        notes = request.POST.get('notes', '')

        booking = get_object_or_404(Booking, id=booking_id)

        Payment.objects.create(
            booking=booking,
            amount=amount,
            payment_method=payment_method,
            transaction_id=transaction_id,
            notes=notes
        )

        messages.success(request, f'Payment of R{amount} recorded for {booking.customer_name}.')
        return redirect('payments')

    bookings = Booking.objects.order_by('-booking_date')
    return render(
        request,
        'dashboard/add_payment.html',
        {
            'bookings': bookings,
            'payment_methods': Payment.PAYMENT_METHODS,
        }
    )
@login_required
def invoices(request):
    invoices = Invoice.objects.select_related('booking').order_by('-issue_date')

    return render(
        request,
        'dashboard/invoices.html',
        {'invoices': invoices}
    )


@login_required
def add_invoice(request):
    if request.method == 'POST':
        booking_id = request.POST.get('booking')
        invoice_number = request.POST.get('invoice_number')
        due_date = request.POST.get('due_date')
        amount = request.POST.get('amount')
        status = request.POST.get('status', 'unpaid')
        notes = request.POST.get('notes', '')

        booking = get_object_or_404(Booking, id=booking_id)

        Invoice.objects.create(
            booking=booking,
            invoice_number=invoice_number,
            due_date=due_date,
            amount=amount,
            status=status,
            notes=notes
        )

        messages.success(request, f'Invoice {invoice_number} created for {booking.customer_name}.')
        return redirect('invoices')

    bookings = Booking.objects.order_by('-booking_date')
    return render(
        request,
        'dashboard/add_invoice.html',
        {
            'bookings': bookings,
            'statuses': Invoice.INVOICE_STATUS,
        }
    )
@login_required
def customers(request):
    customers = Booking.objects.values(
        'customer_name', 'customer_email', 'customer_phone'
    ).annotate(
        booking_count=Count('id'),
        total_spent=Sum('total_amount')
    ).order_by('customer_name')

    return render(
        request,
        'dashboard/customers.html',
        {'customers': customers}
    )

@login_required
def drivers(request):
    drivers = Driver.objects.select_related('assigned_vehicle').order_by('first_name')

    return render(
        request,
        'dashboard/drivers.html',
        {'drivers': drivers}
    )

@login_required
def vehicles(request):
    vehicles = Vehicle.objects.order_by('vehicle_number')

    return render(
        request,
        'dashboard/vehicles.html',
        {'vehicles': vehicles}
    )
@login_required
def routes(request):
    routes = Route.objects.order_by('name')

    return render(
        request,
        'dashboard/routes.html',
        {'routes': routes}
    )


@login_required
def add_route(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        pickup_location = request.POST.get('pickup_location')
        dropoff_location = request.POST.get('dropoff_location')
        distance_km = request.POST.get('distance_km') or None
        base_fare = request.POST.get('base_fare', 0)
        status = request.POST.get('status', 'active')

        Route.objects.create(
            name=name,
            pickup_location=pickup_location,
            dropoff_location=dropoff_location,
            distance_km=distance_km,
            base_fare=base_fare,
            status=status
        )

        messages.success(request, f'Route "{name}" created successfully!')
        return redirect('routes')

    return render(request, 'dashboard/add_route.html')

@login_required
def expenses(request):
    expenses = Expense.objects.select_related('vehicle', 'driver').order_by('-expense_date')
    total_expenses = expenses.aggregate(total=Sum('amount'))['total'] or 0

    return render(
        request,
        'dashboard/expenses.html',
        {'expenses': expenses, 'total_expenses': total_expenses}
    )


@login_required
def add_expense(request):
    if request.method == 'POST':
        category = request.POST.get('category')
        vehicle_id = request.POST.get('vehicle') or None
        driver_id = request.POST.get('driver') or None
        amount = request.POST.get('amount')
        expense_date = request.POST.get('expense_date')
        description = request.POST.get('description', '')
        notes = request.POST.get('notes', '')

        Expense.objects.create(
            category=category,
            vehicle_id=vehicle_id,
            driver_id=driver_id,
            amount=amount,
            expense_date=expense_date,
            description=description,
            notes=notes
        )

        messages.success(request, f'Expense of R{amount} recorded.')
        return redirect('expenses')

    return render(request, 'dashboard/add_expense.html', {
        'categories': Expense.EXPENSE_CATEGORIES,
        'vehicles': Vehicle.objects.all(),
        'drivers': Driver.objects.all(),
    })

@login_required
def users(request):
    all_users = User.objects.all().order_by('username')

    return render(
        request,
        'dashboard/users.html',
        {'users': all_users}
    )


@login_required
def add_user(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'User "{user.username}" created successfully!')
            return redirect('users')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserCreationForm()

    return render(request, 'dashboard/add_user.html', {'form': form})

@login_required
def roles(request):
    groups = Group.objects.all().order_by('name')

    return render(
        request,
        'dashboard/roles.html',
        {'groups': groups}
    )


@login_required
def add_role(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        permission_ids = request.POST.getlist('permissions')

        group = Group.objects.create(name=name)
        group.permissions.set(permission_ids)

        messages.success(request, f'Role "{name}" created successfully!')
        return redirect('roles')

    permissions = Permission.objects.select_related('content_type').filter(
        content_type__app_label='dashboard'
    ).order_by('content_type__model', 'codename')

    return render(request, 'dashboard/add_role.html', {'permissions': permissions})

@login_required
def reports(request):
    total_revenue = Payment.objects.aggregate(total=Sum('amount'))['total'] or 0
    total_expenses = Expense.objects.aggregate(total=Sum('amount'))['total'] or 0
    net_profit = total_revenue - total_expenses

    total_trips = Trip.objects.count()
    total_bookings = Booking.objects.count()

    trips_by_status = Trip.objects.values('status').annotate(count=Count('id')).order_by('status')
    bookings_by_status = Booking.objects.values('status').annotate(count=Count('id')).order_by('status')
    expenses_by_category = Expense.objects.values('category').annotate(total=Sum('amount')).order_by('-total')

    context = {
        'total_revenue': total_revenue,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
        'total_trips': total_trips,
        'total_bookings': total_bookings,
        'trips_by_status': trips_by_status,
        'bookings_by_status': bookings_by_status,
        'expenses_by_category': expenses_by_category,
    }

    return render(request, 'dashboard/reports.html', context)

def public_home(request):
    return render(request, 'public/home.html')


def public_book(request):
    if request.method == 'POST':
        BookingRequest.objects.create(
            customer_name=request.POST.get('customer_name'),
            customer_email=request.POST.get('customer_email'),
            customer_phone=request.POST.get('customer_phone'),
            pickup_location=request.POST.get('pickup_location'),
            dropoff_location=request.POST.get('dropoff_location'),
            preferred_date=request.POST.get('preferred_date'),
            passenger_count=request.POST.get('passenger_count', 1),
            message=request.POST.get('message', ''),
        )
        messages.success(request, "Your booking is confirmed! Our team will contact you shortly with trip details.")
        return redirect('public_book')

    return render(request, 'public/book.html')


@login_required
def booking_requests(request):
    requests_list = BookingRequest.objects.all().order_by('-created_at')
    return render(request, 'dashboard/booking_requests.html', {'requests': requests_list})

@login_required
def invoice_detail(request, invoice_id):
    invoice = get_object_or_404(Invoice, id=invoice_id)
    return render(request, 'dashboard/invoice_detail.html', {'invoice': invoice})