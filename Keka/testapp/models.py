from django.contrib.auth.models import User
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
from django.utils.timezone import localtime

class Employee(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    eno = models.AutoField(primary_key=True, verbose_name="Employee Number")
    ename = models.CharField(max_length=300, verbose_name="Employee Name")
    phone_validator = RegexValidator(regex=r'^\d{10}$', message="Phone number must be 10 digits.")
    ephno = models.CharField(max_length=10, validators=[phone_validator], verbose_name="Phone Number")
    email = models.EmailField(unique=True, verbose_name="Email Address")
    eaddress = models.TextField(verbose_name="Address")
    pan_validator = RegexValidator(regex=r'^[A-Z]{5}[0-9]{4}[A-Z]$', message="Invalid PAN format.")
    epan = models.CharField(max_length=10, unique=True, validators=[pan_validator], verbose_name="PAN Number")
    aadhaar_validator = RegexValidator(regex=r'^\d{12}$', message="Aadhaar must be 12 digits.")
    eadhar = models.CharField(max_length=12, unique=True, validators=[aadhaar_validator], verbose_name="Aadhaar Number")
    ebankname = models.CharField(max_length=200, verbose_name="Bank Name")
    ifsc_validator = RegexValidator(regex=r'^[A-Z]{4}0[A-Z0-9]{6}$', message="Invalid IFSC code.")
    eifsc = models.CharField(max_length=11, validators=[ifsc_validator], verbose_name="IFSC Code")
    ebankno = models.CharField(max_length=50, verbose_name="Bank Account Number")
    edepartment = models.CharField(max_length=200)
    erole = models.CharField(max_length=200)
    rep_man = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='subordinates', verbose_name="Reporting Manager")
    salary = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=30000.00, verbose_name="Fixed Monthly Salary"
    )

    def __str__(self):
        return f"{self.ename} ({self.eno})"





class Attendance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    date = models.DateField()  # remove auto_now_add=True
    clock_in = models.DateTimeField(null=True, blank=True)
    clock_out = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('employee', 'date')

    def __str__(self):
        return f"{self.employee.ename} - {self.date}"

    def formatted_clock_in(self):
        if self.clock_in:
            return localtime(self.clock_in).strftime("%d-%m-%Y %I:%M %p")
        return "Not clocked in"

    def formatted_clock_out(self):
        if self.clock_out:
            return localtime(self.clock_out).strftime("%d-%m-%Y %I:%M %p")
        return "Not clocked out"









class Leave(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    LEAVE_TYPE_CHOICES = [
        ('Sick Leave', 'Sick Leave'),
        ('Paid Leave', 'Paid Leave'),
        ('Unpaid Leave', 'Unpaid Leave'),
    ]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    applied_on = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')
    manager_comment = models.TextField(blank=True, null=True)
    leave_type = models.CharField(max_length=20, choices=LEAVE_TYPE_CHOICES)  # added leave_type

    def __str__(self):
        return f"{self.employee.ename} - {self.start_date} to {self.end_date} ({self.status})"











class Holiday(models.Model):
    date = models.DateField(unique=True)
    name = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.name} – {self.date}"





class Salary(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='salary_records')
    month = models.IntegerField()
    year = models.IntegerField()
    generated_on = models.DateTimeField(auto_now_add=True)

    total_working_days = models.IntegerField()
    present_days = models.IntegerField()
    paid_leave_days = models.IntegerField()
    unpaid_leave_days = models.IntegerField()

    gross_salary = models.DecimalField(max_digits=10, decimal_places=2)
    net_salary = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ('employee', 'month', 'year')

    def __str__(self):
        return f"{self.employee.ename} – {self.month}/{self.year}"




class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('leave_approval', 'Leave Approval'),
        ('leave_rejection', 'Leave Rejection'),
        ('attendance_regularization', 'Attendance Regularization'),
        ('salary_generated', 'Salary Generated'),
        ('profile_update', 'Profile Update'),
        ('general', 'General'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    related_url = models.URLField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.message[:50]}"