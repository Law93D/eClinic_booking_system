# booking/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.timezone import localdate
from datetime import date, datetime
from .forms import PatientSignUpForm, PractitionerSignUpForm, LoginForm, AvailabilitySlotForm # type: ignore
from booking.models import User, Practitioner, AvailabilitySlot, Patient, Appointment

# Helper functions for role checks
# These should be methods on your custom User model, but for now, we'll keep them as helpers
# You can also use user_passes_test decorator directly with these functions.
def is_practitioner_user(user): # Renamed to avoid confusion with the method
    return user.is_authenticated and user.role == 'PRACTITIONER'

def is_patient_user(user): # Renamed to avoid confusion with the method
    return user.is_authenticated and user.role == 'PATIENT'


def home(request):
    """Simple home page view"""
    return render(request, 'booking/home.html')

def patient_register(request):
    if request.method == 'POST':
        form = PatientSignUpForm(request.POST)
        print("DEBUG VIEW: POST data =>", request.POST)
        
        if form.is_valid():
            user = form.save(commit=False)
            user.save()
            # Now wxplicitly create Patient profile
            Patient.objects.create(
                user=user,
                phone_number=form.cleaned_data.get('phone_number'),
                date_of_birth=form.cleaned_data.get('date_of_birth'),
            )
            
            login(request, user)
            return redirect('patient_dashboard')
        else:
            print("DEBUG VIEW: Form errors =>", form.errors)
    else:
        form = PatientSignUpForm()
        
    return render(request, 'booking/patient_register.html', {'form': form})

def practitioner_register(request):
    if request.method == 'POST':
        form = PractitionerSignUpForm(request.POST)
        print("DEBUG VIEW: POST data =>", request.POST)

        if form.is_valid():
            # Save user & assign role
            user = form.save(commit=False)
            user.role = 'PRACTITIONER'
            user.save()

            # Create Practitioner profile linked to user
            Practitioner.objects.create(user=user)

            # Auto login
            login(request, user)

            messages.success(request, "Practitioner account created successfully!")
            return redirect('practitioner_dashboard')
        else:
            print("DEBUG VIEW: Form errors =>", form.errors)
            messages.error(request, "Please correct the errors below.")
    else:
        form = PractitionerSignUpForm()

    return render(request, 'booking/practitioner_register.html', {'form': form})


