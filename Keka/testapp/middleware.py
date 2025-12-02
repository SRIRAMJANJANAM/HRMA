from .models import Notification

class NotificationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        return response

    def process_template_response(self, request, response):
        if request.user.is_authenticated:
            if not hasattr(response, 'context_data') or response.context_data is None:
                response.context_data = {}
            response.context_data['unread_notifications'] = Notification.objects.filter(
                user=request.user,
                is_read=False
            ).count()
            response.context_data['notifications'] = Notification.objects.filter(
                user=request.user
            ).order_by('-created_at')[:5]
        return response
