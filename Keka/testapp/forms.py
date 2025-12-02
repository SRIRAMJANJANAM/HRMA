from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from testapp.models import *

class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super(SignupForm, self).__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs.update({
                'class': 'form-control',
                'placeholder': field.label
            })


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        exclude = ('user', 'eno')

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super(EmployeeForm, self).__init__(*args, **kwargs)
        if user:
            employee = Employee.objects.get(user=user)
            is_manager = Employee.objects.filter(rep_man=user).exists()

            if not is_manager:
                # Remove fields for normal employee
                for field_name in ['edepartment', 'erole', 'rep_man', 'salary']:
                    if field_name in self.fields:
                        self.fields[field_name].widget.attrs['readonly'] = True
                        self.fields[field_name].widget.attrs['disabled'] = True

        for field_name, field in self.fields.items():
            # Add bootstrap classes and placeholders as before
            field.widget.attrs.update({
                'class': 'form-control',
                'placeholder': field.label
            })





from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

class LeaveForm(forms.ModelForm):
    LEAVE_TYPE_DAYS_LIMIT = {
        'Sick Leave': 3,
        'Paid Leave': 3,
        'Unpaid Leave': 30,
    }

    leave_type = forms.ChoiceField(
        choices=Leave.LEAVE_TYPE_CHOICES,
        label="Type of Leave"
    )

    start_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))

    class Meta:
        model = Leave
        fields = ['leave_type', 'start_date', 'end_date', 'reason']

    def clean(self):
        cleaned_data = super().clean()
        leave_type = cleaned_data.get('leave_type')
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if not start_date or not end_date:
            raise ValidationError("Start date and end date are required.")

        if end_date < start_date:
            raise ValidationError("End date cannot be before start date.")

        # Calculate days inclusive
        delta_days = (end_date - start_date).days + 1

        max_days = self.LEAVE_TYPE_DAYS_LIMIT.get(leave_type)
        if max_days and delta_days > max_days:
            raise ValidationError(
                f"{leave_type} can be applied for maximum {max_days} day(s). You tried to apply for {delta_days} days."
            )

        return cleaned_data





class SetSalaryForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ['salary']
        widgets = {
            'salary': forms.NumberInput(attrs={'class': 'form-control'}),
        }




from django import forms
from django.contrib.auth.forms import PasswordResetForm
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

class CustomPasswordResetForm(PasswordResetForm):
    def send_mail(self, subject_template_name, email_template_name,
                  context, from_email, to_email, html_email_template_name=None):

        subject = render_to_string(subject_template_name, context).strip()
        html_email = render_to_string(html_email_template_name, context)
        text_email = strip_tags(html_email)  # fallback for plain-text email clients

        msg = EmailMultiAlternatives(subject, text_email, from_email, [to_email])
        msg.attach_alternative(html_email, "text/html")
        msg.send()
