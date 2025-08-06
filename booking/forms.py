# booking/forms.py
from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User, Patient, Practitioner, AvailabilitySlot, Appointment

class PatientSignUpForm(UserCreationForm):
    # Added first_name and last_name to the fields
    first_name = forms.CharField(max_length=150, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(max_length=150, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email', 'first_name', 'last_name') # Include first_name, last_name
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'password1': forms.PasswordInput(attrs={'class': 'form-control'}),
            'password2': forms.PasswordInput(attrs={'class': 'form-control'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.PATIENT # Explicitly set role for patient
        user.first_name = self.cleaned_data.get('first_name') # Save first_name
        user.last_name = self.cleaned_data.get('last_name')   # Save last_name
        if commit:
            user.save()
        return user

class PractitionerSignUpForm(UserCreationForm):
    # Added first_name and last_name for the User part
    first_name = forms.CharField(max_length=150, required=False, help_text="Optional.")
    last_name = forms.CharField(max_length=150, required=False, help_text="Optional.")

    # Fields specific to the Practitioner model
    specialization = forms.CharField(max_length=100, required=True, help_text="e.g., General Practitioner, Cardiologist")
    license_number = forms.CharField(max_length=50, required=True, help_text="Your medical license number")
    clinic_name = forms.CharField(max_length=100, required=True, help_text="Name of your clinic/hospital")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email', 'first_name', 'last_name') # Include first_name, last_name from User

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.PRACTITIONER # Explicitly set role for practitioner
        user.first_name = self.cleaned_data.get('first_name') # Save first_name
        user.last_name = self.cleaned_data.get('last_name')   # Save last_name

        print(f"DEBUG FORM: User '{user.username}' role set to {user.role}")
        if commit:
            user.save()
            print(f"DEBUG FORM: User '{user.username}' saved to database.")
            # Create a Practitioner profile linked to this user
            Practitioner.objects.create(
                user=user,
                specialization=self.cleaned_data['specialization'],
                license_number=self.cleaned_data['license_number'],
                clinic_name=self.cleaned_data['clinic_name'],
            )
            print(f"DEBUG FORM: Practitioner profile created for {user.username}")
        else:
            print(f"DEBUG FORM: Commit is False for user {user.username}")
        return user

class LoginForm(AuthenticationForm):
    pass

class AvailabilitySlotForm(forms.ModelForm):
    class Meta:
        model = AvailabilitySlot
        fields = ['date', 'start_time', 'end_time', 'notes'] # Added 'notes' as it's in your model now.
        widgets = {
            'date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control',
                'style': 'display: block !important; width: 100%; padding: 8px;'
            }),
            'start_time': forms.TimeInput(attrs={
                'type': 'time',
                'class': 'form-control',
                'style': 'display: block !important; width: 100%; padding: 8px;'
            }),
            'end_time': forms.TimeInput(attrs={
                'type': 'time',
                'class': 'form-control',
                'style': 'display: block !important; width: 100%; padding: 8px;'
            }),
            'notes': forms.Textarea(attrs={ # Added widget for notes
                'class': 'form-control',
                'rows': 3,
                'style': 'display: block !important; width: 100%; padding: 8px;'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        date = cleaned_data.get('date')

        if start_time and end_time:
            if start_time >= end_time:
                self.add_error('end_time', 'End time must be after start time.')

        return cleaned_data