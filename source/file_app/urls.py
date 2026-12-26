from django.urls import path
from file_app.views import (
    FileListView,
    FileCreateView,
    FileUpdateView,
    FileDeleteView,
    FileDetailView,
    FileDownloadView,
)

app_name = 'file_app'

urlpatterns = [
    path('', FileListView.as_view()),
    path('files/', FileListView.as_view(), name='file_list'),
    path('files/create/', FileCreateView.as_view(), name='file_create'),
    path('files/update/<int:pk>/', FileUpdateView.as_view(), name='file_update'),
    path('files/delete/<int:pk>/', FileDeleteView.as_view(), name='file_delete'),
    path('files/detail/<int:pk>/', FileDetailView.as_view(), name='file_detail'),
    path('files/download/<int:pk>/', FileDownloadView.as_view(), name='file_download'),
]
