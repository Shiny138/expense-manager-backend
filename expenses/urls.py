
# expenses/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import GroupViewSet, UserViewSet, home  # <--- Import 'home' here

router = DefaultRouter()
router.register(r'groups', GroupViewSet, basename='group')
router.register(r'users', UserViewSet, basename='user')

urlpatterns = [
    path('', home, name='home'),  # <--- Add this line for the HTML page
    path('api/', include(router.urls)), # <--- Move API to /api/
]