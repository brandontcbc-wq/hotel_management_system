from django.db import models


# 1. Guest Registration & Profile Management
class Guest(models.Model):
    guest_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)
    date_of_birth = models.DateField(null=True, blank=True)
    passport_id_number = models.CharField(max_length=50)
    preference_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


# 2. Room Booking
class Room(models.Model):
    room_id = models.AutoField(primary_key=True)
    room_number = models.CharField(max_length=10)
    floor = models.IntegerField()
    room_type = models.CharField(max_length=50)
    type_description = models.TextField()
    max_occupancy = models.IntegerField()
    base_rate = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)


# 3. Check-In / Check-Out Management
class Reservation(models.Model):
    reservation_id = models.AutoField(primary_key=True)
    guest = models.ForeignKey(Guest, on_delete=models.CASCADE)
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    check_in_date = models.DateField()
    check_out_date = models.DateField()
    rooms_available = models.IntegerField()
    status = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)


# 4. Housekeeping & Room Status Tracking
class HousekeepingLog(models.Model):
    log_id = models.AutoField(primary_key=True)
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    employee_id = models.IntegerField()
    room_status = models.CharField(max_length=50)
    issue_description = models.TextField(blank=True)
    cleaned_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)


# 5. Loyalty & Rewards Program
class Loyalty(models.Model):
    loyalty_id = models.AutoField(primary_key=True)
    guest = models.ForeignKey(Guest, on_delete=models.CASCADE)
    point_balance = models.IntegerField()
    tier_level = models.CharField(max_length=50)
    transaction_type = models.CharField(max_length=50)
    points_earned = models.IntegerField(default=0)
    points_redeemed = models.IntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)


# 6. Staff & Role Management
class Staff(models.Model):
    account_id = models.AutoField(primary_key=True)
    employee_id = models.IntegerField()
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    department = models.CharField(max_length=100)
    role = models.CharField(max_length=100)
    permissions = models.TextField()
    username = models.CharField(max_length=100)
    password_hash = models.CharField(max_length=255)
    action_performed = models.TextField(blank=True)
    action_timestamp = models.DateTimeField(null=True, blank=True)

