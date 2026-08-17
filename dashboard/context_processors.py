from .models import Booking

def sidebar_counts(request):
    if request.user.is_authenticated:
        return {'total_bookings_count': Booking.objects.count()}
    return {}