from django.urls import path
from . import views
urlpatterns = [
    path('list_employees/', views.list_employees, name='list_employees'),
    path('get_code/',views.send_verification_code,name='get_code'),
    path('authenticate/',views.verify_code,name='verify_code'),
    path('create_users/',views.create_users,name='create_users'),
    path('logout/',views.signout,name='logout'),
    path('profile/',views.get_user_profile,name='user_profile')
]