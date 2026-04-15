from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth.hashers import make_password
from .models import Guest, Room, Reservation, HousekeepingLog, Loyalty, Staff
import random
import re


def parse_id(value, prefix=''):
    """Safely extract a numeric ID from a string like 'G-10042', 'R-304', or just '42'."""
    if not value:
        return None
    value = str(value).strip()
    if prefix:
        value = value.replace(prefix, '')
    value = re.sub(r'[^0-9]', '', value)
    return int(value) if value else None


def home(request):
    context = {}

    if request.method == 'POST':
        form_type = request.POST.get('form_type')

        # ── 1. GUEST REGISTRATION ──────────────────────────────────────────
        if form_type == 'guest':
            first_name         = request.POST.get('First_Name', '').strip()
            last_name          = request.POST.get('Last_Name', '').strip()
            email              = request.POST.get('Email', '').strip()
            phone_number       = request.POST.get('Phone_Number', '').strip()
            date_of_birth      = request.POST.get('Date_of_Birth') or None
            passport_id_number = request.POST.get('Passport_ID_Number', '').strip()
            preference_notes   = request.POST.get('Preference_Notes', '').strip()
            pref_options       = request.POST.getlist('preference_options')

            if pref_options:
                pref_string = ', '.join(pref_options)
                preference_notes = (pref_string + '; ' + preference_notes) if preference_notes else pref_string

            if not first_name or not last_name or not email:
                messages.error(request, 'First name, last name and email are required.')
                return render(request, 'index.html', {'active_tab': 'registration'})

            guest = Guest.objects.create(
                first_name         = first_name,
                last_name          = last_name,
                email              = email,
                phone_number       = phone_number,
                date_of_birth      = date_of_birth,
                passport_id_number = passport_id_number,
                preference_notes   = preference_notes,
            )
            context = {
                'active_tab'     : 'registration',
                'saved_guest_id' : guest.guest_id,
                'saved_created_at': guest.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'success_message': f'Guest {first_name} {last_name} registered. Guest ID: G-{guest.guest_id}',
            }
            return render(request, 'index.html', context)

        # ── 2. ROOM BOOKING ────────────────────────────────────────────────
        elif form_type == 'reservation':
            guest_id_raw    = request.POST.get('Guest_ID', '').strip()
            check_in_date   = request.POST.get('Check_In_Date', '').strip()
            check_out_date  = request.POST.get('Check_Out_Date', '').strip()
            rooms_available = request.POST.get('Rooms_Available', '0').strip() or '0'
            status          = request.POST.get('Status', 'pending').strip()
            room_type       = request.POST.get('Room_Type', '').strip()
            room_number     = request.POST.get('Room_Number', '').strip()
            floor           = request.POST.get('Floor', '1').strip() or '1'
            base_rate       = request.POST.get('Base_Rate', '0').strip() or '0'
            type_description= request.POST.get('Type_Description', '').strip()
            is_active       = request.POST.get('Is_Active', 'true').lower() == 'true'
            max_occupancy   = request.POST.get('Max_Occupancy', '1').strip() or '1'

            if not guest_id_raw or not check_in_date or not check_out_date or not room_type:
                messages.error(request, 'Guest ID, check-in/out dates and room type are required.')
                return render(request, 'index.html', {'active_tab': 'booking'})

            guest_pk = parse_id(guest_id_raw)
            if not guest_pk:
                messages.error(request, f'Invalid Guest ID: {guest_id_raw}. Use the numeric ID shown after registration.')
                return render(request, 'index.html', {'active_tab': 'booking'})

            try:
                guest = Guest.objects.get(pk=guest_pk)
            except Guest.DoesNotExist:
                messages.error(request, f'No guest found with ID {guest_pk}.')
                return render(request, 'index.html', {'active_tab': 'booking'})

            # Get or create room
            room, _ = Room.objects.get_or_create(
                room_number = room_number,
                defaults = {
                    'floor'           : int(floor),
                    'room_type'       : room_type,
                    'type_description': type_description,
                    'max_occupancy'   : int(max_occupancy),
                    'base_rate'       : float(base_rate),
                    'is_active'       : is_active,
                }
            )

            reservation = Reservation.objects.create(
                guest           = guest,
                room            = room,
                check_in_date   = check_in_date,
                check_out_date  = check_out_date,
                rooms_available = int(rooms_available),
                status          = status,
            )
            context = {
                'active_tab'          : 'booking',
                'saved_reservation_id': reservation.reservation_id,
                'saved_room_id'       : room.room_id,
                'saved_res_created_at': reservation.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'success_message'     : f'Reservation RES-{reservation.reservation_id} confirmed for Guest {guest_pk}.',
            }
            return render(request, 'index.html', context)

        # ── 3. CHECK-IN / CHECK-OUT ────────────────────────────────────────
        elif form_type == 'checkin':
            checkin_action  = request.POST.get('checkin_action', '').strip()
            reservation_raw = request.POST.get('Reservation_ID', '').strip()
            guest_raw       = request.POST.get('Guest_ID', '').strip()
            room_raw        = request.POST.get('Room_ID', '').strip()
            check_in_date   = request.POST.get('Check_In_Date', '').strip()
            check_out_date  = request.POST.get('Check_Out_Date', '').strip()
            rooms_available = request.POST.get('Rooms_Available', '').strip()
            status          = request.POST.get('Status', '').strip()
            payment_method  = request.POST.get('payment_method', '').strip()
            payment_ref     = request.POST.get('payment_reference', '').strip()
            pay_notes       = request.POST.get('payment_notes', '').strip()
            nightly_rate    = request.POST.get('nightly_rate', '0').strip() or '0'
            nights          = request.POST.get('number_of_nights', '1').strip() or '1'
            tax_rate        = request.POST.get('tax_rate', '13').strip() or '13'
            extra_charges   = request.POST.get('additional_charges', '0').strip() or '0'

            res_pk = parse_id(reservation_raw)
            if not res_pk:
                messages.error(request, 'Valid Reservation ID is required. Look up the reservation first.')
                return render(request, 'index.html', {'active_tab': 'checkinout'})

            try:
                reservation = Reservation.objects.get(pk=res_pk)
            except Reservation.DoesNotExist:
                messages.error(request, f'Reservation {res_pk} not found.')
                return render(request, 'index.html', {'active_tab': 'checkinout'})

            # Update dates if provided
            if check_in_date:
                reservation.check_in_date = check_in_date
            if check_out_date:
                reservation.check_out_date = check_out_date
            if rooms_available:
                reservation.rooms_available = int(rooms_available)

            # Assign room if provided
            room_pk = parse_id(room_raw)
            if room_pk:
                try:
                    reservation.room = Room.objects.get(pk=room_pk)
                except Room.DoesNotExist:
                    pass

            # Set status based on action
            if checkin_action == 'check_in':
                reservation.status = 'checked_in'
            elif checkin_action == 'check_out':
                reservation.status = 'checked_out'
            elif checkin_action == 'confirm_payment':
                reservation.status = status or reservation.status
            elif status:
                reservation.status = status

            reservation.save()

            context = {
                'active_tab'          : 'checkinout',
                'saved_reservation_id': reservation.reservation_id,
                'saved_res_created_at': reservation.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'saved_guest_id'      : reservation.guest.guest_id,
                'checkin_action'      : checkin_action,
                'success_message'     : f'Reservation {res_pk} updated — status: {reservation.status}.',
            }
            return render(request, 'index.html', context)

        # ── 4. HOUSEKEEPING ────────────────────────────────────────────────
        elif form_type == 'housekeeping':
            room_raw          = request.POST.get('Room_ID', '').strip()
            employee_raw      = request.POST.get('Employee_ID', '').strip()
            room_status       = request.POST.get('Room_Status', '').strip()
            issue_description = request.POST.get('Issue_Description', '').strip()
            cleaned_at        = request.POST.get('Cleaned_At', '').strip() or None
            resolved_at       = request.POST.get('Resolved_At', '').strip() or None

            if not room_raw or not employee_raw or not room_status:
                messages.error(request, 'Room ID, Employee ID and Room Status are required.')
                return render(request, 'index.html', {'active_tab': 'housekeeping'})

            room_pk = parse_id(room_raw)
            emp_id  = parse_id(employee_raw)

            if not room_pk:
                messages.error(request, f'Invalid Room ID: {room_raw}. Enter the numeric room ID.')
                return render(request, 'index.html', {'active_tab': 'housekeeping'})

            if not emp_id:
                messages.error(request, f'Invalid Employee ID: {employee_raw}. Enter the numeric employee ID.')
                return render(request, 'index.html', {'active_tab': 'housekeeping'})

            try:
                room = Room.objects.get(pk=room_pk)
            except Room.DoesNotExist:
                messages.error(request, f'Room with ID {room_pk} not found.')
                return render(request, 'index.html', {'active_tab': 'housekeeping'})

            if not cleaned_at:
                cleaned_at = timezone.now()

            log = HousekeepingLog.objects.create(
                room              = room,
                employee_id       = emp_id,
                room_status       = room_status,
                issue_description = issue_description,
                cleaned_at        = cleaned_at,
                resolved_at       = resolved_at,
            )
            context = {
                'active_tab'     : 'housekeeping',
                'saved_log_id'   : log.log_id,
                'success_message': f'Housekeeping log {log.log_id} saved — Room {room_pk} marked as {room_status}.',
            }
            return render(request, 'index.html', context)

        # ── 5. LOYALTY & REWARDS ───────────────────────────────────────────
        elif form_type == 'loyalty':
            guest_raw        = request.POST.get('Guest_ID', '').strip()
            point_balance    = request.POST.get('Point_Balance', '0').strip() or '0'
            tier_level       = request.POST.get('Tier_Level', '').strip()
            transaction_type = request.POST.get('Transaction_Type', '').strip()
            points_earned    = request.POST.get('Points_Earned', '0').strip() or '0'
            points_redeemed  = request.POST.get('Points_Redeemed', '0').strip() or '0'

            if not guest_raw:
                messages.error(request, 'Guest ID is required.')
                return render(request, 'index.html', {'active_tab': 'loyalty'})

            guest_pk = parse_id(guest_raw)
            if not guest_pk:
                messages.error(request, f'Invalid Guest ID: {guest_raw}.')
                return render(request, 'index.html', {'active_tab': 'loyalty'})

            try:
                guest = Guest.objects.get(pk=guest_pk)
            except Guest.DoesNotExist:
                messages.error(request, f'Guest {guest_pk} not found.')
                return render(request, 'index.html', {'active_tab': 'loyalty'})

            earned        = int(points_earned)
            redeemed      = int(points_redeemed)
            balance       = int(point_balance)
            final_balance = balance + earned - redeemed

            loyalty, created = Loyalty.objects.update_or_create(
                guest = guest,
                defaults = {
                    'point_balance'   : final_balance,
                    'tier_level'      : tier_level,
                    'transaction_type': transaction_type,
                    'points_earned'   : earned,
                    'points_redeemed' : redeemed,
                }
            )
            action = 'created' if created else 'updated'
            context = {
                'active_tab'      : 'loyalty',
                'saved_loyalty_id': loyalty.loyalty_id,
                'saved_loy_updated': loyalty.last_updated.strftime('%Y-%m-%d %H:%M:%S'),
                'success_message' : f'Loyalty account {action} — Guest {guest_pk}, Balance: {final_balance} pts.',
            }
            return render(request, 'index.html', context)

        # ── 6. STAFF & ROLE MANAGEMENT ────────────────────────────────────
        elif form_type == 'staff':
            first_name       = request.POST.get('First_Name', '').strip()
            last_name        = request.POST.get('Last_Name', '').strip()
            department       = request.POST.get('Department', '').strip()
            role             = request.POST.get('Role', '').strip()
            username         = request.POST.get('Username', '').strip()
            password         = request.POST.get('password', '').strip()
            permissions_list = request.POST.getlist('Permissions')

            if not first_name or not last_name or not username or not password or not role:
                messages.error(request, 'First name, last name, username, password and role are required.')
                return render(request, 'index.html', {'active_tab': 'staff'})

            password_hash    = make_password(password)
            permissions_str  = ', '.join(permissions_list)
            employee_id      = random.randint(1000, 9999)
            action_performed = f'Account created for {first_name} {last_name}'
            action_timestamp = timezone.now()

            staff = Staff.objects.create(
                employee_id      = employee_id,
                first_name       = first_name,
                last_name        = last_name,
                department       = department,
                role             = role,
                permissions      = permissions_str,
                username         = username,
                password_hash    = password_hash,
                action_performed = action_performed,
                action_timestamp = action_timestamp,
            )
            context = {
                'active_tab'       : 'staff',
                'saved_account_id' : staff.account_id,
                'saved_employee_id': staff.employee_id,
                'saved_action_ts'  : staff.action_timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'success_message'  : f'Staff account created for {first_name} {last_name}. Account ID: {staff.account_id}, Employee ID: {staff.employee_id}.',
            }
            return render(request, 'index.html', context)

    # GET request
    return render(request, 'index.html', context)