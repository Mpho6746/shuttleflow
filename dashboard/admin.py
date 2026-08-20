from django.contrib import admin
from .models import Vehicle, Driver, Trip, Booking, Payment, CompanySettings, SystemLog, Invoice, Route, Expense, BookingRequest

admin.site.register(Vehicle)
admin.site.register(Driver)
admin.site.register(Trip)
admin.site.register(Booking)
admin.site.register(Payment)
admin.site.register(CompanySettings)
admin.site.register(SystemLog)
admin.site.register(Invoice)
admin.site.register(Route)
admin.site.register(Expense)
admin.site.register(BookingRequest)