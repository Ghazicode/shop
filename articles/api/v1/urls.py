from django.urls import path
from . import views

urlpatterns = [
    path("list/", views.ArticleListAPIView.as_view()),
    path("<slug:slug>/detail/", views.ArticleDetailAPIView.as_view()),
    path("create/", views.ArticleCreateAPIView.as_view()),
    path("tag/list/", views.TagListApiView.as_view()),
    path('tag/create/', views.TagCreateApiView.as_view())
]
