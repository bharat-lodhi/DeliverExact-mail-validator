from django.urls import path
from . import views
from validator.views import validate_email_view
app_name = 'validator'


urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path("register/", views.register, name="register"),
    path("login/", views.login, name="login"),
    path("logout/",views.logout, name="logout"),
    
    path('single/', views.SingleEmailView.as_view(), name='single'),
    path('bulk-file/', views.BulkFileView.as_view(), name='bulk_file'),
    path('bulk-paste/', views.BulkPasteView.as_view(), name='bulk_paste'),

    # session progress page (render template that polls for progress)
    path('session/<uuid:session_id>/', views.SessionProgressView.as_view(), name='session_progress'),

    # results and download (use uuid)
    path('results/<uuid:session_id>/', views.ResultsView.as_view(), name='results'),
    path('download/<uuid:session_id>/', views.DownloadResultsView.as_view(), name='download'),

    # AJAX endpoints
    path('check-task-status/<str:task_id>/', views.check_task_status, name='check_task_status'),
    path('session-status/<uuid:session_id>/', views.session_status, name='session_status'),

    # All tasks page
    path('tasks/', views.AllTasksView.as_view(), name='tasks'),
    
    # safe to send downloaded file
    path('download_safe/<uuid:session_id>/', views.download_safe_to_send, name='download_safe'),
    

]