from .models import Employee

def is_manager_context(request):
    if request.user.is_authenticated:
        is_manager = Employee.objects.filter(rep_man=request.user).exists()
        return {'is_manager': is_manager}
    return {'is_manager': False}