def user_login(request):
    if request.method == 'POST':
        form = LoginForm(request=request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            
            user = authenticate(request, username=username, password=password)
            
            if user:
                login(request, user)
                if user.role == 'PATIENT': # Use user.role directly
                    return redirect('patient_dashboard')
                elif user.role == 'PRACTITIONER': # Use user.role directly
                    return redirect('practitioner_dashboard')
            else:
                messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm()
    return render(request, 'booking/login.html', {'form': form})

@login_required
def user_logout(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('home')

# --- CORRECTED patient_dashboard ---
@login_required
@user_passes_test(is_patient_user) # Use the helper function here
def patient_dashboard(request):
    now = datetime.now()
    
    try:
        # Access patient profile correctly
        patient = request.user.patient_profile
        if not patient:
            raise AttributeError("No patient profile found")
    except AttributeError:
        messages.error(request, "Patient profile not found. Please complete your registration.")
        return redirect('complete_profile')

    # Available Slots:
    available_slots = AvailabilitySlot.objects.filter(
        is_booked=False,
        date__gte=date.today()
    ).exclude(
        date=date.today(),
        end_time__lt=now.time()
    ).order_by('date', 'start_time')

    # Booked Slots for the current patient:
    # Access the patient profile via request.user.patient (correct, assuming profile created)
    booked_slots = AvailabilitySlot.objects.filter(
        patient=patient,
        is_booked=True,
        date__gte=date.today()
    ).exclude(
        date=date.today(),
        end_time__lt=now.time()
    ).order_by('date', 'start_time')

    context = {
        'available_slots': available_slots,
        'booked_slots': booked_slots,
        'patient': patient, # Pass the patient profile to the template
        'now': now
    }
    return render(request, 'booking/patient_dashboard.html', context)

# --- CORRECTED practitioner_dashboard ---
@login_required
@user_passes_test(is_practitioner_user) # Use the helper function here
def practitioner_dashboard(request):
    # Access practitioner profile correctly
    try:
        practitioner = request.user.practitioner_profile
        if not practitioner:
            raise AttributeError("No practitioner profile found")
    except AttributeError:
        messages.error(request, "Practitioner profile not found. Please contact support.")
        logout(request) # Log out user if profile is missing for security/clarity
        return redirect('home')

    if request.method == 'POST':
        form = AvailabilitySlotForm(request.POST)
        if form.is_valid():
            slot = form.save(commit=False)
            slot.practitioner = practitioner
            slot.save()
            messages.success(request, "Availability slot added successfully!")
            return redirect('practitioner_dashboard')
    else:
        form = AvailabilitySlotForm()

    context = {
        'form': form,
        'upcoming_slots': AvailabilitySlot.objects.filter(
            practitioner=practitioner,
            date__gte=date.today()
        ).order_by('date', 'start_time'),
        'practitioner': practitioner, # Pass the practitioner profile to the template
        'now': datetime.now()
    }
    return render(request, 'booking/practitioner_dashboard.html', context)


@login_required
@user_passes_test(is_patient_user) # Ensure only patients can book
def book_slot(request, slot_id):
    try:
        patient = request.user.patient_profile
        slot = get_object_or_404(AvailabilitySlot, id=slot_id)

        if request.method == 'POST':
            if not slot.is_booked:
                # 1. Update the AvailabilitySlot
                slot.is_booked = True
                slot.patient = patient
                slot.save()

                # 2. Create a new Appointment instance
                Appointment.objects.create(
                    patient=patient,
                    practitioner=slot.practitioner,
                    slot=slot,
                    date=slot.date,
                    start_time=slot.start_time,
                    end_time=slot.end_time,
                    status=Appointment.Status.CONFIRMED, # Default status
                    # You can add a reason or notes here if your booking form allows it
                )

                messages.success(request, 'Appointment booked successfully!')
            else:
                messages.error(request, 'This slot is already booked.')
            return redirect('patient_dashboard')
    except AttributeError:
        messages.error(request, "Patient profile not found.")
        return redirect('patient_dashboard')
    except Exception as e:
        messages.error(request, f"An error occurred during booking: {e}")
        return redirect('patient_dashboard')
    return redirect('patient_dashboard')

@login_required
@user_passes_test(is_patient_user) # Ensure only patients can cancel their own bookings
def cancel_booking(request, slot_id):
    try:
        patient = request.user.patient_profile
        slot = get_object_or_404(AvailabilitySlot, id=slot_id)

        if request.method == 'POST':
            # Ensure the slot is booked AND booked by the current patient before cancelling
            if slot.is_booked and slot.patient == request.user.patient_profile:
                slot.is_booked = False
                slot.patient = None # Unlink the patient
                slot.save()
                messages.info(request, 'Appointment cancelled.')
            else:
                messages.error(request, 'You cannot cancel this booking.')
    except AttributeError:
        messages.error(request, "Patient profile not found.")
    return redirect('patient_dashboard')


@login_required
@user_passes_test(is_practitioner_user) # Ensure only practitioners can edit their slots
def edit_slot(request, slot_id):
    # Ensure practitioner can only edit their own slots
    slot = get_object_or_404(AvailabilitySlot, id=slot_id, practitioner=request.user.practitioner_profile)

    if request.method == 'POST':
        form = AvailabilitySlotForm(request.POST, instance=slot)
        if form.is_valid():
            form.save()
            messages.success(request, "Slot updated successfully!")
            return redirect('practitioner_dashboard')
    else:
        form = AvailabilitySlotForm(instance=slot)

    return render(request, 'booking/edit_slot.html', {'form': form})

@login_required
@user_passes_test(is_practitioner_user) # Ensure only practitioners can delete their slots
def delete_slot(request, slot_id):
    # Ensure practitioner can only delete their own slots
    slot = get_object_or_404(AvailabilitySlot, id=slot_id, practitioner=request.user.practitioner_profile)
    slot.delete()
    messages.success(request, "Slot deleted successfully!")
    return redirect('practitioner_dashboard')
