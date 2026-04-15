from django.contrib import admin
from .models import Guest, Room, Reservation, HousekeepingLog, Loyalty, Staff

admin.site.register(Guest)
admin.site.register(Room)
admin.site.register(Reservation)
admin.site.register(HousekeepingLog)
admin.site.register(Loyalty)
admin.site.register(Staff)