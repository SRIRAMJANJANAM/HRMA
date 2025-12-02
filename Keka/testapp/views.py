from rest_framework import viewsets
from testapp.models import *
from testapp.serializers import *
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from .forms import *
from django.utils import timezone
from datetime import time, datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages
from calendar import monthrange
from datetime import date
from datetime import datetime
from django.urls import reverse



class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer

def signup_view(request):
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            Employee.objects.create(user=user, ename=user.username, email=user.email)
            login(request, user)
            return redirect('profile')
    else:
        form = SignupForm()
    return render(request, "testapp/signup.html", {"form": form})

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("attende")
        else:
            return render(request, "testapp/login.html", {"error": "Invalid credentials"})
    return render(request, "testapp/login.html")

@login_required
def logout_view(request):
    logout(request)
    return redirect("login")

@login_required
def profile_view(request):
    employee = Employee.objects.get(user=request.user)
    is_manager = Employee.objects.filter(rep_man=request.user).exists()

    if request.method == "POST":
        form = EmployeeForm(request.POST, instance=employee, user=request.user)
        if form.is_valid():
            if not is_manager:
                form.instance.edepartment = employee.edepartment
                form.instance.erole = employee.erole
                form.instance.rep_man = employee.rep_man
            form.save()
            
            if not is_manager and employee.rep_man:
                Notification.objects.create(
                    user=employee.rep_man,
                    message=f"{employee.ename} has updated their profile.",
                    notification_type='profile_update',
                    related_url=f"/edit_employee_profile/{employee.eno}/"
                )
            
            messages.success(request, "Profile updated successfully.")
            return redirect('profile')
    else:
        form = EmployeeForm(instance=employee, user=request.user)
    return render(request, "testapp/profile.html", {
        "form": form, 
        "is_manager": is_manager,
        "employee": employee,
    })

@login_required
def edit_employee_profile(request, employee_id):
    is_manager = Employee.objects.filter(rep_man=request.user).exists()
    if not is_manager:
        messages.error(request, "Unauthorized access.")
        return redirect('profile')

    employee = get_object_or_404(Employee, pk=employee_id)

    if request.method == "POST":
        form = EmployeeForm(request.POST, instance=employee, user=request.user)
        if form.is_valid():
            form.save()
            
            Notification.objects.create(
                user=employee.user,
                message="Your profile has been updated by your manager.",
                notification_type='profile_update',
                related_url="/profile/"
            )
            
            messages.success(request, f"{employee.ename}'s profile updated successfully.")
            return redirect('team_view')
    else:
        form = EmployeeForm(instance=employee, user=request.user)

    return render(request, "testapp/edit_employee_profile.html", {
        "form": form, 
        "employee": employee
    })

