from django.urls import path
from accounts.views import (
    UserUpdateView,
    UserDetailView,
    RegisterView,
)
from django.contrib.auth.views import LoginView, LogoutView

app_name = 'accounts'

urlpatterns = [
    path('login/', LoginView.as_view(template_name='accounts/login.html'), name='login'),
    path('logout/', LogoutView.as_view(template_name='accounts/logout.html'), name='logout'),
    path('register/', RegisterView.as_view(), name='register'),
    path('<int:pk>', UserDetailView.as_view(), name='profile'),
    path('<int:pk>/change/', UserUpdateView.as_view(), name='update'),
]
