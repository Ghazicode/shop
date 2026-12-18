from django.urls import path
from . import views
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path("login/", TokenObtainPairView.as_view()),
    path("refresh/token/", TokenRefreshView.as_view()),
    path("", views.UserAccountApiView.as_view()),
]
