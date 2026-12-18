from rest_framework import serializers
from articles.api.v1.serializers import ArticleListSerializer, CommentDetailSerializer
from accounts.models import Profile
from django.contrib.auth import get_user_model

User = get_user_model()


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = "__all__"


class UserAccountSerializer(serializers.ModelSerializer):
    articles = ArticleListSerializer(many=True)
    comments = CommentDetailSerializer(many=True)
    user_profile = ProfileSerializer()

    class Meta:
        model = User
        exclude = ("password", "type", "user_permissions", "groups")
