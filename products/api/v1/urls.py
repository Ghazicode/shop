from django.urls import path
from . import views

urlpatterns = [
    path("list/", views.ProductListApiView.as_view()),
    path("<slug:slug>/detail/", views.ProductDetailApiView.as_view()),
    path("<slug:slug>/update/", views.ProductUpdateApiView.as_view()),
    path("create/", views.ProductCreateApiView.as_view()),
    path("<slug:slug>/delete/", views.ProductDeleteApiView.as_view()),
]
