from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from datetime import date, time, datetime, timedelta

class CustomUserManager(BaseUserManager):
    def create_user(self, email, username, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', User.Role.ADMIN)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        return self.create_user(email, username, password, **extra_fields)

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        PATIENT = "PATIENT", "Patient"
        PRACTITIONER = "PRACTITIONER", "Practitioner"

    base_role = Role.PATIENT
    role = models.CharField(max_length=50, choices=Role.choices, default=base_role)
    email = models.EmailField(unique=True)
    
    objects = CustomUserManager()
    
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']

    def __str__(self):
        return self.username

    def save(self, *args, **kwargs):
        if not self.pk and not self.role:
            self.role = self.base_role
        super().save(*args, **kwargs)

    @property
    def patient_profile(self):
        try:
            return self._patient_profile
        except AttributeError:
            self._patient_profile = getattr(self, 'patient_profile', None)
            return self._patient_profile

    @property
    def practitioner_profile(self):
        try:
            return self._practitioner_profile
        except AttributeError:
            self._practitioner_profile = getattr(self, 'practitioner_profile', None)
            return self._practitioner_profile

    def is_patient(self):
        return self.role == self.Role.PATIENT

    def is_practitioner(self):
        return self.role == self.Role.PRACTITIONER

    def is_admin(self):
        return self.role == self.Role.ADMIN

class Patient(models.Model):
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        primary_key=True, 
        related_name='patient_profile'
    )
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    emergency_contact = models.CharField(max_length=100, blank=True, null=True)
    insurance_provider = models.CharField(max_length=100, blank=True, null=True)
    insurance_number = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} (Patient)"

class Practitioner(models.Model):
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        primary_key=True, 
        related_name='practitioner_profile'
    )
    specialization = models.CharField(max_length=100)
    license_number = models.CharField(max_length=50)
    clinic_name = models.CharField(max_length=100)

    def __str__(self):
        return f"Dr. {self.user.last_name} ({self.specialization})"

class AvailabilitySlot(models.Model):
    practitioner = models.ForeignKey(
        Practitioner, 
        on_delete=models.CASCADE, 
        related_name='availability_slots'
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False)
    patient = models.ForeignKey(
        Patient, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='booked_slots'
    )
    notes = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ('practitioner', 'date', 'start_time', 'end_time')
        ordering = ['date', 'start_time']

    def __str__(self):
        status = "Booked" if self.is_booked else "Available"
        return f"{self.practitioner.user.username} - {self.date} {self.start_time}-{self.end_time} ({status})"

    def get_duration(self):
        start = datetime.combine(date.today(), self.start_time)
        end = datetime.combine(date.today(), self.end_time)
        return end - start

class Appointment(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "CONFIRMED", "Confirmed"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"
        NOSHOW = "NOSHOW", "No Show"

    patient = models.ForeignKey(
        Patient, 
        on_delete=models.CASCADE, 
        related_name='appointments'
    )
    practitioner = models.ForeignKey(
        Practitioner, 
        on_delete=models.CASCADE, 
        related_name='appointments'
    )
    slot = models.OneToOneField(
        AvailabilitySlot, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='appointment'
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(
        max_length=20, 
        choices=Status.choices, 
        default=Status.CONFIRMED
    )
    reason = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'start_time']

    def __str__(self):
        return f"Appointment: {self.patient.user.username} with Dr. {self.practitioner.user.last_name} on {self.date}"

    def save(self, *args, **kwargs):
        if self.slot and not self.slot.is_booked:
            self.slot.is_booked = True
            self.slot.patient = self.patient
            self.slot.save()
            if not self.date:
                self.date = self.slot.date
            if not self.start_time:
                self.start_time = self.slot.start_time
            if not self.end_time:
                self.end_time = self.slot.end_time
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.slot:
            self.slot.is_booked = False
            self.slot.patient = None
            self.slot.save()
        super().delete(*args, **kwargs)
