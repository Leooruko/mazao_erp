from django.contrib import admin
from django.urls import include, path

from mazao_erp.environment_views import AppEnvironmentView, HealthEnvironmentView

urlpatterns = [
    path('health/environment/', HealthEnvironmentView.as_view(), name='health-environment'),
    path('app/environment/', AppEnvironmentView.as_view(), name='app-environment'),
    path('admin/', admin.site.urls),
    path('auth/', include('authentication.urls')),
    path('powerbi/', include('powerbi.urls')),
]