@login_required
def attendview(request):
    employee = Employee.objects.get(user=request.user)
    today = timezone.localdate()
    is_today_holiday = Holiday.objects.filter(date=today).exists()

    if not is_today_holiday:
        attendance_today, _ = Attendance.objects.get_or_create(employee=employee, date=today)
    else:
        attendance_today = Attendance(employee=employee, date=today)
        attendance_today.clock_in = None
        attendance_today.clock_out = None

    if request.method == 'POST' and not is_today_holiday:
        action = request.POST.get('action')
        now = timezone.now()
        if action == 'clock_in' and attendance_today.clock_in is None:
            attendance_today.clock_in = now
            attendance_today.save()
            
            if employee.rep_man:
                Notification.objects.create(
                    user=employee.rep_man,
                    message=f"{employee.ename} has clocked in at {now.strftime('%H:%M')}",
                    notification_type='attendance',
                    related_url=f"/team_view/"
                )
                
        elif action == 'clock_out' and attendance_today.clock_out is None:
            attendance_today.clock_out = now
            attendance_today.save()
            
            if employee.rep_man:
                Notification.objects.create(
                    user=employee.rep_man,
                    message=f"{employee.ename} has clocked out at {now.strftime('%H:%M')}",
                    notification_type='attendance',
                    related_url=f"/team_view/"
                )
                
        return redirect('attende')

    filter_option = request.GET.get('filter', 'today')
    start_date = end_date = today

    if filter_option == 'last_7_days':
        start_date = today - timedelta(days=6)
    elif filter_option == 'last_30_days':
        start_date = today - timedelta(days=29)
    elif filter_option == 'last_month':
        first_day_this_month = today.replace(day=1)
        last_month_end = first_day_this_month - timedelta(days=1)
        start_date = last_month_end.replace(day=1)
        end_date = last_month_end

    attendance_records = Attendance.objects.filter(
        employee=employee,
        date__range=[start_date, end_date]
    ).order_by('-date')

    leaves = Leave.objects.filter(
        employee=employee,
        status='Approved',
        start_date__lte=end_date,
        end_date__gte=start_date
    )

    holidays = Holiday.objects.filter(date__range=[start_date, end_date])
    holiday_dates = {h.date: h.name for h in holidays}

    leave_map = {}
    for leave in leaves:
        current_date = leave.start_date
        while current_date <= leave.end_date:
            leave_map[current_date] = leave.leave_type
            current_date += timedelta(days=1)

    official_login_time = time(hour=10, minute=0)
    all_dates = [start_date + timedelta(days=i) for i in range((end_date - start_date).days + 1)]
    attendance_dict = {att.date: att for att in attendance_records}

    enhanced_records = []
    for single_date in sorted(all_dates, reverse=True):
        record = attendance_dict.get(single_date)
        if not record:
            record = Attendance(employee=employee, date=single_date)
            record.clock_in = None
            record.clock_out = None

        weekday = single_date.weekday()
        record.leave_type = None

        if weekday in [5, 6]:
            record.status = "Weekend"
            record.hours_worked = None
            record.late_by = None
        elif single_date in holiday_dates:
            record.status = f"Holiday ({holiday_dates[single_date]})"
            record.hours_worked = None
            record.late_by = None
        elif single_date in leave_map:
            record.status = "On Leave"
            record.hours_worked = None
            record.late_by = None
            record.leave_type = leave_map[single_date]
        else:
            if record.clock_in and record.clock_out:
                duration = record.clock_out - record.clock_in
                hours = round(duration.total_seconds() / 3600, 2)
            else:
                hours = None
            record.hours_worked = hours

            if record.clock_in:
                clock_in_local = timezone.localtime(record.clock_in).time()
                if clock_in_local <= official_login_time:
                    record.status = "On Time"
                    record.late_by = None
                else:
                    record.status = "Late"
                    late_delta = datetime.combine(single_date, clock_in_local) - datetime.combine(single_date, official_login_time)
                    late_minutes = int(late_delta.total_seconds() // 60)
                    record.late_by = late_minutes
            else:
                record.status = "No Clock In"
                record.late_by = None

        enhanced_records.append(record)

    return render(request, 'testapp/attendence.html', {
        'attendance': attendance_today,
        'attendance_records': enhanced_records,
        'filter_option': filter_option,
        'employee': employee,
    })

@login_required
def apply_leave(request):
    employee = get_object_or_404(Employee, user=request.user)
    if request.method == 'POST':
        form = LeaveForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.employee = employee
            leave.save()
            
            if employee.rep_man:
                Notification.objects.create(
                    user=employee.rep_man,
                    message=f"{employee.ename} has applied for leave from {leave.start_date} to {leave.end_date}",
                    notification_type='leave_approval',
                    
                )
                
            messages.success(request, 'Leave applied successfully.')
            return redirect('leave/my/')
    else:
        form = LeaveForm()
    return render(request, 'testapp/apply_leave.html', {'form': form})

@login_required
def my_leaves(request):
    employee = get_object_or_404(Employee, user=request.user)
    leaves = Leave.objects.filter(employee=employee).order_by('-applied_on')
    is_manager = Employee.objects.filter(rep_man=request.user).exists()
    return render(request, 'testapp/my_leaves.html', {
        'leaves': leaves,
        'is_manager': is_manager
    })

@login_required
def leave_requests(request):
    manager = request.user
    leaves = Leave.objects.filter(employee__rep_man=manager, status='Pending')
    return render(request, 'testapp/leave_requests.html', {'leaves': leaves})

@login_required
def approve_leave(request, leave_id):
    leave = get_object_or_404(Leave, id=leave_id)
    if leave.employee.rep_man == request.user:
        leave.status = 'Approved'
        leave.save()
        
        Notification.objects.create(
            user=leave.employee.user,
            message=f"Your leave request for {leave.start_date} to {leave.end_date} has been approved.",
            notification_type='leave_approval',
            related_url=reverse('my_leaves')
           
        )
        
        messages.success(request, 'Leave approved.')
    else:
        messages.error(request, 'Unauthorized access.')
    return redirect('leave_requests')

@login_required
def reject_leave(request, leave_id):
    leave = get_object_or_404(Leave, id=leave_id)
    if leave.employee.rep_man == request.user:
        leave.status = 'Rejected'
        leave.save()
        
        Notification.objects.create(
            user=leave.employee.user,
            message=f"Your leave request for {leave.start_date} to {leave.end_date} has been rejected.",
            notification_type='leave_rejection',
            
        )
        
        messages.success(request, 'Leave rejected.')
    else:
        messages.error(request, 'Unauthorized access.')
    return redirect('leave_requests')

@login_required
def team_view(request):
    current_employee = get_object_or_404(Employee, user=request.user)
    today = timezone.localdate()
    official_login_time = time(hour=10, minute=0)

    team_members = Employee.objects.filter(edepartment=current_employee.edepartment)
    team_status = []

    for emp in team_members:
        status = {
            "employee": emp,
            "status": "No Data",
            "late_by": None,
            "leave_type": None,
        }

        leave = Leave.objects.filter(
            employee=emp,
            status='Approved',
            start_date__lte=today,
            end_date__gte=today
        ).first()

        if leave:
            status["status"] = "On Leave"
            status["leave_type"] = leave.leave_type
        else:
            attendance = Attendance.objects.filter(employee=emp, date=today).first()
            if attendance:
                if attendance.clock_in:
                    clock_in_time = timezone.localtime(attendance.clock_in).time()
                    if clock_in_time <= official_login_time:
                        status["status"] = "On Time"
                    else:
                        status["status"] = "Late"
                        late_delta = datetime.combine(today, clock_in_time) - datetime.combine(today, official_login_time)
                        status["late_by"] = int(late_delta.total_seconds() // 60)
                else:
                    status["status"] = "No Clock In"
            else:
                status["status"] = "No Record"

        team_status.append(status)

    direct_reports = Employee.objects.filter(rep_man=request.user)
    is_top_manager = Employee.objects.filter(rep_man__in=[emp.user for emp in direct_reports]).exists()

    context = {
        'current_employee': current_employee,
        'team_status': team_status,
        'is_top_manager': is_top_manager,
        'is_manager': direct_reports.exists(),
        'today': today,
    }

    return render(request, 'testapp/team_view.html', context)

@login_required
def regularize_attendance(request, employee_id):
    if not Employee.objects.filter(user=request.user, rep_man=request.user).exists() and \
       not Employee.objects.filter(user=request.user, rep_man__user=request.user).exists():
        messages.error(request, "Unauthorized access.")
        return redirect('team_view')

    employee = get_object_or_404(Employee, pk=employee_id)
    if employee.rep_man != request.user:
        messages.error(request, "You can only regularize attendance for your team members.")
        return redirect('team_view')

    if request.method == 'POST':
        date_str = request.POST.get('date')
        clock_in_str = request.POST.get('clock_in')
        clock_out_str = request.POST.get('clock_out')

        try:
            date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            messages.error(request, "Invalid date format.")
            return redirect('regularize_attendance', employee_id=employee_id)

        attendance_qs = Attendance.objects.filter(employee=employee, date=date_obj)
        attendance = attendance_qs.first()

        if not attendance:
            attendance = Attendance.objects.create(employee=employee, date=date_obj)

        try:
            if clock_in_str:
                attendance.clock_in = timezone.make_aware(datetime.strptime(date_str + ' ' + clock_in_str, "%Y-%m-%d %H:%M"))
            else:
                attendance.clock_in = None

            if clock_out_str:
                attendance.clock_out = timezone.make_aware(datetime.strptime(date_str + ' ' + clock_out_str, "%Y-%m-%d %H:%M"))
            else:
                attendance.clock_out = None

            attendance.save()
            
            Notification.objects.create(
                user=employee.user,
                message=f"Your attendance for {date_obj} has been regularized by your manager.",
                notification_type='attendance_regularization',
                related_url=f"/attende/?filter=today"
            )
            
            messages.success(request, "Attendance updated successfully.")
            return redirect('team_view')

        except ValueError:
            messages.error(request, "Invalid time format. Use HH:MM.")
            return redirect('regularize_attendance', employee_id=employee_id)

    else:
        return render(request, 'testapp/regularize_attendance.html', {'employee': employee})

def is_higher_level_manager(manager_user, employee):
    if not employee.rep_man:
        return False
    try:
        rep_manager = Employee.objects.get(user=employee.rep_man)
        return rep_manager.rep_man == manager_user
    except Employee.DoesNotExist:
        return False

@login_required
def set_employee_salary(request, employee_id):
    employee = get_object_or_404(Employee, pk=employee_id)
    manager = request.user

    if not is_higher_level_manager(manager, employee):
        messages.error(request, "Unauthorized: Only higher-level managers can set this salary.")
        return redirect('team_view')

    if request.method == 'POST':
        form = SetSalaryForm(request.POST, instance=employee)
        if form.is_valid():
            form.save()
            
            Notification.objects.create(
                user=employee.user,
                message="Your salary has been updated by management.",
                notification_type='salary_update',
                related_url="/profile/"
            )
            
            messages.success(request, "Salary updated successfully.")
            return redirect('team_view')
    else:
        form = SetSalaryForm(instance=employee)

    return render(request, 'testapp/set_salary.html', {'form': form, 'employee': employee})


@login_required
def generate_salary(request, employee_id):
    employee = get_object_or_404(Employee, pk=employee_id)
    manager = request.user

    # Only allow higher-level managers
    if not is_higher_level_manager(manager, employee):
        messages.error(request, "Unauthorized: Only higher-level managers can generate salary.")
        return redirect('team_view')

    today = timezone.localdate()
    month = int(request.GET.get('month', today.month))
    year = int(request.GET.get('year', today.year))

    # Prevent duplicate salary generation
    if Salary.objects.filter(employee=employee, month=month, year=year).exists():
        messages.warning(request, "Salary already generated for this month.")
        return redirect('salary_detail', employee_id=employee.eno, month=month, year=year)

    # Calculate dates and working days
    start_date = date(year, month, 1)
    end_date = date(year, month, monthrange(year, month)[1])
    all_dates = [start_date + timedelta(days=i) for i in range((end_date - start_date).days + 1)]

    weekends = {d for d in all_dates if d.weekday() >= 5}
    holidays = set(Holiday.objects.filter(date__range=(start_date, end_date)).values_list('date', flat=True))
    working_days = [d for d in all_dates if d not in weekends and d not in holidays]
    total_working_days = len(working_days)

    # Attendance
    present_days = Attendance.objects.filter(
        employee=employee,
        date__range=(start_date, end_date),
        clock_in__isnull=False,
        clock_out__isnull=False
    ).exclude(date__in=weekends.union(holidays)).count()

    # Leaves
    leaves = Leave.objects.filter(
        employee=employee,
        status='Approved',
        start_date__lte=end_date,
        end_date__gte=start_date
    )

    paid_leave = 0
    unpaid_leave = 0
    sick_leave_count = 0

    for leave in leaves:
        current = max(leave.start_date, start_date)
        leave_end = min(leave.end_date, end_date)
        while current <= leave_end:
            if current in weekends or current in holidays:
                current += timedelta(days=1)
                continue

            if leave.leave_type == 'Sick Leave':
                if sick_leave_count < 3:
                    paid_leave += 1
                else:
                    unpaid_leave += 1
                sick_leave_count += 1
            elif leave.leave_type == 'Paid Leave':
                paid_leave += 1
            else:
                unpaid_leave += 1
            current += timedelta(days=1)

    # Salary Calculation
    gross_salary = float(employee.salary)
    per_day_salary = gross_salary / total_working_days if total_working_days > 0 else 0
    payable_days = present_days + paid_leave
    net_salary = round(per_day_salary * payable_days, 2)

    # Create Salary Entry
    Salary.objects.create(
        employee=employee,
        month=month,
        year=year,
        total_working_days=total_working_days,
        present_days=present_days,
        paid_leave_days=paid_leave,
        unpaid_leave_days=unpaid_leave,
        gross_salary=gross_salary,
        net_salary=net_salary
    )

    # Notify employee
    Notification.objects.create(
        user=employee.user,
        message=f"Your salary for {month}/{year} has been generated. Net salary: ₹{net_salary}",
        notification_type='salary_generated',
        related_url=f"/salary_detail/{employee.eno}/{month}/{year}/"
    )

    # ✅ FINAL RETURN (this was missing)
    messages.success(request, f"Salary generated for {employee.user.get_full_name()} for {month}/{year}.")

    return redirect('salary_detail', employee_id=employee.eno, month=month, year=year)

@login_required
def generate_payslips_for_team(request):
    manager = request.user
    today = timezone.localdate()
    month = int(request.GET.get('month', today.month))
    year = int(request.GET.get('year', today.year))

    rep_managers = Employee.objects.filter(rep_man=manager).values_list('user', flat=True)
    subordinates = Employee.objects.filter(rep_man__in=rep_managers)
    count_generated = 0

    for employee in subordinates:
        if Salary.objects.filter(employee=employee, month=month, year=year).exists():
            continue

        start_date = date(year, month, 1)
        end_date = date(year, month, monthrange(year, month)[1])
        all_dates = [start_date + timedelta(days=i) for i in range((end_date - start_date).days + 1)]

        weekends = {d for d in all_dates if d.weekday() >= 5}
        holidays = set(Holiday.objects.filter(date__range=(start_date, end_date)).values_list('date', flat=True))
        working_days = [d for d in all_dates if d not in weekends and d not in holidays]
        total_working_days = len(working_days)

        present_days = Attendance.objects.filter(
            employee=employee,
            date__range=(start_date, end_date),
            clock_in__isnull=False,
            clock_out__isnull=False
        ).exclude(date__in=weekends.union(holidays)).count()

        leaves = Leave.objects.filter(
            employee=employee,
            status='Approved',
            start_date__lte=end_date,
            end_date__gte=start_date
        )

        paid_leave = 0
        unpaid_leave = 0
        sick_leave_count = 0

        for leave in leaves:
            current = max(leave.start_date, start_date)
            leave_end = min(leave.end_date, end_date)
            while current <= leave_end:
                if current in weekends or current in holidays:
                    current += timedelta(days=1)
                    continue

                if leave.leave_type == 'Sick Leave':
                    if sick_leave_count < 3:
                        paid_leave += 1
                    else:
                        unpaid_leave += 1
                    sick_leave_count += 1
                elif leave.leave_type == 'Paid Leave':
                    paid_leave += 1
                else:
                    unpaid_leave += 1
                current += timedelta(days=1)

        gross_salary = float(employee.salary)
        per_day_salary = gross_salary / total_working_days if total_working_days > 0 else 0
        payable_days = present_days + paid_leave
        net_salary = round(per_day_salary * payable_days, 2)

        Salary.objects.create(
            employee=employee,
            month=month,
            year=year,
            total_working_days=total_working_days,
            present_days=present_days,
            paid_leave_days=paid_leave,
            unpaid_leave_days=unpaid_leave,
            gross_salary=gross_salary,
            net_salary=net_salary
        )

        Notification.objects.create(
            user=employee.user,
            message=f"Your salary for {month}/{year} has been generated. Net salary: ₹{net_salary}",
            notification_type='salary_generated',
            related_url=f"/salary_detail/{employee.eno}/{month}/{year}/"
        )

        count_generated += 1

    messages.success(request, f"Payslips generated for {count_generated} employees.")
    return redirect('team_view')

@login_required
def salary_detail(request, employee_id, month, year):
    salary = Salary.objects.filter(employee_id=employee_id, month=month, year=year).first()
    return render(request, 'testapp/salary_detail.html', {'salary': salary})

@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'testapp/notifications.html', {'notifications': notifications})

@login_required
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)

    if not notification.is_read:
        notification.is_read = True
        notification.save()

    # Safely redirect
    if notification.related_url:
        return redirect(notification.related_url)
    else:
        return redirect('notifications')  # fallback

@login_required
def mark_all_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, "All notifications marked as read.")
    return redirect('notifications')




@login_required
def upcoming_holidays(request):
    today = timezone.now().date()
    holidays = Holiday.objects.filter(date__gte=today).order_by('date')
    return render(request, 'testapp/holidays.html', {'holidays': holidays})