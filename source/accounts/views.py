from django.contrib.auth import get_user_model
from django.views.generic import DetailView


class UserDetailView(DetailView):
    model = get_user_model()
    context_object_name = 'profile'
    template_name = 'accounts/detail.html'
