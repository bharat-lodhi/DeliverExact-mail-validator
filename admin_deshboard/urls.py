from django.urls import path
from . import views
 
urlpatterns = [
    path('adminhome/', views.adminhome, name='adminhome'),
    path('user_management/', views.user_management, name='user_management'),
    path('credit_management/', views.credit_management, name='credit_management'),
    path('email_validation/', views.email_validation, name='email_validation'),
    path('add_user/', views.add_user, name='add_user'),
    path('edit_user/', views.edit_user, name='edit_user'),
    path('delete_user/<int:user_id>/', views.delete_user, name='delete_user'),
    path("login_as_user/<int:user_id>/", views.login_as_user, name="login_as_user"),    
]