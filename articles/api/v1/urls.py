from django.urls import path
from . import views

urlpatterns = [
    path("list/", views.ArticleListApiView.as_view()),
    path("<slug:slug>/detail/", views.ArticleDetailApiView.as_view()),
    path("create/", views.ArticleCreateApiView.as_view()),
    path("<slug:slug>/update/", views.ArticleUpdateApiView.as_view()),
    path("<slug:slug>/delete/", views.ArticleDeleteApiView.as_view()),
    path("tag/list/", views.TagListApiView.as_view()),
    path("tag/<int:id>/detail/", views.TagDetailApiView.as_view()),
    path("tag/create/", views.TagCreateApiView.as_view()),
    path("tag/<int:id>/update/", views.TagUpdateApiView.as_view()),
    path("tag/<int:id>/delete/", views.TagDeleteApiView.as_view()),
    path("category/list/", views.CategoryListApiView.as_view()),
    path("category/<slug:slug>/detail/", views.CategoryDetailApiView.as_view()),
    path("category/create/", views.CategoryCreateApiView.as_view()),
    path("category/<slug:slug>/update/", views.CategoryUpdateApiView.as_view()),
    path("category/<slug:slug>/delete/", views.CategoryDeleteApiView.as_view()),
    path('comment/list/', views.CommentListApiView.as_view()),
    path('comment/<int:id>/detail/', views.CommentDetailApiView.as_view()),
    path('comment/<int:id>/update/', views.CommentUpdateApiView.as_view()),
    path('comment/<int:id>/delete/', views.CommentDeleteApiView.as_view()),
    path("<slug:slug>/comment/create/", views.CommentCreateApiView.as_view()),
    
]
