"""
URL configuration for Keka project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path,include
from testapp.views import *
from django.contrib.auth import views as auth_views  # Add this import

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('testapp.urls')),
    path("signup/", signup_view, name="signup"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("profile/", profile_view, name="profile"),
    path("attendance/",attendview,name="attende"),
    path('leave/apply/', apply_leave, name='apply_leave'),
    path('my_leaves/', my_leaves, name='my_leaves'),
    path('leave_requests/', leave_requests, name='leave_requests'),
    path('leave/approve/<int:leave_id>/', approve_leave, name='approve_leave'),
    path('leave/reject/<int:leave_id>/', reject_leave, name='reject_leave'),
    path('team/', team_view, name='team_view'),
    path('employee/<int:employee_id>/edit/', edit_employee_profile, name='edit_employee_profile'),
    path('attendance/regularize/<int:employee_id>/', regularize_attendance, name='regularize_attendance'),
    path('employee/<int:employee_id>/set-salary/', set_employee_salary, name='set_employee_salary'),
    path('salary/generate/<int:employee_id>/', generate_salary, name='generate_salary'),
    path('salary_detail/<int:employee_id>/<int:month>/<int:year>/', salary_detail, name='salary_detail'),
    path('generate_team_payslips/', generate_payslips_for_team, name='generate_team_payslips'),

    path('password_reset/', auth_views.PasswordResetView.as_view(
        template_name='testapp/password_reset.html',
        email_template_name='testapp/password_reset_email.html',  # plaintext fallback
        html_email_template_name='testapp/password_reset_email.html',  # ✅ required!
        subject_template_name='testapp/password_reset_subject.txt',
        form_class=CustomPasswordResetForm,  # ✅ use your custom form
    ), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='testapp/password_reset_done.html'
    ), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='testapp/password_reset_confirm.html'
    ), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='testapp/password_reset_complete.html'
    ), name='password_reset_complete'),

    


    path('notifications/', notifications_view, name='notifications'),
    path('notifications/mark_read/<int:notification_id>/', mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', mark_all_notifications_read, name='mark_all_notifications_read'),
    path('holidays/',upcoming_holidays,name='Holidays')

    

    
    
]



